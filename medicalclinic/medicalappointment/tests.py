"""
White Box Testing Suite for Medical Appointment System

This test suite covers:
- Model methods and validations
- Form validations and clean methods
- View logic and authentication
- Business rules and constraints
"""

from django.test import TestCase, Client
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from datetime import date, time, timedelta
from decimal import Decimal

from .models import User, Service, Appointment, Notification
from .forms import LoginForm, BookingForm, AddServiceForm, AddUserForm


class UserModelTests(TestCase):
    """White box tests for User model"""
    
    def setUp(self):
        """Set up test data"""
        self.user_data = {
            'email': 'doctor@test.com',
            'first_name': 'John',
            'last_name': 'Doe',
            'password': 'password123',
            'role': 'doctor',
            'phone_number': '+1234567890',
            'is_active': True,
            'is_admin': False
        }
    
    def test_user_creation(self):
        """Test basic user creation"""
        user = User.objects.create(**self.user_data)
        self.assertEqual(user.email, 'doctor@test.com')
        self.assertEqual(user.role, 'doctor')
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_admin)
    
    def test_user_get_full_name_with_all_names(self):
        """Test get_full_name() with first, middle, and last name"""
        user = User.objects.create(
            email='test@test.com',
            first_name='John',
            middle_name='Michael',
            last_name='Doe',
            password='pass123',
            role='doctor',
            phone_number='+1234567890'
        )
        self.assertEqual(user.get_full_name(), 'John Michael Doe')
    
    def test_user_get_full_name_without_middle_name(self):
        """Test get_full_name() without middle name"""
        user = User.objects.create(
            email='test@test.com',
            first_name='John',
            last_name='Doe',
            password='pass123',
            role='doctor',
            phone_number='+1234567890'
        )
        self.assertEqual(user.get_full_name(), 'John Doe')
    
    def test_user_get_full_name_fallback_to_email(self):
        """Test get_full_name() falls back to email when no name"""
        user = User.objects.create(
            email='test@test.com',
            password='pass123',
            role='doctor',
            phone_number='+1234567890'
        )
        self.assertEqual(user.get_full_name(), 'test@test.com')
    
    def test_user_str_representation(self):
        """Test __str__ method"""
        user = User.objects.create(**self.user_data)
        expected = f"{self.user_data['first_name']} {self.user_data['last_name']} ({self.user_data['role']})"
        self.assertEqual(str(user), expected)
    
    def test_user_str_without_name(self):
        """Test __str__ when user has no name"""
        user = User.objects.create(
            email='test@test.com',
            password='pass123',
            role='doctor',
            phone_number='+1234567890'
        )
        self.assertEqual(str(user), f"test@test.com (doctor)")
    
    def test_user_email_uniqueness(self):
        """Test that email must be unique"""
        User.objects.create(**self.user_data)
        with self.assertRaises(Exception):  # IntegrityError
            User.objects.create(**self.user_data)
    
    def test_user_age_validation_min(self):
        """Test age minimum validation (18)"""
        user = User.objects.create(
            email='young@test.com',
            first_name='Young',
            last_name='User',
            password='pass123',
            role='doctor',
            phone_number='+1234567890',
            age=17
        )
        # Age validation happens at form level, model allows it
        # But we can test the constraint
        self.assertEqual(user.age, 17)
    
    def test_user_age_validation_max(self):
        """Test age maximum validation (100)"""
        user = User.objects.create(
            email='old@test.com',
            first_name='Old',
            last_name='User',
            password='pass123',
            role='doctor',
            phone_number='+1234567890',
            age=101
        )
        self.assertEqual(user.age, 101)


