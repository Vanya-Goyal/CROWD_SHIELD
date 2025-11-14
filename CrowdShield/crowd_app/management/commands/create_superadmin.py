from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from crowd_app.models import UserProfile


class Command(BaseCommand):
    help = 'Creates a superadmin user'

    def add_arguments(self, parser):
        parser.add_argument('--username', type=str, help='Username for superadmin', default='superadmin')
        parser.add_argument('--email', type=str, help='Email for superadmin', default='superadmin@crowdshield.com')
        parser.add_argument('--password', type=str, help='Password for superadmin')

    def handle(self, *args, **options):
        username = options['username']
        email = options['email']
        password = options['password']

        # Check if superadmin already exists
        existing_superadmin = UserProfile.objects.filter(role='superadmin').first()
        if existing_superadmin:
            self.stdout.write(
                self.style.WARNING(f'Superadmin already exists: {existing_superadmin.user.username}')
            )
            return

        # Create user
        if password:
            user = User.objects.create_user(username=username, email=email, password=password)
        else:
            # Generate a random password if not provided
            from django.utils.crypto import get_random_string
            password = get_random_string(12)
            user = User.objects.create_user(username=username, email=email, password=password)
            self.stdout.write(
                self.style.WARNING(f'Password not provided. Generated password: {password}')
            )

        # Create superadmin profile
        UserProfile.objects.create(user=user, role='superadmin')

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created superadmin: {username}')
        )
        if not options['password']:
            self.stdout.write(
                self.style.WARNING(f'Please save this password: {password}')
            )

