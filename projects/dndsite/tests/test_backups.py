import sqlite3
from contextlib import closing
from datetime import datetime, timedelta

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from service import backup_services
from service.backup_services import BackupError, create_backup, get_backups, restore_backup


@pytest.fixture
def database(tmp_path, settings, monkeypatch):
    path = tmp_path / "site" / "db.sqlite3"
    path.parent.mkdir()
    settings.TEST_DATABASE = path
    monkeypatch.setattr(backup_services, "_get_database_path", lambda: settings.TEST_DATABASE)
    settings.BACKUP_DIR = tmp_path / "backups"
    connection = sqlite3.connect(path, isolation_level=None)
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("CREATE TABLE django_migrations (name)")
    connection.execute("CREATE TABLE hero (hp)")
    yield connection
    connection.close()


def read(path):
    with closing(sqlite3.connect(path)) as connection:
        return [row[0] for row in connection.execute("SELECT hp FROM hero")]


@pytest.fixture
def clock(monkeypatch):
    """Every backup is one minute later than the last one, unless a test moves the clock."""
    class Clock:
        now_value = datetime(2026, 1, 1, 12)

        def now(self):
            self.now_value += timedelta(minutes=1)
            return self.now_value
    clock = Clock()
    monkeypatch.setattr(backup_services, "datetime", clock)
    return clock


def test_backup_has_changes_that_are_not_in_the_main_file_yet(database, clock):
    database.execute("INSERT INTO hero VALUES (7)")  # the connection is open, so it is only in the -wal file
    backup = create_backup()
    assert read(backup) == [7]
    assert [path.name for path in backup.parent.iterdir()] == [backup.name]


def test_restart_without_changes_makes_no_backup(database, clock):
    assert create_backup()
    assert [create_backup() for _ in range(3)] == [None] * 3
    database.execute("INSERT INTO hero VALUES (1)")
    assert create_backup()
    assert len(get_backups()) == 2


def test_old_backups_are_deleted_but_one_per_day_stays(database, clock):
    foreign = backup_services.Path(backup_services.settings.BACKUP_DIR) / "my_notes.sqlite3"
    foreign.parent.mkdir()
    foreign.write_text("x")
    for day in range(35):
        clock.now_value = datetime(2026, 1, 1, 12) + timedelta(days=day * 7)  # one game a week
        for _ in range(12 if day == 34 else 1):
            database.execute("INSERT INTO hero VALUES (1)")
            create_backup()
    backups = get_backups()
    days = [path.name[3:13] for path in backups]
    assert len(set(days)) == 30
    assert days.count(days[0]) == 10  # all of the newest ones
    assert len(backups) == 39
    assert len(read(backups[0])) == 34 + 12
    assert foreign.exists()


def test_damaged_database_does_not_push_out_good_backups(database, clock, settings):
    good = create_backup()
    database.close()
    settings.TEST_DATABASE.write_bytes(b"broken" * 1000)
    with pytest.raises((BackupError, sqlite3.DatabaseError)):
        create_backup()
    assert get_backups() == [good]
    assert len(list(good.parent.iterdir())) == 1


def test_missing_database_is_not_created(database, settings):
    settings.TEST_DATABASE = settings.BACKUP_DIR / "none.sqlite3"
    with pytest.raises(BackupError):
        create_backup()
    assert not settings.BACKUP_DIR.exists()


def test_failed_backup_does_not_stop_the_site(monkeypatch, caplog):
    class Stop(Exception):
        pass

    def fail():
        raise OSError("disk is gone")

    def stop(seconds):
        assert seconds == 3600
        raise Stop
    monkeypatch.setattr(backup_services, "create_backup", fail)
    monkeypatch.setattr(backup_services.time, "sleep", stop)
    monkeypatch.setattr(backup_services.logging.getLogger("django"), "propagate", True)
    with pytest.raises(Stop):  # it reached the wait for the next hour
        backup_services._run_backups()
    assert "disk is gone" in caplog.text


def test_restore_returns_the_data_and_keeps_the_previous(database, clock, settings):
    database.execute("INSERT INTO hero VALUES (1)")
    backup = create_backup()
    database.execute("UPDATE hero SET hp = 2")
    previous = restore_backup(backup)
    assert read(settings.TEST_DATABASE) == [1]
    assert database.execute("SELECT hp FROM hero").fetchall() == [(1,)]  # also an open connection sees it
    assert read(previous) == [2]


def test_restore_refuses_a_wrong_file(database, clock, settings, tmp_path):
    database.execute("INSERT INTO hero VALUES (5)")
    broken = tmp_path / "broken.sqlite3"
    broken.write_bytes(b"x" * 5000)
    sqlite3.connect(tmp_path / "other.sqlite3").close()
    for path in (broken, tmp_path / "other.sqlite3", tmp_path / "none.sqlite3"):
        with pytest.raises(BackupError):
            restore_backup(path)
    assert read(settings.TEST_DATABASE) == [5]


def test_commands(database, clock, capsys):
    call_command("restore_db")
    assert "No backups" in capsys.readouterr().out
    call_command("backup_db")
    name = get_backups()[0].name
    call_command("restore_db")
    assert name in capsys.readouterr().out
    call_command("restore_db", name)
    assert "Restored" in capsys.readouterr().out
    with pytest.raises(CommandError):
        call_command("restore_db", "none.sqlite3")
