import uuid
from decimal import Decimal
from io import BytesIO
from datetime import timedelta
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.db import IntegrityError, transaction
from django.db.models import Sum, F, Value
from django.db.models.functions import Coalesce
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from accounts.models import User
from appointments.models import Appointment
from auditlog.models import AuditEvent
from billing.models import Invoice
from core.forms import AppointmentForm, PatientForm, PatientContactForm, PatientRegistrationForm, MedicalRecordForm, PrescriptionForm, PrescriptionItemFormSet, LabOrderForm, LabResultForm, DispenseForm, InvoiceForm, PaymentForm
from core.models import Department, Employee, PatientCareAssignment
from core.permissions import roles_allowed, is_patient_owner
from patients.models import Patient
from clinical.models import MedicalRecord, Prescription
from laboratory.models import LabOrder
from pharmacy.models import Dispense
from billing.models import Payment
from notifications.models import Notification
from notifications.services import email_patient_portal_update
from pharmacy.models import Medicine

def home(request):
    return render(request,'core/home.html')

def register(request):
    if request.method=='POST':
        form=PatientRegistrationForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user=form.save(commit=False); user.role=User.Role.PATIENT; user.save()
                patient=Patient.objects.create(user=user,patient_id='HC-'+uuid.uuid4().hex[:10].upper(),full_name=user.get_full_name(),email=user.email)
                AuditEvent.objects.create(actor=user,action='patient.self_registered',object_type='Patient',object_id=patient.patient_id)
            login(request,user); messages.success(request,'Your patient account is ready. Complete your profile when convenient.'); return redirect('dashboard')
    else: form=UserCreationForm()
    return render(request,'core/form.html',{'form':form,'title':'Create a patient account'})

@roles_allowed(*[r for r,_ in User.Role.choices])
def dashboard(request):
    today=timezone.localdate(); role=request.user.role
    appointments=Appointment.objects.select_related('patient','doctor__user','department')
    if role=='PATIENT':
        patient=Patient.objects.filter(user=request.user).first()
        appointments=appointments.filter(patient=patient) if patient else appointments.none()
    elif role=='DOCTOR': appointments=appointments.filter(doctor__user=request.user)
    elif role=='NURSE': appointments=appointments.filter(patient__care_assignments__employee__user=request.user).distinct()
    upcoming=appointments.filter(starts_at__gte=timezone.now()).exclude(status__in=['CANCELLED','COMPLETED'])[:8]
    low_stock=Medicine.objects.filter(active=True).annotate(stock=Coalesce(Sum('batches__quantity'),Value(0))).filter(stock__lte=F('reorder_level')).order_by('name')
    stock_alert_count=low_stock.count() if role in ('PHARMACIST','SUPER_ADMIN','HOSPITAL_ADMIN') or request.user.is_superuser else 0
    low_stock=low_stock[:8] if stock_alert_count else []
    context={'role':request.user.get_role_display(),'patient_count':Patient.objects.count(),'employee_count':Employee.objects.filter(active=True).count(),'doctor_count':Employee.objects.filter(category='DOCTOR',active=True).count(),'department_count':Department.objects.filter(active=True).count(),'today_count':Appointment.objects.filter(starts_at__date=today).count(),'pending_count':Appointment.objects.filter(status='PENDING').count(),'upcoming':upcoming,'recent_patients':Patient.objects.order_by('-created_at')[:6],'low_stock':low_stock}
    if role in ('SUPER_ADMIN','HOSPITAL_ADMIN') or request.user.is_superuser:
        context['revenue_total']=Invoice.objects.filter(status='PAID').aggregate(total=Sum('amount'))['total'] or 0
        context['outstanding_count']=Invoice.objects.filter(status__in=['PENDING','PARTIAL']).count()
        context['stock_alert_count']=stock_alert_count
        context['audit']=AuditEvent.objects.select_related('actor')[:6]
    return render(request,'core/dashboard.html',context)

@roles_allowed('SUPER_ADMIN','HOSPITAL_ADMIN','RECEPTIONIST','DOCTOR','NURSE','PATIENT')
def patient_list(request):
    qs=Patient.objects.select_related('user').order_by('full_name')
    if request.user.role=='PATIENT': qs=qs.filter(user=request.user)
    elif request.user.role=='NURSE': qs=qs.filter(care_assignments__employee__user=request.user)
    q=request.GET.get('q','').strip()
    if q: qs=qs.filter(full_name__icontains=q) | qs.filter(patient_id__icontains=q)
    return render(request,'core/patients.html',{'patients':qs,'query':q,'can_add':request.user.role in ('SUPER_ADMIN','HOSPITAL_ADMIN','RECEPTIONIST')})