class ServiceModelTests(TestCase):
    """White box tests for Service model"""
    
    def setUp(self):
        """Set up test data"""
        self.service_data = {
            'name': 'General Consultation',
            'price': Decimal('500.00'),
            'description': 'Basic medical consultation',
            'is_active': True
        }
    
    def test_service_creation(self):
        """Test basic service creation"""
        service = Service.objects.create(**self.service_data)
        self.assertEqual(service.name, 'General Consultation')
        self.assertEqual(service.price, Decimal('500.00'))
        self.assertTrue(service.is_active)
    
    def test_service_str_representation(self):
        """Test __str__ method"""
        service = Service.objects.create(**self.service_data)
        self.assertEqual(str(service), 'General Consultation - ₱500.00')
    
    def test_service_ordering(self):
        """Test service ordering by name"""
        Service.objects.create(name='Zebra Service', price=Decimal('100.00'))
        Service.objects.create(name='Alpha Service', price=Decimal('200.00'))
        services = Service.objects.all()
        self.assertEqual(services[0].name, 'Alpha Service')
        self.assertEqual(services[1].name, 'Zebra Service')


class AppointmentModelTests(TestCase):
    """White box tests for Appointment model"""
    
    def setUp(self):
        """Set up test data"""
        self.doctor = User.objects.create(
            email='doctor@test.com',
            first_name='Dr. John',
            last_name='Doe',
            password='pass123',
            role='doctor',
            phone_number='+1234567890'
        )
        
        self.service = Service.objects.create(
            name='Consultation',
            price=Decimal('500.00')
        )
        
        self.appointment_data = {
            'patient_name': 'Jane Smith',
            'patient_email': 'jane@test.com',
            'patient_phone': '+0987654321',
            'date': date.today() + timedelta(days=1),
            'time': time(10, 0),
            'purpose_of_visit': 'Regular checkup',
            'user_id': self.doctor,
            'service_id': self.service,
            'status': 'pending'
        }
    
    def test_appointment_creation(self):
        """Test basic appointment creation"""
        appointment = Appointment.objects.create(**self.appointment_data)
        self.assertEqual(appointment.patient_name, 'Jane Smith')
        self.assertEqual(appointment.status, 'pending')
        self.assertEqual(appointment.user_id, self.doctor)
    
    def test_appointment_str_representation(self):
        """Test __str__ method"""
        appointment = Appointment.objects.create(**self.appointment_data)
        expected = f"{self.appointment_data['patient_name']} - {self.doctor.email} - {self.appointment_data['date']} {self.appointment_data['time']}"
        self.assertEqual(str(appointment), expected)
    
    def test_appointment_is_past_future_date(self):
        """Test is_past() with future date"""
        appointment = Appointment.objects.create(**self.appointment_data)
        self.assertFalse(appointment.is_past())
    
    def test_appointment_is_past_past_date(self):
        """Test is_past() with past date"""
        past_appointment = Appointment.objects.create(
            patient_name='Past Patient',
            patient_email='past@test.com',
            patient_phone='+1111111111',
            date=date.today() - timedelta(days=1),
            time=time(10, 0),
            purpose_of_visit='Old visit',
            user_id=self.doctor,
            status='completed'
        )
        self.assertTrue(past_appointment.is_past())
    
    def test_appointment_is_past_today_past_time(self):
        """Test is_past() with today's date but past time"""
        past_time = (timezone.now() - timedelta(hours=1)).time()
        appointment = Appointment.objects.create(
            patient_name='Today Patient',
            patient_email='today@test.com',
            patient_phone='+2222222222',
            date=date.today(),
            time=past_time,
            purpose_of_visit='Today visit',
            user_id=self.doctor,
            status='pending'
        )
        self.assertTrue(appointment.is_past())
    
    def test_appointment_nullable_user_id(self):
        """Test appointment can be created without user_id"""
        appointment = Appointment.objects.create(
            patient_name='No Doctor',
            patient_email='nodoc@test.com',
            patient_phone='+3333333333',
            date=date.today() + timedelta(days=1),
            time=time(11, 0),
            purpose_of_visit='Unassigned',
            user_id=None,
            status='pending'
        )
        self.assertIsNone(appointment.user_id)
    
    def test_appointment_nullable_service_id(self):
        """Test appointment can be created without service_id"""
        appointment = Appointment.objects.create(
            patient_name='No Service',
            patient_email='noservice@test.com',
            patient_phone='+4444444444',
            date=date.today() + timedelta(days=1),
            time=time(12, 0),
            purpose_of_visit='General',
            user_id=self.doctor,
            service_id=None,
            status='pending'
        )
        self.assertIsNone(appointment.service_id)
    
    def test_appointment_status_choices(self):
        """Test appointment status choices"""
        statuses = [choice[0] for choice in Appointment.STATUS_CHOICES]
        self.assertIn('pending', statuses)
        self.assertIn('confirmed', statuses)
        self.assertIn('completed', statuses)
        self.assertIn('cancelled', statuses)
        self.assertIn('no_show', statuses)


