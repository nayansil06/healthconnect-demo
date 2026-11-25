from django import forms
from patients.models import Patient
from appointments.models import Appointment
from core.models import Employee, Department
from clinical.models import MedicalRecord, Prescription, PrescriptionItem
from laboratory.models import LabOrder
from pharmacy.models import Dispense, MedicineBatch
from billing.models import Invoice, Payment
from django.forms import inlineformset_factory
from django.utils import timezone
from django.contrib.auth.forms import UserCreationForm
from accounts.models import User

class PatientRegistrationForm(UserCreationForm):
    first_name=forms.CharField(max_length=150)
    last_name=forms.CharField(max_length=150)
    email=forms.EmailField()
    class Meta(UserCreationForm.Meta): model=User; fields=('username','first_name','last_name','email')

class PatientForm(forms.ModelForm):
    class Meta:
        model=Patient; fields=['full_name','date_of_birth','gender','email','phone','address','emergency_contact','blood_group']; widgets={'date_of_birth':forms.DateInput(attrs={'type':'date'})}
class PatientContactForm(forms.ModelForm):
    class Meta: model=Patient; fields=['email','phone','address','emergency_contact']
class AppointmentForm(forms.ModelForm):
    class Meta:
        model=Appointment; fields=['patient','department','doctor','starts_at','reason']; widgets={'starts_at':forms.DateTimeInput(attrs={'type':'datetime-local'})}
    def __init__(self,*args,**kwargs):
        user=kwargs.pop('user',None); super().__init__(*args,**kwargs)
        self.fields['doctor'].queryset=Employee.objects.filter(category='DOCTOR',active=True)
        self.fields['department'].queryset=Department.objects.filter(active=True)
        if user and user.role=='PATIENT': self.fields['patient'].queryset=Patient.objects.filter(user=user)

class MedicalRecordForm(forms.ModelForm):
    class Meta: model=MedicalRecord; fields=['patient','category','title','content']
class PrescriptionForm(forms.ModelForm):
    class Meta: model=Prescription; fields=['patient','diagnosis','instructions']
PrescriptionItemFormSet=inlineformset_factory(Prescription,PrescriptionItem,fields=['medicine_name','strength','dosage','frequency','duration','route','instructions'],extra=1,can_delete=True)
class LabOrderForm(forms.ModelForm):
    class Meta: model=LabOrder; fields=['patient','test']
class LabResultForm(forms.ModelForm):
    class Meta: model=LabOrder; fields=['result']
    def clean_result(self):
        value=self.cleaned_data.get('result','').strip()
        if not value: raise forms.ValidationError('Enter the result before marking this test complete.')
        return value
class DispenseForm(forms.ModelForm):
    class Meta: model=Dispense; fields=['patient','prescription','medicine','batch','quantity']
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs); self.fields['batch'].queryset=MedicineBatch.objects.filter(quantity__gt=0,expires_on__gt=timezone.localdate())
class InvoiceForm(forms.ModelForm):
    class Meta: model=Invoice; fields=['patient','description','amount','due_date']; widgets={'due_date':forms.DateInput(attrs={'type':'date'})}
class PaymentForm(forms.ModelForm):
    class Meta: model=Payment; fields=['amount','reference']