@roles_allowed('SUPER_ADMIN','HOSPITAL_ADMIN','RECEPTIONIST')
def patient_create(request):
    form=PatientForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        patient=form.save(commit=False); patient.patient_id='HC-'+uuid.uuid4().hex[:10].upper(); patient.save()
        AuditEvent.objects.create(actor=request.user,action='patient.created',object_type='Patient',object_id=patient.patient_id)
        messages.success(request,'Patient registered.'); return redirect('patients')
    return render(request,'core/form.html',{'form':form,'title':'Register patient'})

@roles_allowed('SUPER_ADMIN','HOSPITAL_ADMIN','RECEPTIONIST','DOCTOR','NURSE','PATIENT')
def patient_detail(request,pk):
    patient=get_object_or_404(Patient.objects.select_related('user'),pk=pk)
    if request.user.role=='PATIENT' and not is_patient_owner(request.user,patient): return HttpResponse('Not found',status=404)
    if request.user.role=='DOCTOR' and not Appointment.objects.filter(patient=patient,doctor__user=request.user).exists(): return HttpResponse('Not found',status=404)
    if request.user.role=='NURSE' and not PatientCareAssignment.objects.filter(patient=patient,employee__user=request.user).exists(): return HttpResponse('Not found',status=404)
    prescriptions=patient.prescriptions.order_by('-created_at')
    if request.user.role=='PATIENT': prescriptions=prescriptions.filter(finalized_at__isnull=False)
    return render(request,'core/patient_detail.html',{'patient':patient,'appointments':patient.appointments.select_related('doctor__user','department')[:12],'records':patient.medical_records.select_related('author')[:10],'prescriptions':prescriptions[:10]})

@roles_allowed('PATIENT')
def patient_contact_edit(request):
    patient=get_object_or_404(Patient,user=request.user); form=PatientContactForm(request.POST or None,instance=patient)
    if request.method=='POST' and form.is_valid():
        patient=form.save(); request.user.email=patient.email; request.user.save(update_fields=['email'])
        AuditEvent.objects.create(actor=request.user,action='patient.contact_updated',object_type='Patient',object_id=patient.patient_id); messages.success(request,'Your contact details were updated.'); return redirect('patient_detail',pk=patient.pk)
    return render(request,'core/form.html',{'form':form,'title':'Update contact details'})

@roles_allowed('SUPER_ADMIN','HOSPITAL_ADMIN','RECEPTIONIST','DOCTOR','PATIENT')
def appointment_list(request):
    qs=Appointment.objects.select_related('patient','doctor__user','department')
    if request.user.role=='PATIENT': qs=qs.filter(patient__user=request.user)
    elif request.user.role=='DOCTOR': qs=qs.filter(doctor__user=request.user)
    return render(request,'core/appointments.html',{'appointments':qs[:100],'can_book':request.user.role in ('SUPER_ADMIN','HOSPITAL_ADMIN','RECEPTIONIST','PATIENT')})

@roles_allowed('SUPER_ADMIN','HOSPITAL_ADMIN','RECEPTIONIST','PATIENT')
def appointment_create(request):
    form=AppointmentForm(request.POST or None,user=request.user)
    if request.method=='POST' and form.is_valid():
        appt=form.save(commit=False); appt.created_by=request.user
        if appt.starts_at <= timezone.now(): form.add_error('starts_at','Choose a future appointment time.')
        elif appt.doctor.category!='DOCTOR' or not appt.doctor.active: form.add_error('doctor','Choose an active doctor.')
        elif appt.doctor.department_id and appt.doctor.department_id!=appt.department_id: form.add_error('doctor','Choose a doctor assigned to the selected department.')
        else:
            try:
                with transaction.atomic(): appt.save()
                AuditEvent.objects.create(actor=request.user,action='appointment.booked',object_type='Appointment',object_id=str(appt.pk))
                if appt.patient.user_id: Notification.objects.create(recipient=appt.patient.user,category='APPOINTMENT',title='Appointment booked',message=f'Your visit is scheduled for {timezone.localtime(appt.starts_at):%b %d, %Y at %H:%M}.',link='/appointments/')
                messages.success(request,'Appointment booked.'); return redirect('appointments')
            except IntegrityError: form.add_error('starts_at','That doctor already has an appointment at this time.')
    return render(request,'core/form.html',{'form':form,'title':'Book an appointment'})

