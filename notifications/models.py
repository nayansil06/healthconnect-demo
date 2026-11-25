from django.conf import settings
from django.db import models
from core.models import TimeStamped
class Notification(TimeStamped):
    class Category(models.TextChoices): APPOINTMENT='APPOINTMENT','Appointment'; PRESCRIPTION='PRESCRIPTION','Prescription'; LAB='LAB','Laboratory'; BILLING='BILLING','Billing'; SYSTEM='SYSTEM','System'
    recipient=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='notifications'); category=models.CharField(max_length=16,choices=Category.choices); title=models.CharField(max_length=160); message=models.CharField(max_length=300); link=models.CharField(max_length=240,blank=True); read_at=models.DateTimeField(null=True,blank=True)
    class Meta: ordering=['-created_at']; indexes=[models.Index(fields=['recipient','read_at','created_at'])]
