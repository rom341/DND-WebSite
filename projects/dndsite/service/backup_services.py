"""Backups of the SQLite database.

The site does not run all the time and is restarted often. So a backup is made at every start and then every hour,
but only when the data changed since the newest one: restarts do not push old backups out.
"""
import logging
import os
import re
import sqlite3
import threading
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path

from django.conf import settings

logger = logging.getLogger("django.backup")

INTERVAL_SECONDS = 60 * 60
KEEP_NEWEST = 10
KEEP_DAYS = 30  # days that have backups, not calendar days: a long break in the game deletes nothing
TIME_FORMAT = "%Y-%m-%d_%H-%M-%S"
NAME_PATTERN = re.compile(r"db_(\d{4}-\d{2}-\d{2})_\d{2}-\d{2}-\d{2}\.sqlite3")
ABANDONED_AFTER_SECONDS = 60 * 60


class BackupError(Exception):
    pass


def get_backups() -> list[Path]:
    """From the newest to the oldest. Files with other names are never touched."""
    directory = Path(settings.BACKUP_DIR)
    if not directory.is_dir():
        return []
    return sorted((path for path in directory.iterdir() if NAME_PATTERN.fullmatch(path.name)), reverse=True)


def create_backup() -> Path | None:
    """Return the new backup, or None when nothing changed since the newest one."""
    database = _get_database_path()
    if not database.is_file():
        raise BackupError(f"The database {database} does not exist")

    directory = Path(settings.BACKUP_DIR)
    directory.mkdir(parents=True, exist_ok=True)
    _delete_abandoned_files(directory)

    # The final name appears only after the copy is complete and checked
    unfinished = directory / f"unfinished_{os.getpid()}_{threading.get_ident()}.tmp"
    try:
        _save_copy(database, unfinished)
        backups = get_backups()
        if backups and backups[0].read_bytes() == unfinished.read_bytes():
            return None
        backup = directory / f"db_{datetime.now().strftime(TIME_FORMAT)}.sqlite3"
        os.replace(unfinished, backup)
    finally:
        unfinished.unlink(missing_ok=True)

    _delete_old_backups()
    return backup


def restore_backup(backup: Path) -> Path:
    """Replace the data of the site. Return the copy of the data that was there before."""
    _check_database(backup)
    database = _get_database_path()
    directory = Path(settings.BACKUP_DIR)
    directory.mkdir(parents=True, exist_ok=True)
    previous = directory / f"before_restore_{datetime.now().strftime(TIME_FORMAT)}.sqlite3"
    if database.is_file():
        _save_copy(database, previous)
    _copy_database(backup, database)
    return previous


def run_backups_in_background() -> None:
    threading.Thread(target=_run_backups, name="database-backup", daemon=True).start()


def _run_backups() -> None:
    while True:
        try:
            backup = create_backup()
            if backup:
                logger.info("Database backup: %s", backup)
        except Exception:
            # The game goes on without a backup, but the owner must see it
            logger.exception("Database backup failed")
        time.sleep(INTERVAL_SECONDS)


def _get_database_path() -> Path:
    return Path(settings.DATABASES["default"]["NAME"])


def _copy_database(source: Path, target: Path) -> None:
    """A plain file copy during a game could miss the changes that are still in the -wal file."""
    with closing(sqlite3.connect(source, timeout=20)) as source_db, closing(sqlite3.connect(target, timeout=20)) as target_db:
        source_db.backup(target_db)
    _check_database(target)


def _save_copy(database: Path, target: Path) -> None:
    _copy_database(database, target)
    with closing(sqlite3.connect(target)) as copy:
        copy.execute("PRAGMA journal_mode=DELETE")  # one file, without -wal and -shm next to it


def _check_database(path: Path) -> None:
    if not path.is_file():
        raise BackupError(f"The file {path} does not exist")
    try:
        with closing(sqlite3.connect(path)) as database:
            result = database.execute("PRAGMA integrity_check").fetchone()[0]
            has_tables = database.execute("SELECT 1 FROM sqlite_master WHERE name = 'django_migrations'").fetchone()
    except sqlite3.DatabaseError as error:
        raise BackupError(f"{path} is damaged: {error}") from error
    if result != "ok" or not has_tables:
        raise BackupError(f"{path} is damaged or is not a database of this site: {result}")


def _delete_old_backups() -> None:
    backups = get_backups()
    newest_of_day = {}
    for backup in backups:
        newest_of_day.setdefault(NAME_PATTERN.fullmatch(backup.name).group(1), backup)
    kept = {*backups[:KEEP_NEWEST], *list(newest_of_day.values())[:KEEP_DAYS]}
    for backup in backups:
        if backup not in kept:
            backup.unlink(missing_ok=True)


def _delete_abandoned_files(directory: Path) -> None:
    """Left when the site was closed in the middle of a backup."""
    for path in directory.glob("unfinished_*.tmp*"):
        if time.time() - path.stat().st_mtime > ABANDONED_AFTER_SECONDS:
            path.unlink(missing_ok=True)
