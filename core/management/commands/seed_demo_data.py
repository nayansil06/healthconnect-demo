from datetime import date, datetime, time, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import User
from core.models import Department, Employee
from patients.models import Patient
from appointments.models import Appointment
from laboratory.models import LabTest
from pharmacy.models import Medicine, MedicineBatch
from billing.models import Invoice
from clinical.models import MedicalRecord, Prescription, PrescriptionItem
from laboratory.models import LabOrder

DEPARTMENTS=['Cardiology','Neurology','Orthopedics','Dermatology','Pediatrics','General Medicine','Gynecology','ENT','Ophthalmology','Emergency','Radiology','Pathology','Pharmacy']
CATEGORIES=[('DOCTOR','Doctor','Dr'),('NURSE','Nurse','Nurse'),('RECEPTIONIST','Receptionist','Front Desk'),('PHARMACIST','Pharmacist','Pharmacist'),('LAB_TECH','Laboratory Technician','Lab Technician'),('ACCOUNTANT','Accountant','Accountant'),('ADMIN','Administrator','Hospital Administrator')]
FIRST=['Aarav','Mira','Ishaan','Anaya','Rohan','Diya','Kabir','Tara','Arjun','Meera','Dev','Sana','Nikhil','Ira','Vikram','Leela','Aditya','Naina','Karan','Asha','Rahul','Kiara','Neel','Riya']
LAST=['Sharma','Patel','Rao','Mehta','Nair','Kapoor','Iyer','Desai','Khan','Joshi','Menon','Sen','Kulkarni','Bose','Malhotra','Reddy','Das','Pillai','Verma','Chopra']
class Command(BaseCommand):
    help='Create fictional, repeatable HEALTHCONNECT demonstration data. Seeded accounts have no usable password.'
    def handle(self,*args,**opts):
        depts=[Department.objects.get_or_create(name=n,defaults={'description':f'{n} care services','consultation_fee':Decimal('750.00')})[0] for n in DEPARTMENTS]
        people=[]
        for ci,(cat,label,designation) in enumerate(CATEGORIES):
            for i in range(20):
                first=FIRST[(i+ci*3)%len(FIRST)]; last=LAST[(i*3+ci)%len(LAST)]; username=f'demo_{cat.lower()}_{i+1:02}'
                user,_=User.objects.get_or_create(username=username,defaults={'first_name':first,'last_name':last,'email':f'{username}@example.test','role':cat if cat!='ADMIN' else User.Role.HOSPITAL_ADMIN,'is_active':False})
                user.first_name=first; user.last_name=last; user.email=f'{username}@example.test'; user.role=cat if cat!='ADMIN' else User.Role.HOSPITAL_ADMIN; user.is_active=False; user.save(update_fields=['first_name','last_name','email','role','is_active','is_staff','is_superuser'])
                if user.has_usable_password(): user.set_unusable_password(); user.save(update_fields=['password'])
                emp,_=Employee.objects.update_or_create(user=user,defaults={'employee_id':f'HC-{cat[:3]}-{i+1:03}','category':cat,'department':depts[(i+ci)%len(depts)],'designation':designation,'gender':['F','M','O'][i%3],'date_of_birth':date(1970+i%22,1+(i%12),1),'address':f'{100+i} Sample Residency, Sector {(i%12)+1}, Example City','qualification':'MBBS, MD' if cat=='DOCTOR' else 'Professional certification','experience_years':2+(i*3)%24,'biography':f'{first} {last} supports patient-centered {label.lower()} services with a focus on clear communication and coordinated care.','shift':['Day','Evening','Night'][i%3],'joining_date':date(2020+i%5,1+(i%12),1),'phone':f'+91-90000-{ci:02}{i:03}'})
                if cat=='DOCTOR': people.append(emp)
        for department in depts:
            if not department.head_id:
                head=Employee.objects.filter(category='DOCTOR',department=department).first()
                if head: department.head=head; department.save(update_fields=['head','updated_at'])
        patients=[]
        for i in range(12):
            first=FIRST[(i+7)%len(FIRST)]; last=LAST[(i+11)%len(LAST)]; pid=f'DEMO-{i+1:04}'
            patient,_=Patient.objects.get_or_create(patient_id=pid,defaults={'full_name':f'{first} {last}','gender':['F','M','O'][i%3],'email':f'patient{i+1}@example.test','phone':f'+91-91111-{i:05}','date_of_birth':date(1980+i,1+(i%12),1)})
            patients.append(patient)
        now=timezone.now()
        Appointment.objects.filter(patient__patient_id__startswith='DEMO-').delete()
        for i,p in enumerate(patients[:8]):
            start=timezone.make_aware(datetime.combine(timezone.localdate()+timedelta(days=i+1),time(9+(i%6),0)),timezone.get_current_timezone())
            Appointment.objects.get_or_create(patient=p,doctor=people[i%len(people)],starts_at=start,defaults={'department':people[i%len(people)].department,'reason':'Fictional demo appointment','status':'CONFIRMED'})
            record,_=MedicalRecord.objects.get_or_create(patient=p,author=people[i%len(people)].user,category='CONSULTATION',title='Fictional demo visit',defaults={'content':'Sample record for demonstrating the HEALTHCONNECT workflow. This is fictional and not for clinical use.'})
        for n in ['Complete Blood Count','Lipid Profile','Thyroid Function Test','Basic Metabolic Panel']:
            labtest,_=LabTest.objects.get_or_create(name=n,defaults={'price':Decimal('450.00')})
            if n=='Complete Blood Count':
                for i,p in enumerate(patients[:8]): LabOrder.objects.get_or_create(patient=p,test=labtest,requested_by=people[i%len(people)].user,defaults={'status':'REQUESTED'})
        for i,n in enumerate(['Paracetamol','Cetirizine','Amoxicillin','Omeprazole','Metformin']):
            med,_=Medicine.objects.get_or_create(name=n,strength='500 mg',defaults={'category':'General','reorder_level':10})
            MedicineBatch.objects.get_or_create(medicine=med,batch_number=f'DEMO-B{i+1:03}',defaults={'expires_on':date.today()+timedelta(days=300+i),'quantity':100,'unit_price':Decimal('12.50')})
        for i,p in enumerate(patients[:8]):
            Invoice.objects.get_or_create(invoice_id=f'DEMO-INV-{i+1:04}',defaults={'patient':p,'description':'Consultation fee','amount':Decimal('750.00'),'status':'PENDING'})
            rx,_=Prescription.objects.get_or_create(prescription_id=f'DEMO-RX-{i+1:04}',defaults={'patient':p,'doctor':people[i%len(people)],'diagnosis':'Fictional demonstration record','instructions':'Demo data only — not for clinical use.','finalized_at':now})
            PrescriptionItem.objects.get_or_create(prescription=rx,medicine_name='Demo medicine',strength='Sample strength',defaults={'dosage':'Sample dosage','frequency':'Example frequency','duration':'Example duration','route':'Example route','instructions':'Not for clinical use.'})
        self.stdout.write(self.style.SUCCESS(f'Demo seed complete: {len(DEPARTMENTS)} departments, 140 employees (20 per category), {len(patients)} patients, appointments, clinical notes, prescriptions, lab orders/tests, medicines, batches and invoices. Demo employee logins are inactive with unusable passwords.'))
