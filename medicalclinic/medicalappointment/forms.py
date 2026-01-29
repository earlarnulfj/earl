from django import forms
from django.utils import timezone
from django.core.exceptions import ValidationError
from datetime import time as dt_time
from .models import User, Service, Appointment


def get_time_slots():
    """Generate time slots from 9:00 AM to 5:00 PM in 30-minute intervals"""
    slots = []
    start_hour = 9
    end_hour = 17
    
    for hour in range(start_hour, end_hour + 1):
        for minute in [0, 30]:
            if hour == end_hour and minute > 0:
                break  # Don't go past 5:00 PM
            time_obj = dt_time(hour, minute)
            # Format as "9:00 AM", "9:30 AM", etc.
            # Use %I for 12-hour format, %p for AM/PM
            time_str = time_obj.strftime('%I:%M %p')
            # Remove leading zero from hour (e.g., "09:00 AM" -> "9:00 AM")
            if time_str.startswith('0'):
                time_str = time_str[1:]
            # Value format: HH:MM:SS for database
            value_str = time_obj.strftime('%H:%M:%S')
            slots.append((value_str, time_str))
    
    return slots


class LoginForm(forms.Form):
    """Login form for doctors and admins"""
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email',
            'autocomplete': 'email'
        }),
        label='Email Address'
    )
    
    password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your password',
            'autocomplete': 'current-password'
        }),
        label='Password'
    )
    
    remember_me = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'checkbox-input'
        }),
        label='Remember me'
    )
    
    def clean_email(self):
        """Validate email and check if user exists"""
        email = self.cleaned_data.get('email')
        if email:
            try:
                user = User.objects.get(email=email)
                # Store user in form for use in clean method
                self.user = user
            except User.DoesNotExist:
                raise forms.ValidationError("Invalid email or password.")
        return email
    
    def clean(self):
        """Validate password and user status"""
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        password = cleaned_data.get('password')
        
        if email and password:
            # Check if user was found in clean_email
            if hasattr(self, 'user'):
                user = self.user
                
                # Check password (plain text comparison for now)
                if user.password != password:
                    raise forms.ValidationError("Invalid email or password.")
                
                # Check if user is active
                if not user.is_active:
                    raise forms.ValidationError("Your account is inactive. Please contact administrator.")
            else:
                # User doesn't exist (error already raised in clean_email)
                raise forms.ValidationError("Invalid email or password.")
        
        return cleaned_data


