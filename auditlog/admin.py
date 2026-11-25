from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import AuditEvent
@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display=('created_at','actor','action','object_type','object_id')
    list_filter=('action','created_at')
    readonly_fields=('actor','action','object_type','object_id','metadata','created_at')
    def has_view_permission(self,request,obj=None): return request.user.is_superuser or request.user.has_perm('auditlog.view_auditevent')
    def has_add_permission(self,request): return False
    def has_change_permission(self,request,obj=None): return False
    def has_delete_permission(self,request,obj=None): return False
