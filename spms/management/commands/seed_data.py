"""
Bootstrap a local staff account without shipping bundled student demo data.
Usage: python manage.py seed_data --username admin --password admin123
"""

from django.core.management.base import BaseCommand

from users.models import CustomUser


class Command(BaseCommand):
    help = 'Create or update a local admin account. Student demo data is intentionally not bundled.'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='admin', help='Admin username')
        parser.add_argument('--password', default='admin123', help='Admin password')
        parser.add_argument('--email', default='admin@spms.local', help='Admin email')
        parser.add_argument('--first-name', default='SPMS', help='Admin first name')
        parser.add_argument('--last-name', default='Admin', help='Admin last name')

    def handle(self, *args, **options):
        user, created = CustomUser.objects.update_or_create(
            username=options['username'],
            defaults={
                'email': options['email'],
                'first_name': options['first_name'],
                'last_name': options['last_name'],
                'role': 'admin',
                'is_active': True,
                'is_superuser': True,
            },
        )
        user.set_password(options['password'])
        user.is_staff = True
        user.is_superuser = True
        user.save()

        action = 'Created' if created else 'Updated'
        self.stdout.write(self.style.SUCCESS(f"{action} admin user '{user.username}'."))
        self.stdout.write('Import real student data with: python manage.py import_workbook <path-to-workbook.xlsx>')