@roles_allowed('SUPER_ADMIN','HOSPITAL_ADMIN','RECEPTIONIST','DOCTOR')
def appointment_status(request,pk,status):
    appt=get_object_or_404(Appointment,pk=pk)
    if request.method!='POST': return HttpResponse(status=405)
    transitions={'PENDING':{'CONFIRMED','CANCELLED','CHECKED_IN','NO_SHOW'},'CONFIRMED':{'CANCELLED','CHECKED_IN','NO_SHOW'},'CHECKED_IN':{'CANCELLED','IN_PROGRESS'},'IN_PROGRESS':{'COMPLETED'},'COMPLETED':set(),'CANCELLED':set(),'NO_SHOW':set()}
    allowed={'CANCELLED','CHECKED_IN','IN_PROGRESS','COMPLETED','NO_SHOW','CONFIRMED'}
    if status not in allowed: return HttpResponse(status=400)
    if status not in transitions.get(appt.status,set()): return HttpResponse('Invalid appointment status transition.',status=400)
    if request.user.role=='DOCTOR' and appt.doctor.user_id!=request.user.id: return HttpResponse(status=404)
    appt.status=status; appt.save(update_fields=['status','updated_at']); AuditEvent.objects.create(actor=request.user,action=f'appointment.{status.lower()}',object_type='Appointment',object_id=str(pk))
    if appt.patient.user_id: Notification.objects.create(recipient=appt.patient.user,category='APPOINTMENT',title='Appointment updated',message=f'Your appointment status is now {appt.get_status_display()}.',link='/appointments/')
    messages.success(request,'Appointment status updated.'); return redirect('appointments')

@roles_allowed('SUPER_ADMIN','HOSPITAL_ADMIN')
def audit_list(request): return render(request,'core/audit.html',{'events':AuditEvent.objects.select_related('actor')[:200]})

@roles_allowed('SUPER_ADMIN','HOSPITAL_ADMIN')
def employee_list(request):
    qs=Employee.objects.select_related('user','department').order_by('category','user__last_name')
    if request.GET.get('category'): qs=qs.filter(category=request.GET['category'])
    if request.GET.get('department'): qs=qs.filter(department_id=request.GET['department'])
    if request.GET.get('q'): qs=qs.filter(user__first_name__icontains=request.GET['q']) | qs.filter(user__last_name__icontains=request.GET['q']) | qs.filter(employee_id__icontains=request.GET['q'])
    return render(request,'core/employees.html',{'employees':qs,'departments':Department.objects.filter(active=True),'categories':Employee.Category.choices})

@roles_allowed('SUPER_ADMIN','HOSPITAL_ADMIN','PATIENT')
def department_list(request): return render(request,'core/departments.html',{'departments':Department.objects.filter(active=True).order_by('name')})

@roles_allowed(*[r for r,_ in User.Role.choices])
def notification_list(request): return render(request,'core/notifications.html',{'notifications':request.user.notifications.all()[:100],'unread_count':request.user.notifications.filter(read_at__isnull=True).count()})

@roles_allowed(*[r for r,_ in User.Role.choices])
def notification_read(request,pk):
    if request.method!='POST': return HttpResponse(status=405)
    n=get_object_or_404(Notification,pk=pk,recipient=request.user); n.read_at=timezone.now(); n.save(update_fields=['read_at','updated_at']); return redirect('notifications')

@roles_allowed(*[r for r,_ in User.Role.choices])
def notifications_read_all(request):
    if request.method!='POST': return HttpResponse(status=405)
    request.user.notifications.filter(read_at__isnull=True).update(read_at=timezone.now()); return redirect('notifications')

def _allowed_patient(user,patient):
    if user.is_superuser or user.is_hospital_admin: return True
    if user.role=='PATIENT': return patient.user_id==user.pk
    if user.role=='DOCTOR': return Appointment.objects.filter(patient=patient,doctor__user=user).exists()
    if user.role=='NURSE': return PatientCareAssignment.objects.filter(patient=patient,employee__user=user).exists()
    return False

