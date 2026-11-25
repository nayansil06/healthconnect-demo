from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from appointments.models import Appointment
from billing.models import Invoice, Payment
from clinical.models import MedicalRecord
from core.models import Department, Employee, PatientCareAssignment
from patients.models import Patient
from pharmacy.models import Medicine, MedicineBatch, Dispense
from clinical.models import Prescription, PrescriptionItem
from laboratory.models import LabTest, LabOrder
from notifications.models import Notification
from django.contrib.auth.models import Group
from auditlog.models import AuditEvent

User=get_user_model()
class AccessControlTests(TestCase):
    def setUp(self):
        self.patient_user=User.objects.create_user('patient1',password='Strong-demo-pass-75',role='PATIENT')
        self.other_user=User.objects.create_user('patient2',password='Strong-demo-pass-75',role='PATIENT')
        self.patient=Patient.objects.create(user=self.patient_user,patient_id='P-100',full_name='Asha Demo')
        self.other=Patient.objects.create(user=self.other_user,patient_id='P-101',full_name='Neel Demo')
    def test_patient_lists_only_own_record(self):
        self.client.login(username='patient1',password='Strong-demo-pass-75')
        response=self.client.get(reverse('patients'))
        self.assertContains(response,'Asha Demo'); self.assertNotContains(response,'Neel Demo')
    def test_patient_cannot_open_another_patient(self):
        self.client.login(username='patient1',password='Strong-demo-pass-75')
        self.assertEqual(self.client.get(reverse('patient_detail',args=[self.other.pk])).status_code,404)
    def test_patient_booking_patient_field_is_scoped(self):
        self.client.login(username='patient1',password='Strong-demo-pass-75')
        response=self.client.get(reverse('appointment_create'))
        self.assertContains(response,'Asha Demo'); self.assertNotContains(response,'Neel Demo')
    def test_patient_can_update_only_contact_fields(self):
        self.client.login(username='patient1',password='Strong-demo-pass-75')
        response=self.client.post(reverse('patient_contact_edit'),{'email':'updated@example.test','phone':'555-0100','address':'New fictional address','emergency_contact':'Friend · 555-0101'})
        self.assertEqual(response.status_code,302); self.patient.refresh_from_db(); self.patient_user.refresh_from_db(); self.assertEqual(self.patient.email,'updated@example.test'); self.assertEqual(self.patient_user.email,'updated@example.test'); self.assertEqual(self.patient.full_name,'Asha Demo')
    def test_unauthenticated_dashboard_redirects_to_login(self):
        response=self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code,302); self.assertIn('/accounts/login/',response.url)
    def test_registration_creates_patient_only_account(self):
        response=self.client.post(reverse('register'),{'username':'newportal','first_name':'Mira','last_name':'Example','email':'mira@example.test','password1':'A-long-demo-password-94','password2':'A-long-demo-password-94'})
        self.assertEqual(response.status_code,302); user=User.objects.get(username='newportal'); self.assertEqual(user.role,'PATIENT'); self.assertEqual(user.patient_profile.full_name,'Mira Example')
    def test_role_groups_follow_role_without_deleting_shared_group(self):
        old_group=Group.objects.get(name='HEALTHCONNECT:PATIENT')
        other_group=Group.objects.create(name='Local team')
        self.patient_user.groups.add(other_group)
        self.patient_user.role='DOCTOR'; self.patient_user.save()
        self.assertTrue(Group.objects.filter(pk=other_group.pk).exists())
        self.assertFalse(self.patient_user.groups.filter(pk=old_group.pk).exists())
        self.assertTrue(self.patient_user.groups.filter(name='HEALTHCONNECT:DOCTOR').exists())
    def test_admin_roles_receive_scoped_django_group_permissions(self):
        admin_user=User.objects.create_user('hospital-admin',password='Strong-demo-pass-75',role='HOSPITAL_ADMIN')
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.has_perm('accounts.add_user'))
        self.assertTrue(admin_user.has_perm('patients.change_patient'))
        self.assertFalse(admin_user.has_perm('auth.change_group'))
        self.client.force_login(admin_user)
        self.assertEqual(self.client.get('/employees/').status_code,200)
        self.assertEqual(self.client.get('/departments/').status_code,200)
        self.assertEqual(self.client.get('/admin/accounts/user/').status_code,200)
        self.assertContains(self.client.get('/dashboard/'),'Low-stock alerts')
    def test_auth_events_are_audited(self):
        self.client.login(username='patient1',password='Strong-demo-pass-75')
        self.assertTrue(AuditEvent.objects.filter(actor=self.patient_user,action='auth.login').exists())
        self.client.post(reverse('logout'))
        self.assertTrue(AuditEvent.objects.filter(actor=self.patient_user,action='auth.logout').exists())
    def test_doctor_only_opens_patient_with_appointment(self):
        doctor_user=User.objects.create_user('doctor',password='Strong-demo-pass-75',role='DOCTOR')
        dept=Department.objects.create(name='Cardiology')
        doctor=Employee.objects.create(user=doctor_user,employee_id='DOC-1',category='DOCTOR',designation='Physician',department=dept)
        Appointment.objects.create(patient=self.patient,doctor=doctor,department=dept,starts_at=timezone.now()+timedelta(days=1))
        self.client.login(username='doctor',password='Strong-demo-pass-75')
        self.assertEqual(self.client.get(reverse('patient_detail',args=[self.patient.pk])).status_code,200)
        self.assertEqual(self.client.get(reverse('patient_detail',args=[self.other.pk])).status_code,404)
    def test_nurse_needs_explicit_assignment(self):
        nurse_user=User.objects.create_user('nurse',password='Strong-demo-pass-75',role='NURSE')
        nurse=Employee.objects.create(user=nurse_user,employee_id='NUR-1',category='NURSE',designation='Nurse')
        self.client.login(username='nurse',password='Strong-demo-pass-75')
        self.assertEqual(self.client.get(reverse('patient_detail',args=[self.patient.pk])).status_code,404)
        PatientCareAssignment.objects.create(employee=nurse,patient=self.patient)
        self.assertEqual(self.client.get(reverse('patient_detail',args=[self.patient.pk])).status_code,200)

class DataIntegrityTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user('doctor',password='Strong-demo-pass-75',role='DOCTOR')
        self.patient=Patient.objects.create(patient_id='P-200',full_name='Test Patient')
        self.department=Department.objects.create(name='General Medicine')
        self.doctor=Employee.objects.create(user=self.user,employee_id='DOC-2',category='DOCTOR',designation='Physician',department=self.department)
    def test_unique_active_doctor_slot(self):
        slot=timezone.now()+timedelta(days=3)
        Appointment.objects.create(patient=self.patient,doctor=self.doctor,department=self.department,starts_at=slot)
        with self.assertRaises(IntegrityError),transaction.atomic():
            Appointment.objects.create(patient=self.patient,doctor=self.doctor,department=self.department,starts_at=slot)
    def test_dispense_is_atomic_and_prevents_negative_stock(self):
        medicine=Medicine.objects.create(name='Demo medicine')
        batch=MedicineBatch.objects.create(medicine=medicine,batch_number='B1',expires_on=timezone.localdate()+timedelta(days=90),quantity=3,unit_price=Decimal('2.50'))
        with self.assertRaises(ValidationError):
            Dispense.create(patient=self.patient,medicine=medicine,batch=batch,quantity=4,dispensed_by=self.user)
        batch.refresh_from_db(); self.assertEqual(batch.quantity,3); self.assertFalse(Dispense.objects.exists())
        Dispense.create(patient=self.patient,medicine=medicine,batch=batch,quantity=2,dispensed_by=self.user)
        batch.refresh_from_db(); self.assertEqual(batch.quantity,1)
    def test_invoice_balance_uses_decimal_payments(self):
        invoice=Invoice.objects.create(invoice_id='INV-1',patient=self.patient,description='Consultation',amount=Decimal('100.00'))
        Payment.objects.create(invoice=invoice,amount=Decimal('35.25'),recorded_by=self.user)
        self.assertEqual(invoice.balance,Decimal('64.75'))
    def test_patient_record_is_attributed(self):
        record=MedicalRecord.objects.create(patient=self.patient,author=self.user,category='CONSULTATION',title='Visit note',content='Recorded by care team.')
        self.assertEqual(record.author,self.user)
    def test_pdf_generation_and_patient_ownership(self):
        rx=Prescription.objects.create(prescription_id='RX-PDF-1',patient=self.patient,doctor=self.doctor,diagnosis='Test diagnosis',finalized_at=timezone.now())
        PrescriptionItem.objects.create(prescription=rx,medicine_name='Example medicine',dosage='1 tablet',frequency='Daily',duration='5 days')
        patient_user=User.objects.create_user('portal-owner',password='Strong-demo-pass-75',role='PATIENT')
        self.patient.user=patient_user; self.patient.save(update_fields=['user'])
        self.client.login(username='portal-owner',password='Strong-demo-pass-75')
        response=self.client.get(reverse('prescription_pdf',args=[rx.pk]))
        self.assertEqual(response.status_code,200); self.assertEqual(response['Content-Type'],'application/pdf'); self.assertTrue(response.content.startswith(b'%PDF'))
        other=User.objects.create_user('portal-other',password='Strong-demo-pass-75',role='PATIENT')
        self.client.login(username='portal-other',password='Strong-demo-pass-75')
        self.assertEqual(self.client.get(reverse('prescription_pdf',args=[rx.pk])).status_code,404)
    def test_doctor_creates_reviews_and_finalizes_prescription(self):
        Appointment.objects.create(patient=self.patient,doctor=self.doctor,department=self.department,starts_at=timezone.now()+timedelta(days=4))
        self.client.login(username='doctor',password='Strong-demo-pass-75')
        self.assertContains(self.client.get(reverse('prescription_create')),'Add another medicine')
        response=self.client.post(reverse('prescription_create'),{'patient':self.patient.pk,'diagnosis':'Demo diagnosis','instructions':'Fictional test record','items-TOTAL_FORMS':'1','items-INITIAL_FORMS':'0','items-MIN_NUM_FORMS':'0','items-MAX_NUM_FORMS':'1000','items-0-id':'','items-0-medicine_name':'Demo medicine','items-0-strength':'Sample strength','items-0-dosage':'Example dosage','items-0-frequency':'Example frequency','items-0-duration':'Example duration','items-0-route':'Example route','items-0-instructions':'Not for clinical use'})
        self.assertEqual(response.status_code,302); rx=Prescription.objects.get(patient=self.patient,doctor=self.doctor)
        self.assertIsNone(rx.finalized_at); self.assertEqual(rx.items.count(),1)
        self.assertEqual(self.client.get(reverse('prescription_detail',args=[rx.pk])).status_code,200)
        response=self.client.post(reverse('prescription_finalize',args=[rx.pk])); self.assertEqual(response.status_code,302)
        rx.refresh_from_db(); self.assertIsNotNone(rx.finalized_at)
    def test_invoice_pdf_generation(self):
        accountant=User.objects.create_user('accountant-pdf',password='Strong-demo-pass-75',role='ACCOUNTANT')
        invoice=Invoice.objects.create(invoice_id='INV-PDF-1',patient=self.patient,description='Consultation fee',amount=Decimal('80.00'))
        self.client.login(username='accountant-pdf',password='Strong-demo-pass-75')
        response=self.client.get(reverse('invoice_pdf',args=[invoice.pk]))
        self.assertEqual(response.status_code,200); self.assertEqual(response['Content-Type'],'application/pdf'); self.assertTrue(response.content.startswith(b'%PDF'))
    def test_lab_result_is_limited_to_lab_technician(self):
        test=LabTest.objects.create(name='CBC')
        order=LabOrder.objects.create(patient=self.patient,test=test,requested_by=self.user)
        self.client.login(username='doctor',password='Strong-demo-pass-75')
        self.assertEqual(self.client.get(reverse('lab_result',args=[order.pk])).status_code,403)
        tech=User.objects.create_user('labtech',password='Strong-demo-pass-75',role='LAB_TECH')
        self.client.login(username='labtech',password='Strong-demo-pass-75')
        response=self.client.post(reverse('lab_result',args=[order.pk]),{'result':'Within expected range'})
        self.assertEqual(response.status_code,302); order.refresh_from_db(); self.assertEqual(order.status,'COMPLETED'); self.assertEqual(order.approved_by,tech)
    def test_accountant_payment_endpoint_records_partial_payment(self):
        accountant=User.objects.create_user('accountant',password='Strong-demo-pass-75',role='ACCOUNTANT')
        invoice=Invoice.objects.create(invoice_id='INV-PAY-1',patient=self.patient,description='Consultation',amount=Decimal('100.00'))
        self.client.login(username='accountant',password='Strong-demo-pass-75')
        response=self.client.post(reverse('payment_create',args=[invoice.pk]),{'amount':'25.00','reference':'CASH-01'})
        self.assertEqual(response.status_code,302); invoice.refresh_from_db(); self.assertEqual(invoice.status,'PARTIAL'); self.assertEqual(invoice.balance,Decimal('75.00'))
    def test_final_payment_marks_invoice_paid(self):
        accountant=User.objects.create_user('accountant-full',password='Strong-demo-pass-75',role='ACCOUNTANT')
        invoice=Invoice.objects.create(invoice_id='INV-PAY-FULL',patient=self.patient,description='Consultation',amount=Decimal('40.00'))
        self.client.login(username='accountant-full',password='Strong-demo-pass-75')
        self.client.post(reverse('payment_create',args=[invoice.pk]),{'amount':'40.00','reference':'CASH-02'})
        invoice.refresh_from_db(); self.assertEqual(invoice.status,'PAID'); self.assertEqual(invoice.balance,Decimal('0.00'))
    def test_appointment_status_transition_is_validated(self):
        receptionist=User.objects.create_user('frontdesk',password='Strong-demo-pass-75',role='RECEPTIONIST')
        appt=Appointment.objects.create(patient=self.patient,doctor=self.doctor,department=self.department,starts_at=timezone.now()+timedelta(days=2))
        self.client.login(username='frontdesk',password='Strong-demo-pass-75')
        response=self.client.post(reverse('appointment_status',args=[appt.pk,'CHECKED_IN']))
        self.assertEqual(response.status_code,302); appt.refresh_from_db(); self.assertEqual(appt.status,'CHECKED_IN')
        self.assertEqual(self.client.post(reverse('appointment_status',args=[appt.pk,'COMPLETED'])).status_code,400)
    def test_notification_inbox_is_private_and_read_state_updates(self):
        patient_user=User.objects.create_user('notify-owner',password='Strong-demo-pass-75',role='PATIENT')
        note=Notification.objects.create(recipient=patient_user,category='APPOINTMENT',title='Visit reminder',message='Reminder.')
        other_user=User.objects.create_user('notify-other',password='Strong-demo-pass-75',role='PATIENT')
        other_note=Notification.objects.create(recipient=other_user,category='SYSTEM',title='Private',message='Private.')
        self.client.login(username='notify-owner',password='Strong-demo-pass-75')
        response=self.client.get(reverse('notifications')); self.assertContains(response,'Visit reminder'); self.assertNotContains(response,'Private')
        self.client.post(reverse('notification_read',args=[note.pk])); note.refresh_from_db(); self.assertIsNotNone(note.read_at)
        self.assertEqual(self.client.post(reverse('notification_read',args=[other_note.pk])).status_code,404)