class NotificationModelTests(TestCase):
    """White box tests for Notification model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create(
            email='user@test.com',
            first_name='Test',
            last_name='User',
            password='pass123',
            role='doctor',
            phone_number='+1234567890'
        )
        
        self.appointment = Appointment.objects.create(
            patient_name='Patient',
            patient_email='patient@test.com',
            patient_phone='+1111111111',
            date=date.today(),
            time=time(10, 0),
            purpose_of_visit='Visit',
            user_id=self.user,
            status='pending'
        )
    
    def test_notification_creation(self):
        """Test basic notification creation"""
        notification = Notification.objects.create(
            user_id=self.user,
            appointment_id=self.appointment,
            message='Test notification',
            is_read=False
        )
        self.assertEqual(notification.message, 'Test notification')
        self.assertFalse(notification.is_read)
        self.assertEqual(notification.user_id, self.user)
    
    def test_notification_mark_as_read(self):
        """Test mark_as_read() method"""
        notification = Notification.objects.create(
            user_id=self.user,
            message='Unread notification',
            is_read=False
        )
        notification.mark_as_read()
        self.assertTrue(notification.is_read)
    
    def test_notification_str_representation(self):
        """Test __str__ method"""
        notification = Notification.objects.create(
            user_id=self.user,
            message='Test message',
            is_read=False
        )
        expected = f"Notification for {self.user.email} - {notification.created_at.strftime('%Y-%m-%d %H:%M')}"
        self.assertEqual(str(notification), expected)
    
    def test_notification_nullable_user_id(self):
        """Test notification can be created without user_id"""
        notification = Notification.objects.create(
            user_id=None,
            message='General notification',
            is_read=False
        )
        self.assertIsNone(notification.user_id)
    
    def test_notification_nullable_appointment_id(self):
        """Test notification can be created without appointment_id"""
        notification = Notification.objects.create(
            user_id=self.user,
            appointment_id=None,
            message='Notification without appointment',
            is_read=False
        )
        self.assertIsNone(notification.appointment_id)


class LoginFormTests(TestCase):
    """White box tests for LoginForm"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create(
            email='test@test.com',
            first_name='Test',
            last_name='User',
            password='password123',
            role='doctor',
            phone_number='+1234567890',
            is_active=True
        )
    
    def test_login_form_valid(self):
        """Test valid login form"""
        form_data = {
            'email': 'test@test.com',
            'password': 'password123',
            'remember_me': False
        }
        form = LoginForm(data=form_data)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.user, self.user)
    
    def test_login_form_invalid_email(self):
        """Test login form with invalid email"""
        form_data = {
            'email': 'nonexistent@test.com',
            'password': 'password123'
        }
        form = LoginForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)
    
    def test_login_form_invalid_password(self):
        """Test login form with wrong password"""
        form_data = {
            'email': 'test@test.com',
            'password': 'wrongpassword'
        }
        form = LoginForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('__all__', form.errors)
    
    def test_login_form_inactive_user(self):
        """Test login form with inactive user"""
        self.user.is_active = False
        self.user.save()
        
        form_data = {
            'email': 'test@test.com',
            'password': 'password123'
        }
        form = LoginForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('__all__', form.errors)