@roles_allowed('DOCTOR','NURSE')
def record_create(request):
    form=MedicalRecordForm(request.POST or None)
    if request.user.role=='DOCTOR': form.fields['patient'].queryset=Patient.objects.filter(appointments__doctor__user=request.user).distinct()
    elif request.user.role=='NURSE': form.fields['patient'].queryset=Patient.objects.filter(care_assignments__employee__user=request.user).distinct()
    if request.user.role=='NURSE': form.fields['category'].choices=[('VITALS','Vitals'),('TREATMENT','Treatment')]
    if request.method=='POST' and form.is_valid():
        record=form.save(commit=False); record.author=request.user; record.save(); AuditEvent.objects.create(actor=request.user,action='medical_record.created',object_type='MedicalRecord',object_id=str(record.pk)); messages.success(request,'Clinical note saved.'); return redirect('patient_detail',pk=record.patient_id)
    return render(request,'core/form.html',{'form':form,'title':'Add clinical note'})

@roles_allowed('DOCTOR')
def prescription_create(request):
    employee=get_object_or_404(Employee,user=request.user,category='DOCTOR',active=True)
    form=PrescriptionForm(request.POST or None); form.fields['patient'].queryset=Patient.objects.filter(appointments__doctor=employee).distinct()
    instance=Prescription(doctor=employee,prescription_id='HC-RX-'+uuid.uuid4().hex[:10].upper())
    formset=PrescriptionItemFormSet(request.POST or None,instance=instance)
    if request.method=='POST' and form.is_valid() and formset.is_valid():
        active_items=[item for item in formset.cleaned_data if item and not item.get('DELETE') and item.get('medicine_name')]
        if not active_items: form.add_error(None,'Add at least one medicine before creating the prescription.')
        else:
            rx=form.save(commit=False); rx.doctor=employee; rx.prescription_id=instance.prescription_id; rx.save(); formset.instance=rx; formset.save(); AuditEvent.objects.create(actor=request.user,action='prescription.created',object_type='Prescription',object_id=rx.prescription_id); return redirect('prescription_detail',pk=rx.pk)
    return render(request,'core/formset.html',{'form':form,'formset':formset,'title':'Create prescription'})

@roles_allowed('DOCTOR','PATIENT','SUPER_ADMIN','HOSPITAL_ADMIN')
def prescription_detail(request,pk):
    rx=get_object_or_404(Prescription.objects.select_related('patient','doctor__user','doctor__department').prefetch_related('items'),pk=pk)
    if request.user.role=='DOCTOR' and rx.doctor.user_id!=request.user.pk: return HttpResponse(status=404)
    if request.user.role=='PATIENT' and (rx.patient.user_id!=request.user.pk or not rx.finalized_at): return HttpResponse(status=404)
    return render(request,'core/prescription_detail.html',{'prescription':rx})

@roles_allowed('DOCTOR')
def prescription_finalize(request,pk):
    rx=get_object_or_404(Prescription,pk=pk,doctor__user=request.user)
    if request.method!='POST' or rx.finalized_at: return HttpResponse(status=400)
    if not rx.items.exists(): return HttpResponse('Add at least one medicine before finalizing.',status=400)
    rx.finalized_at=timezone.now(); rx.save(update_fields=['finalized_at','updated_at']); AuditEvent.objects.create(actor=request.user,action='prescription.finalized',object_type='Prescription',object_id=rx.prescription_id)
    if rx.patient.user_id:
        Notification.objects.create(recipient=rx.patient.user,category='PRESCRIPTION',title='Prescription available',message=f'Your prescription {rx.prescription_id} is ready.',link=f'/prescriptions/{rx.pk}/pdf/')
        email_patient_portal_update(patient=rx.patient,request=request,actor=request.user,event='prescription')
    return redirect('prescription_pdf',pk=rx.pk)

