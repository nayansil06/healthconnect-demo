from django.conf import settings
from django.db import models
from core.models import TimeStamped, Employee
from patients.models import Patient

class MedicalRecord(TimeStamped):
    patient=models.ForeignKey(Patient,on_delete=models.PROTECT,related_name='medical_records'); author=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT); category=models.CharField(max_length=40,choices=[('CONSULTATION','Consultation'),('DIAGNOSIS','Diagnosis'),('ALLERGY','Allergy'),('VITALS','Vitals'),('TREATMENT','Treatment')]); title=models.CharField(max_length=180); content=models.TextField();
    class Meta: ordering=['-created_at']
class Prescription(TimeStamped):
    prescription_id=models.CharField(max_length=24,unique=True); patient=models.ForeignKey(Patient,on_delete=models.PROTECT,related_name='prescriptions'); doctor=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name='prescriptions'); diagnosis=models.TextField(blank=True); instructions=models.TextField(blank=True); finalized_at=models.DateTimeField(null=True,blank=True)
class PrescriptionItem(models.Model):
    prescription=models.ForeignKey(Prescription,on_delete=models.CASCADE,related_name='items'); medicine_name=models.CharField(max_length=160); strength=models.CharField(max_length=80,blank=True); dosage=models.CharField(max_length=100); frequency=models.CharField(max_length=100); duration=models.CharField(max_length=100); route=models.CharField(max_length=60,blank=True); instructions=models.CharField(max_length=240,blank=True)
