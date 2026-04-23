from django.core.management.base import BaseCommand, CommandError

from spms.services import import_workbook


class Command(BaseCommand):
    help = 'Import SPMS data from a validated .xlsx workbook.'

    def add_arguments(self, parser):
        parser.add_argument('workbook', help='Path to the .xlsx workbook to import.')

    def handle(self, *args, **options):
        workbook_path = options['workbook']
        result = import_workbook(workbook_path)
        if not result.success:
            for error in result.errors:
                self.stderr.write(
                    f"[{error['sheet']} row {error['row']}] {error['message']}"
                )
            raise CommandError('Workbook import failed.')

        for label in ['users', 'students', 'courses', 'enrollments', 'attendance', 'marks']:
            self.stdout.write(
                f"{label}: created {result.created[label]}, updated {result.updated[label]}"
            )
        self.stdout.write(self.style.SUCCESS('Workbook import completed successfully.'))