@roles_allowed('DOCTOR','PATIENT','SUPER_ADMIN','HOSPITAL_ADMIN')
def prescription_pdf(request,pk):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    rx=get_object_or_404(Prescription.objects.select_related('patient','doctor__user','doctor__department'),pk=pk)
    if request.user.role=='PATIENT' and (not rx.finalized_at or rx.patient.user_id!=request.user.pk): return HttpResponse(status=404)
    if request.user.role=='DOCTOR' and rx.doctor.user_id!=request.user.pk: return HttpResponse(status=404)
    buf=BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=42,leftMargin=42,topMargin=46,bottomMargin=46); styles=getSampleStyleSheet(); story=[Paragraph('HEALTHCONNECT',styles['Title']),Paragraph('Prescription',styles['Heading2']),Spacer(1,12),Paragraph(f'<b>Prescription ID:</b> {rx.prescription_id} &nbsp;&nbsp; <b>Date:</b> {rx.created_at:%d %b %Y}',styles['Normal']),Paragraph(f'<b>Patient:</b> {rx.patient.full_name} ({rx.patient.patient_id})',styles['Normal']),Paragraph(f'<b>Doctor:</b> Dr. {rx.doctor.user.get_full_name()} &nbsp; <b>Department:</b> {rx.doctor.department or "—"}',styles['Normal']),Spacer(1,14),Paragraph(f'<b>Diagnosis:</b> {rx.diagnosis or "—"}',styles['Normal']),Spacer(1,10)]
    data=[['Medicine','Strength','Dosage','Frequency','Duration','Route']]+[[i.medicine_name,i.strength or '—',i.dosage,i.frequency,i.duration,i.route or '—'] for i in rx.items.all()]
    table=Table(data,repeatRows=1,colWidths=[115,65,75,83,65,60]); table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#547A91')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#DCE4EA')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F4F6F9')]),('FONTSIZE',(0,0),(-1,-1),8),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)])); story.extend([table,Spacer(1,14),Paragraph(f'<b>Instructions:</b> {rx.instructions or "—"}',styles['Normal']),Spacer(1,42),Paragraph('Doctor signature: ___________________________________',styles['Normal'])]); doc.build(story); response=HttpResponse(buf.getvalue(),content_type='application/pdf'); response['Content-Disposition']=f'inline; filename="{rx.prescription_id}.pdf"'; return response

@roles_allowed('DOCTOR')
def lab_order_create(request):
    form=LabOrderForm(request.POST or None); form.fields['patient'].queryset=Patient.objects.filter(appointments__doctor__user=request.user).distinct()
    if request.method=='POST' and form.is_valid():
        order=form.save(commit=False); order.requested_by=request.user; order.save(); AuditEvent.objects.create(actor=request.user,action='lab_order.created',object_type='LabOrder',object_id=str(order.pk)); return redirect('lab_orders')
    return render(request,'core/form.html',{'form':form,'title':'Request laboratory test'})

@roles_allowed('LAB_TECH','DOCTOR','SUPER_ADMIN','HOSPITAL_ADMIN','PATIENT')
def lab_order_list(request):
    qs=LabOrder.objects.select_related('patient','test','requested_by')
    if request.user.role=='PATIENT': qs=qs.filter(patient__user=request.user)
    return render(request,'core/lab_orders.html',{'orders':qs.order_by('-created_at')[:100]})

@roles_allowed('LAB_TECH')
def lab_result(request,pk):
    order=get_object_or_404(LabOrder,pk=pk); form=LabResultForm(request.POST or None,instance=order)
    if request.method=='POST' and form.is_valid():
        order=form.save(commit=False); order.status=LabOrder.Status.COMPLETED; order.approved_by=request.user; order.approved_at=timezone.now(); order.save(); AuditEvent.objects.create(actor=request.user,action='lab_result.approved',object_type='LabOrder',object_id=str(order.pk))
        if order.patient.user_id:
            Notification.objects.create(recipient=order.patient.user,category='LAB',title='Laboratory result available',message=f'Your {order.test.name} result is ready.',link='/laboratory/orders/')
            email_patient_portal_update(patient=order.patient,request=request,actor=request.user,event='lab-result')
        return redirect('lab_orders')
    return render(request,'core/form.html',{'form':form,'title':f'Enter result · {order.test.name}'})

@roles_allowed('PHARMACIST')
def dispense_create(request):
    form=DispenseForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        item=form.save(commit=False); item.dispensed_by=request.user
        try:
            Dispense.create(patient=item.patient,prescription=item.prescription,medicine=item.medicine,batch=item.batch,quantity=item.quantity,dispensed_by=request.user)
            AuditEvent.objects.create(actor=request.user,action='pharmacy.dispensed',object_type='Medicine',object_id=str(item.medicine_id)); messages.success(request,'Dispensing recorded and stock updated.'); return redirect('dashboard')
        except ValidationError as e: form.add_error(None,e.messages)
    return render(request,'core/form.html',{'form':form,'title':'Dispense medicine'})

