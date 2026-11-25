from django.conf import settings
from django.db import models
from core.models import TimeStamped

class Patient(TimeStamped):
    class Gender(models.TextChoices): FEMALE='F','Female'; MALE='M','Male'; OTHER='O','Other'; UNSPECIFIED='U','Prefer not to say'
    user=models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='patient_profile',null=True,blank=True); patient_id=models.CharField(max_length=20,unique=True); full_name=models.CharField(max_length=160); date_of_birth=models.DateField(null=True,blank=True); gender=models.CharField(max_length=1,choices=Gender.choices,default=Gender.UNSPECIFIED); email=models.EmailField(blank=True); phone=models.CharField(max_length=30,blank=True); address=models.TextField(blank=True); emergency_contact=models.CharField(max_length=120,blank=True); blood_group=models.CharField(max_length=3,blank=True); active=models.BooleanField(default=True)
    def __str__(self): return f'{self.patient_id} — {self.full_name}'
