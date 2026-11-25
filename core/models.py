from django.conf import settings
from django.db import models

class TimeStamped(models.Model):
    created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True)
    class Meta: abstract=True

class Department(TimeStamped):
    name=models.CharField(max_length=100,unique=True); description=models.TextField(blank=True); consultation_fee=models.DecimalField(max_digits=9,decimal_places=2,default=0); active=models.BooleanField(default=True); head=models.ForeignKey('Employee',null=True,blank=True,on_delete=models.SET_NULL,related_name='headed_departments')
    def __str__(self): return self.name

class Employee(TimeStamped):
    class Category(models.TextChoices):
        DOCTOR='DOCTOR','Doctor'; NURSE='NURSE','Nurse'; RECEPTIONIST='RECEPTIONIST','Receptionist'; PHARMACIST='PHARMACIST','Pharmacist'; LAB_TECH='LAB_TECH','Laboratory technician'; ACCOUNTANT='ACCOUNTANT','Accountant'; ADMIN='ADMIN','Administrator'
    class Gender(models.TextChoices): FEMALE='F','Female'; MALE='M','Male'; OTHER='O','Other'
    user=models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='employee'); employee_id=models.CharField(max_length=20,unique=True); category=models.CharField(max_length=20,choices=Category.choices); department=models.ForeignKey(Department,null=True,blank=True,on_delete=models.SET_NULL,related_name='employees'); designation=models.CharField(max_length=100); gender=models.CharField(max_length=1,choices=Gender.choices,default=Gender.OTHER); date_of_birth=models.DateField(null=True,blank=True); phone=models.CharField(max_length=30,blank=True); address=models.TextField(blank=True); qualification=models.CharField(max_length=200,blank=True); experience_years=models.PositiveSmallIntegerField(default=0); biography=models.CharField(max_length=500,blank=True); shift=models.CharField(max_length=30,default='Day'); joining_date=models.DateField(null=True,blank=True); active=models.BooleanField(default=True)
    def __str__(self): return f'{self.employee_id} — {self.user.get_full_name() or self.user.username}'

class PatientCareAssignment(TimeStamped):
    patient=models.ForeignKey('patients.Patient',on_delete=models.CASCADE,related_name='care_assignments'); employee=models.ForeignKey(Employee,on_delete=models.CASCADE,related_name='care_assignments')
    class Meta: constraints=[models.UniqueConstraint(fields=['patient','employee'],name='unique_patient_care_assignment')]
