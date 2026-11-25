import sys

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.mail import send_mail


class Command(BaseCommand):
    help = 'Send one plain demo email to a mailbox you control.'

    def add_arguments(self, parser):
        parser.add_argument('recipient', help='Your own test mailbox (or one managed by your parent/guardian).')

    def handle(self, *args, **options):
        expected_backend = 'core.email_backends.BrevoEmailBackend'
        if settings.EMAIL_BACKEND != expected_backend:
            raise CommandError('Brevo is not enabled. Set BREVO_API_KEY before running this command.')
        if not sys.stdin.isatty():
            raise CommandError('Run this command in an interactive terminal so you can confirm the test mailbox.')

        recipient = options['recipient'].strip()
        self.stdout.write('This sends a fictional demo message with no patient details.')
        confirmation = input(f'Type {recipient} to confirm it is a mailbox you control: ').strip()
        if confirmation != recipient:
            raise CommandError('The address did not match. No email was sent.')

        sent = send_mail(
            subject='HealthConnect demo email test',
            message='This is a fictional HealthConnect delivery test. It contains no patient information.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        if sent != 1:
            raise CommandError('Brevo did not accept the demo email request.')
        self.stdout.write(self.style.SUCCESS('Brevo accepted the test request. Check your inbox and spam folder.'))