@roles_allowed('ACCOUNTANT','SUPER_ADMIN','HOSPITAL_ADMIN')
def invoice_create(request):
    form=InvoiceForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        invoice=form.save(commit=False); invoice.invoice_id='HC-INV-'+uuid.uuid4().hex[:10].upper(); invoice.save(); AuditEvent.objects.create(actor=request.user,action='billing.invoice_created',object_type='Invoice',object_id=invoice.invoice_id)
        if invoice.patient.user_id:
            Notification.objects.create(recipient=invoice.patient.user,category='BILLING',title='New invoice',message=f'Invoice {invoice.invoice_id} is available.',link='/billing/invoices/')
            email_patient_portal_update(patient=invoice.patient,request=request,actor=request.user,event='invoice')
        return redirect('invoice_list')
    return render(request,'core/form.html',{'form':form,'title':'Create invoice'})

@roles_allowed('ACCOUNTANT','SUPER_ADMIN','HOSPITAL_ADMIN','PATIENT')
def invoice_list(request):
    qs=Invoice.objects.select_related('patient').prefetch_related('payments')
    if request.user.role=='PATIENT': qs=qs.filter(patient__user=request.user)
    return render(request,'core/invoices.html',{'invoices':qs.order_by('-created_at')[:100],'can_add':request.user.role!='PATIENT'})

@roles_allowed('ACCOUNTANT','SUPER_ADMIN','HOSPITAL_ADMIN')
def payment_create(request,pk):
    invoice=get_object_or_404(Invoice,pk=pk); form=PaymentForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        payment=form.save(commit=False); payment.invoice=invoice; payment.recorded_by=request.user
        with transaction.atomic():
            locked=Invoice.objects.select_for_update().get(pk=invoice.pk)
            if payment.amount>locked.balance: form.add_error('amount','Payment exceeds the outstanding balance.')
            else:
                Payment.objects.create(invoice=locked,amount=payment.amount,recorded_by=request.user,reference=payment.reference)
                locked.status='PAID' if locked.balance==0 else 'PARTIAL'; locked.save(update_fields=['status','updated_at'])
        if not form.errors:
            AuditEvent.objects.create(actor=request.user,action='billing.payment_recorded',object_type='Invoice',object_id=invoice.invoice_id)
            if invoice.patient.user_id:
                Notification.objects.create(recipient=invoice.patient.user,category='BILLING',title='Payment recorded',message=f'A payment was recorded for invoice {invoice.invoice_id}.',link='/billing/invoices/')
                email_patient_portal_update(patient=invoice.patient,request=request,actor=request.user,event='payment')
            return redirect('invoice_list')
    return render(request,'core/form.html',{'form':form,'title':f'Record payment · {invoice.invoice_id}'})

@roles_allowed('ACCOUNTANT','SUPER_ADMIN','HOSPITAL_ADMIN','PATIENT')
def invoice_pdf(request,pk):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    invoice=get_object_or_404(Invoice.objects.select_related('patient'),pk=pk)
    if request.user.role=='PATIENT' and invoice.patient.user_id!=request.user.pk: return HttpResponse(status=404)
    buf=BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4); styles=getSampleStyleSheet(); doc.build([Paragraph('HEALTHCONNECT · INVOICE',styles['Title']),Spacer(1,22),Paragraph(f'<b>Invoice:</b> {invoice.invoice_id}',styles['Normal']),Paragraph(f'<b>Patient:</b> {invoice.patient.full_name} ({invoice.patient.patient_id})',styles['Normal']),Paragraph(f'<b>Description:</b> {invoice.description}',styles['Normal']),Paragraph(f'<b>Total:</b> INR {invoice.amount}',styles['Normal']),Paragraph(f'<b>Paid:</b> INR {invoice.paid_total} &nbsp;&nbsp; <b>Balance:</b> INR {invoice.balance}',styles['Normal']),Paragraph(f'<b>Status:</b> {invoice.get_status_display()}',styles['Normal'])]); response=HttpResponse(buf.getvalue(),content_type='application/pdf'); response['Content-Disposition']=f'attachment; filename="{invoice.invoice_id}.pdf"'; return response

def health(request): return HttpResponse('HEALTHCONNECT is running.')
