import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.urls import reverse

from auditlog.models import AuditEvent


logger = logging.getLogger(__name__)


def email_patient_portal_update(*, patient, request, actor, event):
    """Send a generic secure-portal notice for an active demo patient account."""
    if not getattr(settings, 'HEALTHCONNECT_DEMO_EMAILS', False):
        return
    if settings.EMAIL_BACKEND != 'core.email_backends.BrevoEmailBackend':
        return
    if not patient.user_id or not patient.user.is_active or not patient.user.email:
        return

    recipient = patient.user.email
    portal_url = request.build_absolute_uri(reverse('notifications'))

    def deliver():
        try:
            sent = send_mail(
                subject='A new update is available in your HealthConnect account',
                message=(
                    'There is a new update in your HealthConnect demo account. '
                    'Sign in to your patient portal to review it securely:\n\n'
                    f'{portal_url}\n\n'
                    'This message contains no medical or billing details. '
                    'If you were not expecting it, you can ignore this email.'
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                fail_silently=False,
            )
        except Exception:
            # Avoid logging recipient addresses or provider response details.
            logger.warning('HealthConnect demo portal email was not accepted by the configured provider.')
            return

        if sent:
            AuditEvent.objects.create(
                actor=actor,
                action='email.accepted',
                object_type='EmailNotice',
                object_id=event,
            )

    transaction.on_commit(deliver)
