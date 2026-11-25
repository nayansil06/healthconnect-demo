from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from core.models import TimeStamped
from patients.models import Patient
from django.conf import settings
class Invoice(TimeStamped):
    class Status(models.TextChoices): PENDING='PENDING','Pending'; PARTIAL='PARTIAL','Partially paid'; PAID='PAID','Paid'; REFUNDED='REFUNDED','Refunded'
    invoice_id=models.CharField(max_length=24,unique=True); patient=models.ForeignKey(Patient,on_delete=models.PROTECT,related_name='invoices'); description=models.CharField(max_length=240); amount=models.DecimalField(max_digits=11,decimal_places=2,validators=[MinValueValidator(Decimal('0.01'))]); status=models.CharField(max_length=10,choices=Status.choices,default=Status.PENDING); due_date=models.DateField(null=True,blank=True)
    @property
    def paid_total(self): return self.payments.aggregate(total=models.Sum('amount'))['total'] or Decimal('0.00')
    @property
    def balance(self): return self.amount-self.paid_total
class Payment(TimeStamped):
    invoice=models.ForeignKey(Invoice,on_delete=models.PROTECT,related_name='payments'); amount=models.DecimalField(max_digits=11,decimal_places=2,validators=[MinValueValidator(Decimal('0.01'))]); recorded_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT); reference=models.CharField(max_length=100,blank=True)
