from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver
from .models import User

@receiver(post_save,sender=User)
def assign_role_group(sender,instance,**kwargs):
    group,_=Group.objects.get_or_create(name=f'HEALTHCONNECT:{instance.role}')
    instance.groups.add(group)
    old_groups=list(instance.groups.filter(name__startswith='HEALTHCONNECT:').exclude(pk=group.pk))
    if old_groups: instance.groups.remove(*old_groups)

ROLE_PERMISSIONS={
    'SUPER_ADMIN':None,
    'HOSPITAL_ADMIN':['accounts.view_user','accounts.add_user','accounts.change_user','core','patients','appointments','clinical','laboratory','pharmacy','billing','auditlog'],
    'DOCTOR':['core.view_employee','core.view_department','core.view_patientcareassignment','patients.view_patient','appointments.view_appointment','appointments.change_appointment','clinical.add_medicalrecord','clinical.view_medicalrecord','clinical.add_prescription','clinical.view_prescription','clinical.add_prescriptionitem','clinical.view_prescriptionitem','laboratory.add_laborder','laboratory.view_laborder','laboratory.view_labtest'],
    'NURSE':['core.view_employee','core.view_patientcareassignment','patients.view_patient','clinical.add_medicalrecord','clinical.view_medicalrecord'],
    'RECEPTIONIST':['core.view_employee','core.view_department','patients.add_patient','patients.change_patient','patients.view_patient','appointments.add_appointment','appointments.change_appointment','appointments.view_appointment'],
    'PHARMACIST':['pharmacy'],
    'LAB_TECH':['laboratory'],
    'ACCOUNTANT':['billing'],
    'PATIENT':[],
}

@receiver(post_migrate)
def create_role_groups(sender,**kwargs):
    if sender.name!='notifications': return
    for role,grants in ROLE_PERMISSIONS.items():
        group,_=Group.objects.get_or_create(name=f'HEALTHCONNECT:{role}')
        if grants is None: permissions=Permission.objects.all()
        else:
            permissions=Permission.objects.none()
            for grant in grants:
                if '.' in grant:
                    app,codename=grant.split('.',1); permissions=permissions|Permission.objects.filter(content_type__app_label=app,codename=codename)
                else: permissions=permissions|Permission.objects.filter(content_type__app_label=grant)
        group.permissions.set(permissions.distinct())
