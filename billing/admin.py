from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Invoice,Payment
admin.site.register([Invoice,Payment])
