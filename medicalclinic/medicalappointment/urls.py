from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing_page, name='landing_page'),
    path('book/', views.book_appointment, name='book_appointment'),
    path('book/confirmation/<int:appointment_id>/', views.booking_confirmation, name='booking_confirmation'),
    path('about/', views.about, name='about'),
    path('services/', views.services, name='services'),
    path('doctors/', views.doctors, name='doctors'),
    path('contact/', views.contact, name='contact'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    
    # Admin Dashboard URLs (placeholder)
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    
    # Doctor Dashboard URLs
    path('dashboard/', views.doctor_dashboard, name='doctor_dashboard'),
    path('dashboard/calendar/', views.doctor_calendar, name='doctor_calendar'),
    path('dashboard/reports/', views.doctor_reports, name='doctor_reports'),
    path('dashboard/patients/', views.patient_history, name='patient_history'),
    path('dashboard/patients/detail/', views.patient_detail, name='patient_detail'),
    path('dashboard/appointments/<int:appointment_id>/update/', views.update_appointment_status, name='update_appointment_status'),
    path('dashboard/notifications/<int:notification_id>/read/', views.mark_notification_as_read, name='mark_notification_as_read'),
    path('dashboard/notifications/mark-all-read/', views.mark_all_notifications_as_read, name='mark_all_notifications_as_read'),
    path('dashboard/add-service/', views.add_service, name='add_service'),
    path('dashboard/add-doctor/', views.add_doctor, name='add_doctor'),
    path('dashboard/add-user/', views.add_user, name='add_user'),
]