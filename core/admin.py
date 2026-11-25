from django.contrib import admin
from .models import Department,Employee,PatientCareAssignment
admin.site.register([Department,Employee,PatientCareAssignment])
