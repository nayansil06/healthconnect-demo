from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings

from auditlog.models import AuditEvent
from notifications.services import email_patient_portal_update
from patients.models import Patient


@override_settings(
    HEALTHCONNECT_DEMO_EMAILS=True,
    EMAIL_BACKEND='core.email_backends.BrevoEmailBackend',
    DEFAULT_FROM_EMAIL='HealthConnect Demo <sender@example.test>',
    ALLOWED_HOSTS=['demo.example.test'],
)
class PatientEmailNoticeTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.patient_user = user_model.objects.create_user(
            username='demo-patient',
            email='controlled@example.test',
            password='demo-password-only',
            role='PATIENT',
        )
        self.patient = Patient.objects.create(
            user=self.patient_user,
            patient_id='DEMO-EMAIL-1',
            full_name='Demo Patient',
            email=self.patient_user.email,
        )
        self.actor = user_model.objects.create_user(
            username='demo-staff',
            password='demo-password-only',
            role='DOCTOR',
        )
        self.request = RequestFactory().post('/prescriptions/1/finalize/', HTTP_HOST='demo.example.test')

    @patch('notifications.services.send_mail', return_value=1)
    def test_sends_generic_notice_to_only_the_linked_patient_mailbox(self, send_mail):
        with self.captureOnCommitCallbacks(execute=True):
            email_patient_portal_update(
                patient=self.patient,
                request=self.request,
                actor=self.actor,
                event='prescription',
            )

        send_mail.assert_called_once()
        self.assertEqual(send_mail.call_args.kwargs['recipient_list'], ['controlled@example.test'])
        self.assertIn('/notifications/', send_mail.call_args.kwargs['message'])
        self.assertNotIn('Demo Patient', send_mail.call_args.kwargs['message'])
        self.assertEqual(
            AuditEvent.objects.filter(actor=self.actor, action='email.accepted', object_id='prescription').count(),
            1,
        )

    @override_settings(HEALTHCONNECT_DEMO_EMAILS=False)
    @patch('notifications.services.send_mail')
    def test_demo_email_flag_off_sends_nothing(self, send_mail):
        email_patient_portal_update(
            patient=self.patient,
            request=self.request,
            actor=self.actor,
            event='invoice',
        )
        send_mail.assert_not_called()

    @patch('notifications.services.send_mail')
    def test_patient_without_active_portal_account_gets_no_email(self, send_mail):
        self.patient.user.is_active = False
        self.patient.user.save(update_fields=['is_active'])
        email_patient_portal_update(
            patient=self.patient,
            request=self.request,
            actor=self.actor,
            event='lab-result',
        )
        send_mail.assert_not_called()
