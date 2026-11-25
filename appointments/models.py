from django.conf import settings
from django.db import models
from core.models import TimeStamped, Employee, Department
from patients.models import Patient

class Appointment(TimeStamped):
    class Status(models.TextChoices): PENDING='PENDING','Pending'; CONFIRMED='CONFIRMED','Confirmed'; CHECKED_IN='CHECKED_IN','Checked in'; IN_PROGRESS='IN_PROGRESS','In progress'; COMPLETED='COMPLETED','Completed'; CANCELLED='CANCELLED','Cancelled'; NO_SHOW='NO_SHOW','No show'
    patient=models.ForeignKey(Patient,on_delete=models.PROTECT,related_name='appointments'); doctor=models.ForeignKey(Employee,on_delete=models.PROTECT,related_name='appointments',limit_choices_to={'category':'DOCTOR'}); department=models.ForeignKey(Department,on_delete=models.PROTECT,related_name='appointments'); starts_at=models.DateTimeField(); reason=models.CharField(max_length=300,blank=True); status=models.CharField(max_length=15,choices=Status.choices,default=Status.PENDING); created_by=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.SET_NULL)
    class Meta:
        ordering=['starts_at']; indexes=[models.Index(fields=['starts_at','status']),models.Index(fields=['doctor','starts_at'])]
        constraints=[models.UniqueConstraint(fields=['doctor','starts_at'],condition=~models.Q(status='CANCELLED'),name='unique_active_doctor_slot')]
