from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from .models import AuditEvent

@receiver(user_logged_in)
def log_login(sender,request,user,**kwargs):
    AuditEvent.objects.create(actor=user,action='auth.login',object_type='User',object_id=str(user.pk))

@receiver(user_logged_out)
def log_logout(sender,request,user,**kwargs):
    if user: AuditEvent.objects.create(actor=user,action='auth.logout',object_type='User',object_id=str(user.pk))
