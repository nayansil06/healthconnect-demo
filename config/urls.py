from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from core import views

urlpatterns = [
    path('admin/', admin.site.urls), path('', views.home, name='home'), path('health/', views.health, name='health'),
    path('accounts/login/', auth_views.LoginView.as_view(template_name='core/form.html', extra_context={'title':'Sign in'}), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'), path('accounts/register/', views.register, name='register'),
    path('accounts/password-reset/', auth_views.PasswordResetView.as_view(template_name='core/form.html', email_template_name='core/password_reset_email.html', success_url='/accounts/password-reset/sent/', extra_context={'title':'Reset your password'}), name='password_reset'),
    path('accounts/password-reset/sent/', auth_views.PasswordResetDoneView.as_view(template_name='core/password_reset_done.html'), name='password_reset_done'),
    path('accounts/password-reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='core/form.html', success_url='/accounts/password-reset/complete/'), name='password_reset_confirm'),
    path('accounts/password-reset/complete/', auth_views.PasswordResetCompleteView.as_view(template_name='core/password_reset_complete.html'), name='password_reset_complete'),
    path('accounts/password-change/', auth_views.PasswordChangeView.as_view(template_name='core/form.html', success_url='/dashboard/'), name='password_change'),
    path('dashboard/', views.dashboard, name='dashboard'), path('patients/', views.patient_list, name='patients'),
    path('patients/new/', views.patient_create, name='patient_create'), path('patients/contact/edit/', views.patient_contact_edit, name='patient_contact_edit'), path('patients/<int:pk>/', views.patient_detail, name='patient_detail'),
    path('employees/', views.employee_list, name='employees'), path('departments/', views.department_list, name='departments'),
    path('appointments/', views.appointment_list, name='appointments'), path('appointments/new/', views.appointment_create, name='appointment_create'),
    path('appointments/<int:pk>/status/<str:status>/', views.appointment_status, name='appointment_status'),
    path('clinical/notes/new/', views.record_create, name='record_create'), path('prescriptions/new/', views.prescription_create, name='prescription_create'),
    path('prescriptions/<int:pk>/', views.prescription_detail, name='prescription_detail'), path('prescriptions/<int:pk>/finalize/', views.prescription_finalize, name='prescription_finalize'), path('prescriptions/<int:pk>/pdf/', views.prescription_pdf, name='prescription_pdf'),
    path('laboratory/orders/', views.lab_order_list, name='lab_orders'), path('laboratory/orders/new/', views.lab_order_create, name='lab_order_create'),
    path('laboratory/orders/<int:pk>/result/', views.lab_result, name='lab_result'), path('pharmacy/dispense/', views.dispense_create, name='dispense_create'),
    path('billing/invoices/', views.invoice_list, name='invoice_list'), path('billing/invoices/new/', views.invoice_create, name='invoice_create'),
    path('billing/invoices/<int:pk>/payment/', views.payment_create, name='payment_create'), path('billing/invoices/<int:pk>/pdf/', views.invoice_pdf, name='invoice_pdf'),
    path('notifications/', views.notification_list, name='notifications'), path('notifications/read-all/', views.notifications_read_all, name='notifications_read_all'),
    path('notifications/<int:pk>/read/', views.notification_read, name='notification_read'), path('audit/', views.audit_list, name='audit'),
]
