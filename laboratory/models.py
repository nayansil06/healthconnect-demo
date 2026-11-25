from django.conf import settings
from django.db import models
from core.models import TimeStamped
from patients.models import Patient
from clinical.models import MedicalRecord
class LabTest(TimeStamped):
    name=models.CharField(max_length=150,unique=True); description=models.TextField(blank=True); price=models.DecimalField(max_digits=9,decimal_places=2,default=0); active=models.BooleanField(default=True)
class LabOrder(TimeStamped):
    class Status(models.TextChoices): REQUESTED='REQUESTED','Requested'; COLLECTED='COLLECTED','Sample collected'; PROCESSING='PROCESSING','Processing'; COMPLETED='COMPLETED','Completed'; CANCELLED='CANCELLED','Cancelled'
    patient=models.ForeignKey(Patient,on_delete=models.PROTECT,related_name='lab_orders'); test=models.ForeignKey(LabTest,on_delete=models.PROTECT); requested_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT); status=models.CharField(max_length=12,choices=Status.choices,default=Status.REQUESTED); result=models.TextField(blank=True); approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.PROTECT,related_name='approved_lab_orders'); approved_at=models.DateTimeField(null=True,blank=True)
