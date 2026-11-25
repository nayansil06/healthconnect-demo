from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.db.models import F
from core.models import TimeStamped
from patients.models import Patient
from clinical.models import Prescription
from django.conf import settings
class Medicine(TimeStamped):
    name=models.CharField(max_length=160); strength=models.CharField(max_length=80,blank=True); category=models.CharField(max_length=100,blank=True); reorder_level=models.PositiveIntegerField(default=10); active=models.BooleanField(default=True)
    def __str__(self): return f'{self.name} {self.strength}'.strip()
class MedicineBatch(TimeStamped):
    medicine=models.ForeignKey(Medicine,on_delete=models.PROTECT,related_name='batches'); batch_number=models.CharField(max_length=80); expires_on=models.DateField(); quantity=models.PositiveIntegerField(); unit_price=models.DecimalField(max_digits=9,decimal_places=2)
    class Meta: constraints=[models.UniqueConstraint(fields=['medicine','batch_number'],name='unique_medicine_batch')]
class StockTransaction(TimeStamped):
    medicine=models.ForeignKey(Medicine,on_delete=models.PROTECT); batch=models.ForeignKey(MedicineBatch,null=True,on_delete=models.PROTECT); quantity_delta=models.IntegerField(); reason=models.CharField(max_length=180); actor=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
class Dispense(TimeStamped):
    patient=models.ForeignKey(Patient,on_delete=models.PROTECT); prescription=models.ForeignKey(Prescription,null=True,blank=True,on_delete=models.PROTECT); medicine=models.ForeignKey(Medicine,on_delete=models.PROTECT); batch=models.ForeignKey(MedicineBatch,on_delete=models.PROTECT); quantity=models.PositiveIntegerField(); dispensed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    @classmethod
    def create(cls, **kwargs):
        with transaction.atomic():
            batch=MedicineBatch.objects.select_for_update().get(pk=kwargs['batch'].pk)
            if kwargs['quantity']<1 or batch.quantity<kwargs['quantity']: raise ValidationError('Insufficient stock for this dispense.')
            batch.quantity=F('quantity')-kwargs['quantity']; batch.save(update_fields=['quantity','updated_at'])
            cls.objects.create(**kwargs); StockTransaction.objects.create(medicine=batch.medicine,batch=batch,quantity_delta=-kwargs['quantity'],reason='Dispensing',actor=kwargs['dispensed_by'])