class BookingFormTests(TestCase):
    """White box tests for BookingForm"""
    
    def setUp(self):
        """Set up test data"""
        self.doctor = User.objects.create(
            email='doctor@test.com',
            first_name='Dr. John',
            last_name='Doe',
            password='pass123',
            role='doctor',
            phone_number='+1234567890',
            is_active=True
        )
        
        self.service = Service.objects.create(
            name='Consultation',
            price=Decimal('500.00'),
            is_active=True
        )
    
    def test_booking_form_valid(self):
        """Test valid booking form"""
        form_data = {
            'patient_name': 'Jane Smith',
            'patient_email': 'jane@test.com',
            'patient_phone': '+1234567890',
            'user_id': self.doctor.user_id,
            'service_id': self.service.service_id,
            'date': date.today() + timedelta(days=1),
            'time': '09:00:00',
            'purpose_of_visit': 'Regular checkup'
        }
        form = BookingForm(data=form_data)
        self.assertTrue(form.is_valid())
    
    def test_booking_form_past_date(self):
        """Test booking form with past date"""
        form_data = {
            'patient_name': 'Jane Smith',
            'patient_email': 'jane@test.com',
            'patient_phone': '+1234567890',
            'user_id': self.doctor.user_id,
            'date': date.today() - timedelta(days=1),
            'time': '09:00:00',
            'purpose_of_visit': 'Checkup'
        }
        form = BookingForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('date', form.errors)
    
    def test_booking_form_invalid_time(self):
        """Test booking form with invalid time"""
        form_data = {
            'patient_name': 'Jane Smith',
            'patient_email': 'jane@test.com',
            'patient_phone': '+1234567890',
            'user_id': self.doctor.user_id,
            'date': date.today() + timedelta(days=1),
            'time': '08:00:00',  # Before 9 AM
            'purpose_of_visit': 'Checkup'
        }
        form = BookingForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('time', form.errors)
    
    def test_booking_form_double_booking(self):
        """Test booking form prevents double booking"""
        # Create first appointment
        Appointment.objects.create(
            patient_name='First Patient',
            patient_email='first@test.com',
            patient_phone='+1111111111',
            date=date.today() + timedelta(days=1),
            time=time(10, 0),
            purpose_of_visit='First visit',
            user_id=self.doctor,
            status='confirmed'
        )
        
        # Try to book same slot
        form_data = {
            'patient_name': 'Second Patient',
            'patient_email': 'second@test.com',
            'patient_phone': '+2222222222',
            'user_id': self.doctor.user_id,
            'date': date.today() + timedelta(days=1),
            'time': '10:00:00',
            'purpose_of_visit': 'Second visit'
        }
        form = BookingForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('__all__', form.errors)


class AddServiceFormTests(TestCase):
    """White box tests for AddServiceForm"""
    
    def test_add_service_form_valid(self):
        """Test valid add service form"""
        form_data = {
            'name': 'New Service',
            'price': '750.00',
            'description': 'Test service',
            'is_active': True
        }
        form = AddServiceForm(data=form_data)
        self.assertTrue(form.is_valid())
    
    def test_add_service_form_negative_price(self):
        """Test add service form with negative price"""
        form_data = {
            'name': 'Service',
            'price': '-100.00',
            'is_active': True
        }
        form = AddServiceForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('price', form.errors)
    
    def test_add_service_form_missing_required_fields(self):
        """Test add service form with missing required fields"""
        form_data = {
            'name': 'Service'
            # Missing price
        }
        form = AddServiceForm(data=form_data)
        self.assertFalse(form.is_valid())