class BookingForm(forms.ModelForm):
    """Booking form for patient appointments"""
    
    # Override time field to use CharField with choices
    time = forms.ChoiceField(
        choices=[],
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Appointment Time'
    )
    
    class Meta:
        model = Appointment
        fields = ['patient_name', 'patient_email', 'patient_phone', 'user_id', 'service_id', 'date', 'time', 'purpose_of_visit']
        widgets = {
            'patient_name': forms.TextInput(attrs={
                'placeholder': 'Enter your full name',
                'class': 'form-input'
            }),
            'patient_email': forms.EmailInput(attrs={
                'placeholder': 'your.email@example.com',
                'class': 'form-input'
            }),
            'patient_phone': forms.TextInput(attrs={
                'placeholder': '+1 (234) 567-8900',
                'type': 'tel',
                'class': 'form-input'
            }),
            'user_id': forms.Select(attrs={
                'class': 'form-select'
            }),
            'service_id': forms.Select(attrs={
                'class': 'form-select'
            }),
            'date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-input',
                'min': timezone.now().date().isoformat()
            }),
            'purpose_of_visit': forms.Textarea(attrs={
                'placeholder': 'Please describe the reason for your visit...',
                'rows': 4,
                'class': 'form-textarea'
            })
        }
        labels = {
            'patient_name': 'Full Name',
            'patient_email': 'Email Address',
            'patient_phone': 'Phone Number',
            'user_id': 'Select Doctor',
            'service_id': 'Service (Optional)',
            'date': 'Appointment Date',
            'time': 'Appointment Time',
            'purpose_of_visit': 'Purpose of Visit'
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Populate doctors dropdown (only active doctors)
        self.fields['user_id'].queryset = User.objects.filter(role='doctor', is_active=True).order_by('email')
        self.fields['user_id'].required = True
        self.fields['user_id'].empty_label = '-- Choose a doctor --'
        
        # Populate services dropdown (only active services)
        self.fields['service_id'].queryset = Service.objects.filter(is_active=True).order_by('name')
        self.fields['service_id'].required = False
        self.fields['service_id'].empty_label = '-- Select a service (optional) --'
        
        # Populate time slots dropdown
        self.fields['time'].choices = [('', '-- Select a time --')] + get_time_slots()
    
    def clean_date(self):
        """Validate that date is not in the past"""
        date = self.cleaned_data.get('date')
        if date:
            today = timezone.now().date()
            if date < today:
                raise ValidationError("Appointment date cannot be in the past.")
        return date
    
    def clean_time(self):
        """Validate and convert time string to time object"""
        time_value = self.cleaned_data.get('time')
        if time_value:
            # Check if it's already a time object
            if isinstance(time_value, dt_time):
                time_obj = time_value
            else:
                # Convert string (e.g., "09:00:00") to time object
                try:
                    # Parse the time string (format: HH:MM:SS)
                    time_parts = str(time_value).split(':')
                    hour = int(time_parts[0])
                    minute = int(time_parts[1])
                    second = int(time_parts[2]) if len(time_parts) > 2 else 0
                    
                    time_obj = dt_time(hour, minute, second)
                except (ValueError, IndexError, AttributeError):
                    raise ValidationError("Invalid time format selected.")
            
            # Validate time is between 9:00 AM and 5:00 PM
            if time_obj < dt_time(9, 0) or time_obj > dt_time(17, 0):
                raise ValidationError("Appointment time must be between 9:00 AM and 5:00 PM.")
            
            # Validate 30-minute intervals (should already be enforced by dropdown, but double-check)
            if time_obj.minute not in [0, 30]:
                raise ValidationError(
                    "Appointment time must be on 30-minute intervals (e.g., 9:00, 9:30, 10:00)."
                )
            
            return time_obj
        
        return None
    
    def clean(self):
        """Validate appointment doesn't conflict with existing appointments"""
        cleaned_data = super().clean()
        user_id = cleaned_data.get('user_id')
        date = cleaned_data.get('date')
        time = cleaned_data.get('time')
        
        if user_id and date and time:
            # Check for existing appointments with same doctor, date, and time
            existing = Appointment.objects.filter(
                user_id=user_id,
                date=date,
                time=time,
                status__in=['pending', 'confirmed']
            )
            
            # Exclude current appointment if editing
            if self.instance and self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)
            
            if existing.exists():
                raise ValidationError(
                    "This time slot is already booked. Please select a different time."
                )
        
        return cleaned_data


class AddServiceForm(forms.ModelForm):
    """Form for adding a new service"""
    
    class Meta:
        model = Service
        fields = ['name', 'price', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Enter service name',
                'required': True
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': '0.00',
                'step': '0.01',
                'min': '0',
                'required': True
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-textarea',
                'placeholder': 'Enter service description (optional)',
                'rows': 4
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'checkbox-input'
            })
        }
        labels = {
            'name': 'Service Name',
            'price': 'Price (₱)',
            'description': 'Description',
            'is_active': 'Active'
        }
    
    def clean_price(self):
        """Validate price is positive"""
        price = self.cleaned_data.get('price')
        if price and price < 0:
            raise ValidationError("Price cannot be negative.")
        return price


