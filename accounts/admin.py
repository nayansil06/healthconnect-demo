from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm
from .models import User

class AdminUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model=User
        fields=('username','first_name','last_name','email','role')

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_form=AdminUserCreationForm
    add_fieldsets=((None,{'classes':('wide',),'fields':('username','first_name','last_name','email','role','password1','password2')}),)
    fieldsets=UserAdmin.fieldsets+(('HEALTHCONNECT access',{'fields':('role',)}),)
    list_display=UserAdmin.list_display+('role',)
    def get_fieldsets(self,request,obj=None):
        sets=super().get_fieldsets(request,obj)
        if request.user.is_superuser: return sets
        return [(name,{**options,'fields':tuple(f for f in options['fields'] if f not in ('is_superuser','user_permissions','groups'))}) for name,options in sets]
    def save_model(self,request,obj,form,change):
        if not request.user.is_superuser and obj.role=='SUPER_ADMIN':
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        super().save_model(request,obj,form,change)
