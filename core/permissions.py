from functools import wraps
from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import login_required

def roles_allowed(*roles):
    def decorate(view):
        @login_required
        @wraps(view)
        def wrapped(request,*args,**kwargs):
            user=request.user
            if not user.is_superuser and user.role not in roles: raise PermissionDenied
            return view(request,*args,**kwargs)
        return wrapped
    return decorate

def is_patient_owner(user, patient):
    return patient.user_id == user.id if patient.user_id else False