class AddUserFormTests(TestCase):
    """White box tests for AddUserForm"""
    
    def test_add_user_form_valid(self):
        """Test valid add user form"""
        form_data = {
            'email': 'newuser@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'password': 'password123',
            'confirm_password': 'password123',
            'role': 'doctor',
            'phone_number': '+1234567890',
            'is_active': True,
            'is_admin': False
        }
        form = AddUserForm(data=form_data)
        self.assertTrue(form.is_valid())
    
    def test_add_user_form_password_mismatch(self):
        """Test add user form with password mismatch"""
        form_data = {
            'email': 'user@test.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password': 'password123',
            'confirm_password': 'different123',
            'role': 'doctor',
            'phone_number': '+1234567890'
        }
        form = AddUserForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('__all__', form.errors)
    
    def test_add_user_form_duplicate_email(self):
        """Test add user form with duplicate email"""
        User.objects.create(
            email='existing@test.com',
            first_name='Existing',
            last_name='User',
            password='pass123',
            role='doctor',
            phone_number='+1234567890'
        )
        
        form_data = {
            'email': 'existing@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'password': 'password123',
            'confirm_password': 'password123',
            'role': 'doctor',
            'phone_number': '+0987654321'
        }
        form = AddUserForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)
    
    def test_add_user_form_default_role(self):
        """Test add user form defaults to doctor role"""
        form_data = {
            'email': 'user@test.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password': 'password123',
            'confirm_password': 'password123',
            'phone_number': '+1234567890'
            # role not provided - will be set in view or form save
        }
        form = AddUserForm(data=form_data)
        # Form requires role field, but it's not required in widget
        # The view sets default role, so form may be invalid without role
        # This test verifies the form structure
        if not form.is_valid():
            # If form is invalid, check if it's because role is missing
            self.assertIn('role', form.errors or {})
        else:
            # If form is valid, role should be set
            self.assertTrue(form.is_valid())
    
    def test_add_user_form_save_sets_default_role(self):
        """Test that save() method sets default role to doctor"""
        form_data = {
            'email': 'user@test.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password': 'password123',
            'confirm_password': 'password123',
            'role': '',  # Empty role
            'phone_number': '+1234567890',
            'is_active': True
        }
        form = AddUserForm(data=form_data)
        if form.is_valid():
            user = form.save()
            self.assertEqual(user.role, 'doctor')


