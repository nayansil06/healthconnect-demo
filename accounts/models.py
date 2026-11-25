from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        SUPER_ADMIN='SUPER_ADMIN','Super admin'; HOSPITAL_ADMIN='HOSPITAL_ADMIN','Hospital admin'; DOCTOR='DOCTOR','Doctor'; NURSE='NURSE','Nurse'; RECEPTIONIST='RECEPTIONIST','Receptionist'; PHARMACIST='PHARMACIST','Pharmacist'; LAB_TECH='LAB_TECH','Laboratory technician'; ACCOUNTANT='ACCOUNTANT','Accountant'; PATIENT='PATIENT','Patient'
    role=models.CharField(max_length=20,choices=Role.choices,default=Role.PATIENT,db_index=True)
    def save(self,*args,**kwargs):
        if self.role=='SUPER_ADMIN': self.is_superuser=True
        self.is_staff=self.is_superuser or self.role in {'SUPER_ADMIN','HOSPITAL_ADMIN'}
        super().save(*args,**kwargs)
    @property
    def is_hospital_admin(self): return self.is_superuser or self.role in {self.Role.SUPER_ADMIN,self.Role.HOSPITAL_ADMIN}