class AddDoctorForm(forms.ModelForm):
    """Form for adding a new doctor"""
    
    password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter password',
            'autocomplete': 'new-password'
        }),
        label='Password',
        min_length=6,
        help_text='Password must be at least 6 characters long.'
    )
    
    confirm_password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Confirm password',
            'autocomplete': 'new-password'
        }),
        label='Confirm Password'
    )
    
    class Meta:
        model = User
        fields = ['email', 'first_name', 'middle_name', 'last_name', 'role', 'age', 'specialization', 'phone_number', 'is_active']
        widgets = {
            'email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'doctor@example.com',
                'required': True
            }),
            'first_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'First name',
                'required': True
            }),
            'middle_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Middle name (optional)'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Last name',
                'required': True
            }),
            'role': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'age': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': 'Age',
                'min': '18',
                'max': '100'
            }),
            'specialization': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'e.g., Cardiology, Pediatrics, etc.'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '+1 (234) 567-8900',
                'type': 'tel',
                'required': True
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'checkbox-input'
            })
        }
        labels = {
            'email': 'Email Address',
            'first_name': 'First Name',
            'middle_name': 'Middle Name',
            'last_name': 'Last Name',
            'role': 'Role',
            'age': 'Age',
            'specialization': 'Specialization',
            'phone_number': 'Phone Number',
            'is_active': 'Active'
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set default role to 'doctor' and limit choices to doctor/admin
        self.fields['role'].choices = [
            ('doctor', 'Doctor'),
            ('admin', 'Admin'),
        ]
        self.fields['role'].initial = 'doctor'
    
    def clean_email(self):
        """Validate email is unique"""
        email = self.cleaned_data.get('email')
        if email:
            # Check if email already exists (exclude current instance if editing)
            existing = User.objects.filter(email=email)
            if self.instance and self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)
            if existing.exists():
                raise ValidationError("A user with this email already exists.")
        return email
    
    def clean(self):
        """Validate passwords match"""
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        
        if password and confirm_password:
            if password != confirm_password:
                raise ValidationError("Passwords do not match.")
        
        return cleaned_data
    
    def save(self, commit=True):
        """Save the user with password"""
        user = super().save(commit=False)
        user.password = self.cleaned_data['password']  # Store plain text for now (should be hashed in production)
        # Set default role to 'doctor' if not provided
        if not user.role:
            user.role = 'doctor'
        if commit:
            user.save()
        return user


class AddUserForm(forms.ModelForm):
    """Form for adding a new user (all roles)"""
    
    password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter password',
            'autocomplete': 'new-password'
        }),
        label='Password',
        min_length=6,
        help_text='Password must be at least 6 characters long.'
    )
    
    confirm_password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Confirm password',
            'autocomplete': 'new-password'
        }),
        label='Confirm Password'
    )
    
    class Meta:
        model = User
        fields = ['email', 'first_name', 'middle_name', 'last_name', 'role', 'age', 'phone_number', 'is_active', 'is_admin']
        widgets = {
            'email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'user@example.com',
                'required': True
            }),
            'first_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'First name',
                'required': True
            }),
            'middle_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Middle name (optional)'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Last name',
                'required': True
            }),
            'role': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'age': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': 'Age',
                'min': '18',
                'max': '100'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '+1 (234) 567-8900',
                'type': 'tel',
                'required': True
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'checkbox-input'
            }),
            'is_admin': forms.CheckboxInput(attrs={
                'class': 'checkbox-input'
            })
        }
        labels = {
            'email': 'Email Address',
            'first_name': 'First Name',
            'middle_name': 'Middle Name',
            'last_name': 'Last Name',
            'role': 'Role',
            'age': 'Age',
            'phone_number': 'Phone Number',
            'is_active': 'Active',
            'is_admin': 'Is Admin'
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Allow all role choices
        self.fields['role'].choices = User.ROLE_CHOICES
        self.fields['role'].initial = 'doctor'  # Default to doctor
        # Make role field not required in widget since it's hidden from UI
        self.fields['role'].required = False
    
    def clean_email(self):
        """Validate email is unique"""
        email = self.cleaned_data.get('email')
        if email:
            # Check if email already exists (exclude current instance if editing)
            existing = User.objects.filter(email=email)
            if self.instance and self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)
            if existing.exists():
                raise ValidationError("A user with this email already exists.")
        return email
    
    def clean(self):
        """Validate passwords match"""
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        
        if password and confirm_password:
            if password != confirm_password:
                raise ValidationError("Passwords do not match.")
        
        return cleaned_data
    
    def save(self, commit=True):
        """Save the user with password"""
        user = super().save(commit=False)
        user.password = self.cleaned_data['password']  # Store plain text for now (should be hashed in production)
        # Set default role to 'doctor' if not provided
        if not user.role:
            user.role = 'doctor'
        if commit:
            user.save()
        return user
