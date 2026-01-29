from django.db import models
from django.core.validators import EmailValidator, MinValueValidator, MaxValueValidator
from django.utils import timezone


class User(models.Model):
    """
    User entity - Represents clinic staff/doctors (not patients)
    Patients don't need accounts to book appointments
    """
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('doctor', 'Doctor'),
        ('staff', 'Staff'),
        ('nurse', 'Nurse'),
    ]
    
    user_id = models.AutoField(primary_key=True)
    email = models.EmailField(unique=True, validators=[EmailValidator()])
    
    # Name fields
    first_name = models.CharField(max_length=100, blank=True, null=True)
    middle_name = models.CharField(max_length=100, blank=True, null=True)
    last_name = models.CharField(max_length=100, blank=True, null=True)
    
    password = models.CharField(max_length=255)  # Will be hashed in practice
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    age = models.IntegerField(
        validators=[MinValueValidator(18), MaxValueValidator(100)],
        null=True,
        blank=True
    )
    specialization = models.CharField(max_length=100, null=True, blank=True)
    phone_number = models.CharField(max_length=20)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    is_admin = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'User'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['last_name', 'first_name']
    
    def __str__(self):
        # Use full name if available, otherwise fall back to email
        if self.first_name and self.last_name:
            full_name = f"{self.first_name}"
            if self.middle_name:
                full_name += f" {self.middle_name}"
            full_name += f" {self.last_name}"
            return f"{full_name} ({self.role})"
        return f"{self.email} ({self.role})"
    
    def get_full_name(self):
        """Return the full name of the user"""
        name_parts = []
        if self.first_name:
            name_parts.append(self.first_name)
        if self.middle_name:
            name_parts.append(self.middle_name)
        if self.last_name:
            name_parts.append(self.last_name)
        
        if name_parts:
            return " ".join(name_parts)
        return self.email  # Fall back to email if no name is available


class Service(models.Model):
    """
    Service entity - Represents medical services offered by the clinic
    """
    service_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'Service'
        verbose_name = 'Service'
        verbose_name_plural = 'Services'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} - ₱{self.price}"


class Appointment(models.Model):
    """
    Appointment entity - Represents patient appointments
    user_id is nullable (patients don't need accounts)
    service_id is nullable (appointments can be general)
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('no_show', 'No Show'),
    ]
        
    appointment_id = models.AutoField(primary_key=True)
    
    # Patient information (no account required)
    patient_name = models.CharField(max_length=100)
    patient_email = models.EmailField(validators=[EmailValidator()])
    patient_phone = models.CharField(max_length=20)
    
    # Appointment details
    date = models.DateField()
    time = models.TimeField()
    purpose_of_visit = models.TextField()
    
    # Foreign Keys (both nullable per ERD)
    user_id = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointments',
        db_column='user_id'
    )
    service_id = models.ForeignKey(
        Service,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointments',
        db_column='service_id'
    )
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'appointment'
        verbose_name = 'Appointment'
        verbose_name_plural = 'Appointments'
        ordering = ['date', 'time']
        # Prevent double-booking for same user_id, date, and time
        constraints = [
            models.UniqueConstraint(
                fields=['user_id', 'date', 'time'],
                condition=models.Q(status__in=['pending', 'confirmed']),
                name='unique_active_appointment'
            )
        ]
    
    def __str__(self):
        doctor_name = self.user_id.email if self.user_id else "Unassigned"
        return f"{self.patient_name} - {doctor_name} - {self.date} {self.time}"
    
    def is_past(self):
        """Check if appointment is in the past"""
        return timezone.now().date() > self.date or (
            timezone.now().date() == self.date and 
            timezone.now().time() > self.time
        )


class Notification(models.Model):
    """
    Notification entity - Represents notifications for users and/or appointments
    Both user_id and appointment_id are nullable per ERD
    """
    notification_ID = models.AutoField(primary_key=True, db_column='notification_ID')
    
    # Foreign Keys (both nullable per ERD)
    user_id = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications',
        db_column='user_id'
    )
    appointment_id = models.ForeignKey(
        Appointment,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications',
        db_column='appointment_id'
    )
    
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'Notification'
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering = ['-created_at']
    
    def __str__(self):
        recipient = self.user_id.email if self.user_id else "General"
        return f"Notification for {recipient} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    def mark_as_read(self):
        """Mark notification as read"""
        self.is_read = True
        self.save()
