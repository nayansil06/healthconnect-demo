from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import MedicalRecord,Prescription,PrescriptionItem
admin.site.register([MedicalRecord,Prescription,PrescriptionItem])
