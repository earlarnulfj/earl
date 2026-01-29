from django.contrib import admin
from .models import User, Service, Appointment, Notification


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Admin interface for User model"""
    list_display = ['user_id', 'get_full_name', 'email', 'role', 'specialization', 'phone_number', 'is_active', 'is_admin', 'created_at']
    list_filter = ['role', 'is_active', 'is_admin', 'created_at']
    search_fields = ['first_name', 'middle_name', 'last_name', 'email', 'specialization', 'phone_number']
    readonly_fields = ['user_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('User Information', {
            'fields': ('user_id', 'email', 'password', 'phone_number')
        }),
        ('Name', {
            'fields': ('first_name', 'middle_name', 'last_name')
        }),
        ('Role & Details', {
            'fields': ('role', 'age', 'specialization')
        }),
        ('Status', {
            'fields': ('is_active', 'is_admin')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_full_name(self, obj):
        """Display full name in admin list"""
        return obj.get_full_name()
    get_full_name.short_description = 'Full Name'


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    """Admin interface for Service model"""
    list_display = ['service_id', 'name', 'price', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['service_id', 'created_at']
    
    fieldsets = (
        ('Service Information', {
            'fields': ('service_id', 'name', 'price', 'description')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    """Admin interface for Appointment model"""
    list_display = ['appointment_id', 'patient_name', 'patient_email', 'user_id', 'service_id', 
                    'date', 'time', 'status', 'created_at']
    list_filter = ['status', 'date', 'user_id', 'service_id', 'created_at']
    search_fields = ['patient_name', 'patient_email', 'patient_phone', 'purpose_of_visit']
    readonly_fields = ['appointment_id', 'created_at', 'updated_at']
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Appointment ID', {
            'fields': ('appointment_id',)
        }),
        ('Patient Information', {
            'fields': ('patient_name', 'patient_email', 'patient_phone', 'purpose_of_visit')
        }),
        ('Appointment Details', {
            'fields': ('user_id', 'service_id', 'date', 'time', 'status')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Admin interface for Notification model"""
    list_display = ['notification_ID', 'user_id', 'appointment_id', 'message_preview', 
                    'is_read', 'created_at']
    list_filter = ['is_read', 'created_at', 'user_id']
    search_fields = ['message', 'user_id__email']
    readonly_fields = ['notification_ID', 'created_at']
    
    fieldsets = (
        ('Notification ID', {
            'fields': ('notification_ID',)
        }),
        ('Recipients', {
            'fields': ('user_id', 'appointment_id')
        }),
        ('Message', {
            'fields': ('message',)
        }),
        ('Status', {
            'fields': ('is_read',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def message_preview(self, obj):
        """Show first 50 characters of message"""
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message
    message_preview.short_description = 'Message Preview'
