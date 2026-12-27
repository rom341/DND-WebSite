from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from service.backup_services import BackupError, get_backups, restore_backup


class Command(BaseCommand):
    help = "Restore the database from a backup. Without a name it only lists the backups. Stop the site first."

    def add_arguments(self, parser):
        parser.add_argument("backup", nargs="?", help="file name from the list or a full path")

    def handle(self, *args, **options):
        if not options["backup"]:
            backups = get_backups()
            self.stdout.write("\n".join(backup.name for backup in backups) or f"No backups in {settings.BACKUP_DIR}")
            return
        try:
            previous = restore_backup(Path(settings.BACKUP_DIR) / options["backup"])
        except (BackupError, OSError) as error:
            raise CommandError(str(error))
        self.stdout.write(f"Restored. The previous data: {previous}\nNow run: python manage.py migrate")
