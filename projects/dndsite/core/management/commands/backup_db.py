from django.core.management.base import BaseCommand, CommandError

from service.backup_services import BackupError, create_backup


class Command(BaseCommand):
    help = "Make a backup of the database now."

    def handle(self, *args, **options):
        try:
            backup = create_backup()
        except (BackupError, OSError) as error:
            raise CommandError(str(error))
        self.stdout.write(f"Saved: {backup}" if backup else "Nothing changed since the newest backup.")