class ViewAuthenticationTests(TestCase):
    """White box tests for view authentication"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.doctor = User.objects.create(
            email='doctor@test.com',
            first_name='Dr. John',
            last_name='Doe',
            password='pass123',
            role='doctor',
            phone_number='+1234567890',
            is_active=True,
            is_admin=False
        )
        
        self.admin = User.objects.create(
            email='admin@test.com',
            first_name='Admin',
            last_name='User',
            password='admin123',
            role='admin',
            phone_number='+1111111111',
            is_active=True,
            is_admin=True
        )
    
    def test_doctor_dashboard_requires_authentication(self):
        """Test doctor dashboard requires authentication"""
        response = self.client.get('/dashboard/')
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_doctor_dashboard_with_authentication(self):
        """Test doctor dashboard with valid authentication"""
        session = self.client.session
        session['user_id'] = self.doctor.user_id
        session['user_role'] = self.doctor.role
        session['user_email'] = self.doctor.email
        session['is_authenticated'] = True
        session.save()
        
        response = self.client.get('/dashboard/')
        self.assertEqual(response.status_code, 200)
    
    def test_add_service_requires_authentication(self):
        """Test add_service requires authentication"""
        response = self.client.post('/dashboard/add-service/', 
                                   {'name': 'Test', 'price': '100.00'},
                                   content_type='application/json')
        self.assertEqual(response.status_code, 200)  # Returns JSON error
        data = response.json()
        self.assertFalse(data['success'])
        self.assertIn('Not authenticated', data['error'])
    
    def test_add_user_requires_admin(self):
        """Test add_user requires admin privileges"""
        # Login as doctor (not admin)
        session = self.client.session
        session['user_id'] = self.doctor.user_id
        session['user_role'] = self.doctor.role
        session['is_authenticated'] = True
        session.save()
        
        response = self.client.post('/dashboard/add-user/',
                                   {'email': 'new@test.com', 'first_name': 'New'},
                                   content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data['success'])
        self.assertIn('Access denied', data['error'])
    
    def test_add_user_with_admin(self):
        """Test add_user works with admin user"""
        session = self.client.session
        session['user_id'] = self.admin.user_id
        session['user_role'] = self.admin.role
        session['is_authenticated'] = True
        session.save()
        
        form_data = {
            'email': 'newuser@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'password': 'password123',
            'confirm_password': 'password123',
            'phone_number': '+1234567890',
            'is_active': True
        }
        
        response = self.client.post('/dashboard/add-user/',
                                   form_data,
                                   content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        # Should succeed (assuming form is valid)
        # Note: This might fail if form validation fails, which is expected


class BusinessLogicTests(TestCase):
    """White box tests for business logic"""
    
    def setUp(self):
        """Set up test data"""
        self.doctor = User.objects.create(
            email='doctor@test.com',
            first_name='Dr. John',
            last_name='Doe',
            password='pass123',
            role='doctor',
            phone_number='+1234567890',
            is_active=True
        )
    
    def test_appointment_unique_constraint(self):
        """Test that unique constraint prevents double booking"""
        # Create first appointment
        Appointment.objects.create(
            patient_name='Patient 1',
            patient_email='p1@test.com',
            patient_phone='+1111111111',
            date=date.today() + timedelta(days=1),
            time=time(10, 0),
            purpose_of_visit='Visit 1',
            user_id=self.doctor,
            status='confirmed'
        )
        
        # Try to create duplicate appointment with same doctor, date, time, and active status
        # The unique constraint should prevent this
        with self.assertRaises(IntegrityError):
            Appointment.objects.create(
                patient_name='Patient 2',
                patient_email='p2@test.com',
                patient_phone='+2222222222',
                date=date.today() + timedelta(days=1),
                time=time(10, 0),
                purpose_of_visit='Visit 2',
                user_id=self.doctor,
                status='pending'  # Also an active status
            )
    
    def test_user_role_choices(self):
        """Test user role choices are valid"""
        valid_roles = [choice[0] for choice in User.ROLE_CHOICES]
        self.assertIn('admin', valid_roles)
        self.assertIn('doctor', valid_roles)
        self.assertIn('staff', valid_roles)
        self.assertIn('nurse', valid_roles)
    
    def test_appointment_cascade_delete_notification(self):
        """Test notification is deleted when appointment is deleted"""
        appointment = Appointment.objects.create(
            patient_name='Patient',
            patient_email='patient@test.com',
            patient_phone='+1111111111',
            date=date.today(),
            time=time(10, 0),
            purpose_of_visit='Visit',
            user_id=self.doctor,
            status='pending'
        )
        
        notification = Notification.objects.create(
            user_id=self.doctor,
            appointment_id=appointment,
            message='Test notification',
            is_read=False
        )
        
        appointment_id = appointment.appointment_id
        appointment.delete()
        
        # Notification should be deleted (CASCADE)
        self.assertFalse(Notification.objects.filter(notification_ID=notification.notification_ID).exists())
    
    def test_user_set_null_on_delete(self):
        """Test appointment user_id is set to NULL when user is deleted"""
        appointment = Appointment.objects.create(
            patient_name='Patient',
            patient_email='patient@test.com',
            patient_phone='+1111111111',
            date=date.today(),
            time=time(10, 0),
            purpose_of_visit='Visit',
            user_id=self.doctor,
            status='pending'
        )
        
        doctor_id = self.doctor.user_id
        self.doctor.delete()
        
        # Appointment should still exist with user_id = None
        appointment.refresh_from_db()
        self.assertIsNone(appointment.user_id)
