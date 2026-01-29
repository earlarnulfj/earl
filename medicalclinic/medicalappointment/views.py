# Create your views here.
import json
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.utils import timezone
from django.contrib import messages
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from datetime import datetime, timedelta
from django.db.models import Count, Q
from .models import User, Appointment, Notification, Service
from .forms import LoginForm, BookingForm, AddServiceForm, AddDoctorForm, AddUserForm

def landing_page(request):
    """Render the landing page"""
    return render(request, 'medicalappointment/landingpage.html')

def book_appointment(request):
    """Handle appointment booking"""
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.status = 'pending'  # Set initial status
            appointment.save()
            
            # Send confirmation email
            try:
                send_booking_confirmation_email(appointment)
            except Exception as e:
                # Log error but don't fail the booking
                print(f"Error sending email: {e}")
            
            # Redirect to confirmation page
            return redirect('booking_confirmation', appointment_id=appointment.appointment_id)
        else:
            # Form has errors, will be displayed in template
            messages.error(request, 'Please correct the errors below.')
    else:
        form = BookingForm()
    
    # Get today's date for min date attribute
    today = timezone.now().date()
    
    context = {
        'form': form,
        'today': today,
        'doctors': User.objects.filter(role='doctor', is_active=True).order_by('email'),
        'services': Service.objects.filter(is_active=True).order_by('name')
    }
    
    return render(request, 'medicalappointment/book_appointment.html', context)

def about(request):
    """Render the about page"""
    return render(request, 'medicalappointment/about.html')

def services(request):
    """Render the services page"""
    # Fetch all active services from database
    services_list = Service.objects.filter(is_active=True).order_by('name')
    
    context = {
        'services': services_list
    }
    
    return render(request, 'medicalappointment/services.html', context)

def doctors(request):
    """Render the doctors page"""
    # Fetch all active doctors from database
    doctors_list = User.objects.filter(role='doctor', is_active=True).order_by('last_name', 'first_name')
    
    context = {
        'doctors': doctors_list
    }
    
    return render(request, 'medicalappointment/doctors.html', context)

def contact(request):
    """Render the contact page"""
    return render(request, 'medicalappointment/contact.html')

# Email Functions
def send_booking_confirmation_email(appointment):
    """Send confirmation email to patient after booking"""
    subject = f'Appointment Confirmation - {appointment.appointment_id}'
    
    # Render HTML email template
    html_message = render_to_string(
        'medicalappointment/emails/booking_confirmation.html',
        {'appointment': appointment}
    )
    
    # Plain text fallback
    doctor_name = appointment.user_id.get_full_name() if appointment.user_id else "Unassigned"
    service_name = appointment.service_id.name if appointment.service_id else "General Consultation"
    
    text_message = f"""
Dear {appointment.patient_name},

Thank you for booking an appointment with Medical Clinic.

APPOINTMENT DETAILS:
-------------------
Appointment ID: {appointment.appointment_id}
Date: {appointment.date.strftime('%B %d, %Y')}
Time: {appointment.time.strftime('%I:%M %p')}
Doctor: {doctor_name}
Service: {service_name}
Purpose: {appointment.purpose_of_visit}

STATUS: {appointment.get_status_display().upper()}

Please arrive 10 minutes before your scheduled time.

If you need to cancel or reschedule, please contact us as soon as possible.

Thank you,
Medical Clinic Team
"""
    
    try:
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@medicalclinic.com')
        
        # Create email with both HTML and plain text versions
        email = EmailMultiAlternatives(
            subject,
            text_message,
            from_email,
            [appointment.patient_email]
        )
        email.attach_alternative(html_message, "text/html")
        email.send(fail_silently=True)
    except Exception as e:
        # Log error but don't raise
        print(f"Email sending failed: {e}")

def send_status_update_email(appointment, old_status, new_status):
    """Send email notification when appointment status changes"""
    # Only send emails for certain status changes
    if new_status not in ['confirmed', 'cancelled', 'completed', 'no_show']:
        return
    
    # Determine email template based on new status
    template_map = {
        'confirmed': 'medicalappointment/emails/status_confirmed.html',
        'cancelled': 'medicalappointment/emails/status_cancelled.html',
        'completed': 'medicalappointment/emails/status_completed.html',
        'no_show': 'medicalappointment/emails/status_no_show.html',
    }
    
    template_name = template_map.get(new_status)
    if not template_name:
        return
    
    # Subject based on status
    subject_map = {
        'confirmed': f'Appointment Confirmed - #{appointment.appointment_id}',
        'cancelled': f'Appointment Cancelled - #{appointment.appointment_id}',
        'completed': f'Thank You for Your Visit - #{appointment.appointment_id}',
        'no_show': f'Missed Appointment Notice - #{appointment.appointment_id}',
    }
    
    subject = subject_map.get(new_status, f'Appointment Status Update - #{appointment.appointment_id}')
    
    # Render HTML email
    html_message = render_to_string(
        template_name,
        {'appointment': appointment, 'old_status': old_status, 'new_status': new_status}
    )
    
    # Plain text fallback
    status_display = dict(Appointment.STATUS_CHOICES)[new_status]
    text_message = f"""
Dear {appointment.patient_name},

Your appointment status has been updated.

APPOINTMENT DETAILS:
-------------------
Appointment ID: {appointment.appointment_id}
Date: {appointment.date.strftime('%B %d, %Y')}
Time: {appointment.time.strftime('%I:%M %p')}
Status: {status_display.upper()}

Thank you,
Medical Clinic Team
"""
    
    try:
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@medicalclinic.com')
        email = EmailMultiAlternatives(
            subject,
            text_message,
            from_email,
            [appointment.patient_email]
        )
        email.attach_alternative(html_message, "text/html")
        email.send(fail_silently=True)
    except Exception as e:
        print(f"Status update email sending failed: {e}")

def booking_confirmation(request, appointment_id):
    """Display booking confirmation page"""
    appointment = get_object_or_404(Appointment, appointment_id=appointment_id)
    
    context = {
        'appointment': appointment,
        'doctor': appointment.user_id,
        'service': appointment.service_id
    }
    
    return render(request, 'medicalappointment/booking_confirmation.html', context)

# Authentication Helper Functions
def get_logged_in_user(request):
    """Get the logged-in user from session"""
    if 'user_id' in request.session:
        try:
            return User.objects.get(user_id=request.session['user_id'], is_active=True)
        except User.DoesNotExist:
            return None
    return None

def is_authenticated(request):
    """Check if user is authenticated"""
    return 'user_id' in request.session and 'is_authenticated' in request.session

def require_login(view_func):
    """Decorator to require login for views"""
    def wrapper(request, *args, **kwargs):
        if not is_authenticated(request):
            messages.warning(request, 'Please log in to access this page.')
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper

# Login and Logout Views
def login(request):
    """Login view for doctors and admins"""
    # If already logged in, redirect to dashboard
    if is_authenticated(request):
        user = get_logged_in_user(request)
        if user:
            if user.role == 'admin':
                return redirect('admin_dashboard')
            else:
                return redirect('doctor_dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            # Get user (already validated in form)
            user = form.user
            
            # Create session
            request.session['user_id'] = user.user_id
            request.session['user_role'] = user.role
            request.session['user_email'] = user.email
            request.session['is_authenticated'] = True
            
            # Handle "Remember me" - extend session duration
            if form.cleaned_data.get('remember_me'):
                # 30 days
                request.session.set_expiry(2592000)
            else:
                # Default: 2 weeks
                request.session.set_expiry(1209600)
            
            # Success message
            messages.success(request, f'Welcome back, {user.get_full_name()}!')
            
            # Redirect based on role
            if user.role == 'admin':
                return redirect('admin_dashboard')
            else:
                return redirect('doctor_dashboard')
        else:
            # Form has errors, will be displayed in template
            messages.error(request, 'Please correct the errors below.')
    else:
        form = LoginForm()
    
    return render(request, 'medicalappointment/login.html', {'form': form})

def logout(request):
    """Logout view - clear session and redirect to login"""
    user_name = None
    if 'user_email' in request.session:
        user_name = request.session.get('user_email', 'User')
    
    # Clear all session data
    request.session.flush()
    
    # Success message
    if user_name:
        messages.info(request, f'You have been logged out successfully.')
    else:
        messages.info(request, 'You have been logged out successfully.')
    
    return redirect('login')

# Doctor Dashboard Views
def doctor_dashboard(request):
    """Doctor dashboard - main view"""
    # Check authentication
    if not is_authenticated(request):
        messages.warning(request, 'Please log in to access the dashboard.')
        return redirect('login')
    
    # Get logged-in user
    doctor = get_logged_in_user(request)
    if not doctor:
        messages.error(request, 'Session expired. Please log in again.')
        return redirect('login')
    
    # Check if user is doctor or admin (admins can also access doctor dashboard for now)
    if doctor.role not in ['doctor', 'admin']:
        messages.error(request, 'Access denied. This dashboard is for doctors only.')
        return redirect('login')
    
    today = timezone.now().date()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    month_start = today.replace(day=1)
    
    # Filter appointments by doctor
    doctor_appointments = Appointment.objects.filter(user_id=doctor)
    
    # Statistics
    today_appointments = doctor_appointments.filter(date=today)
    today_count = today_appointments.count()
    
    upcoming_appointments = doctor_appointments.filter(
        date__gte=today,
        status__in=['pending', 'confirmed']
    ).order_by('date', 'time')
    upcoming_count = upcoming_appointments.count()
    
    completed_count = doctor_appointments.filter(
        date__gte=month_start,
        status='completed'
    ).count()
    
    pending_count = doctor_appointments.filter(status='pending').count()
    
    # Today's appointments
    today_appointments_list = today_appointments.order_by('time')
    
    # Recent appointments
    recent_appointments = doctor_appointments.order_by('-date', '-time')[:15]
    
    # Completed appointments (this month)
    completed_appointments = doctor_appointments.filter(
        status='completed',
        date__gte=month_start
    ).order_by('-date', '-time')[:20]
    
    # Notifications
    notifications = Notification.objects.filter(
        user_id=doctor,
        is_read=False
    ).order_by('-created_at')[:10]
    unread_notifications = notifications.count()
    
    # Get all services for display
    all_services = Service.objects.all().order_by('name')
    
    # Get all users for display (only if admin, exclude admin accounts)
    all_users = None
    if doctor.is_admin:
        all_users = User.objects.filter(is_admin=False).order_by('last_name', 'first_name')
    
    context = {
        'doctor': doctor,
        'today_count': today_count,
        'upcoming_count': upcoming_count,
        'completed_count': completed_count,
        'pending_count': pending_count,
        'today_appointments': today_appointments_list,
        'upcoming_appointments': upcoming_appointments,
        'recent_appointments': recent_appointments,
        'completed_appointments': completed_appointments,
        'notifications': notifications,
        'unread_notifications': unread_notifications,
        'all_services': all_services,
        'all_users': all_users,
    }
    
    return render(request, 'medicalappointment/dashboard.html', context)

def doctor_calendar(request):
    """Doctor calendar view"""
    # Check authentication
    if not is_authenticated(request):
        messages.warning(request, 'Please log in to access the calendar.')
        return redirect('login')
    
    # Get logged-in user
    doctor = get_logged_in_user(request)
    if not doctor:
        messages.error(request, 'Session expired. Please log in again.')
        return redirect('login')
    
    # Check if user is doctor or admin
    if doctor.role not in ['doctor', 'admin']:
        messages.error(request, 'Access denied. This dashboard is for doctors only.')
        return redirect('login')
    
    # Get year and month from query params
    year = int(request.GET.get('year', timezone.now().year))
    month = int(request.GET.get('month', timezone.now().month))
    
    # Get first day of month
    first_day = datetime(year, month, 1).date()
    
    # Get last day of month
    if month == 12:
        last_day = datetime(year + 1, 1, 1).date() - timedelta(days=1)
    else:
        last_day = datetime(year, month + 1, 1).date() - timedelta(days=1)
    
    # Get all appointments for this month
    appointments = Appointment.objects.filter(
        user_id=doctor,
        date__gte=first_day,
        date__lte=last_day
    ).order_by('date', 'time')
    
    # Build calendar weeks
    calendar_weeks = []
    current_date = first_day - timedelta(days=first_day.weekday())
    
    today = timezone.now().date()
    
    while current_date <= last_day or len(calendar_weeks) < 6:
        week = []
        for _ in range(7):
            day_appointments = appointments.filter(date=current_date)
            week.append({
                'date': current_date,
                'day': current_date.day,
                'is_today': current_date == today,
                'is_other_month': current_date.month != month,
                'appointments': day_appointments,
                'appointment_count': day_appointments.count(),
            })
            current_date += timedelta(days=1)
        calendar_weeks.append(week)
        if current_date > last_day and len(calendar_weeks) >= 4:
            break
    
    context = {
        'doctor': doctor,
        'current_month': first_day,
        'calendar_weeks': calendar_weeks,
    }
    
    return render(request, 'medicalappointment/calendar.html', context)

def doctor_reports(request):
    """Doctor reports view"""
    # Check authentication
    if not is_authenticated(request):
        messages.warning(request, 'Please log in to access reports.')
        return redirect('login')
    
    # Get logged-in user
    doctor = get_logged_in_user(request)
    if not doctor:
        messages.error(request, 'Session expired. Please log in again.')
        return redirect('login')
    
    # Check if user is doctor or admin
    if doctor.role not in ['doctor', 'admin']:
        messages.error(request, 'Access denied. This dashboard is for doctors only.')
        return redirect('login')
    
    # Get all appointments for this doctor
    appointments = Appointment.objects.filter(user_id=doctor)
    
    # Summary statistics
    total_appointments = appointments.count()
    completed_count = appointments.filter(status='completed').count()
    cancelled_count = appointments.filter(status='cancelled').count()
    unique_patients = appointments.values('patient_email').distinct().count()
    
    # Status distribution
    status_counts = {
        'completed': appointments.filter(status='completed').count(),
        'confirmed': appointments.filter(status='confirmed').count(),
        'pending': appointments.filter(status='pending').count(),
        'cancelled': appointments.filter(status='cancelled').count(),
        'no_show': appointments.filter(status='no_show').count(),
    }
    
    total_for_percentage = sum(status_counts.values()) or 1
    status_percentages = {
        key: round((value / total_for_percentage) * 100, 1)
        for key, value in status_counts.items()
    }
    
    # Monthly statistics (last 6 months)
    monthly_stats = []
    for i in range(6):
        month_date = timezone.now().date().replace(day=1) - timedelta(days=30 * i)
        month_appointments = appointments.filter(
            date__year=month_date.year,
            date__month=month_date.month
        )
        month_total = month_appointments.count()
        month_completed = month_appointments.filter(status='completed').count()
        month_cancelled = month_appointments.filter(status='cancelled').count()
        month_no_show = month_appointments.filter(status='no_show').count()
        completion_rate = round((month_completed / month_total * 100) if month_total > 0 else 0, 1)
        
        monthly_stats.append({
            'month': month_date,
            'total': month_total,
            'completed': month_completed,
            'cancelled': month_cancelled,
            'no_show': month_no_show,
            'completion_rate': completion_rate,
        })
    
    # Day of week statistics
    day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    day_stats = []
    for day_num, day_name in enumerate(day_names, start=1):
        day_appointments = appointments.filter(date__week_day=day_num)
        day_count = day_appointments.count()
        max_day = max([stat['count'] for stat in day_stats] + [day_count]) if day_stats else day_count
        percentage = round((day_count / max_day * 100) if max_day > 0 else 0, 1)
        
        day_stats.append({
            'day_name': day_name,
            'count': day_count,
            'percentage': percentage,
        })
    
    # Hour statistics
    hour_stats = []
    for hour in range(9, 18):  # 9 AM to 5 PM
        hour_appointments = appointments.filter(time__hour=hour)
        hour_count = hour_appointments.count()
        max_hour = max([stat['count'] for stat in hour_stats] + [hour_count]) if hour_stats else hour_count
        percentage = round((hour_count / max_hour * 100) if max_hour > 0 else 0, 1)
        
        hour_stats.append({
            'hour': hour,
            'count': hour_count,
            'percentage': percentage,
        })
    
    context = {
        'doctor': doctor,
        'total_appointments': total_appointments,
        'completed_count': completed_count,
        'cancelled_count': cancelled_count,
        'unique_patients': unique_patients,
        'status_counts': status_counts,
        'status_percentages': status_percentages,
        'monthly_stats': monthly_stats,
        'day_stats': day_stats,
        'hour_stats': hour_stats,
    }
    
    return render(request, 'medicalappointment/reports.html', context)

def patient_history(request):
    """Patient history list view"""
    # Check authentication
    if not is_authenticated(request):
        messages.warning(request, 'Please log in to access patient history.')
        return redirect('login')
    
    # Get logged-in user
    doctor = get_logged_in_user(request)
    if not doctor:
        messages.error(request, 'Session expired. Please log in again.')
        return redirect('login')
    
    # Check if user is doctor or admin
    if doctor.role not in ['doctor', 'admin']:
        messages.error(request, 'Access denied. This dashboard is for doctors only.')
        return redirect('login')
    
    search_query = request.GET.get('search', '')
    patient_email = request.GET.get('email', '')
    
    # If viewing specific patient detail
    if patient_email:
        appointments = Appointment.objects.filter(
            user_id=doctor,
            patient_email=patient_email
        ).order_by('-date', '-time')
        
        if appointments.exists():
            first_appointment = appointments.last()
            patient_detail = {
                'patient_name': first_appointment.patient_name,
                'patient_email': first_appointment.patient_email,
                'patient_phone': first_appointment.patient_phone,
                'appointments': appointments,
                'total_visits': appointments.count(),
                'first_visit': appointments.last().date if appointments else None,
                'last_visit': appointments.first().date if appointments else None,
                'completed_count': appointments.filter(status='completed').count(),
            }
            
            context = {
                'doctor': doctor,
                'patient_detail': patient_detail,
            }
            return render(request, 'medicalappointment/patient_history.html', context)
    
    # Patient list view
    if search_query:
        appointments = Appointment.objects.filter(
            user_id=doctor
        ).filter(
            Q(patient_name__icontains=search_query) |
            Q(patient_email__icontains=search_query) |
            Q(patient_phone__icontains=search_query)
        )
    else:
        appointments = Appointment.objects.filter(user_id=doctor)
    
    # Get unique patients with stats
    patient_data = {}
    for appointment in appointments:
        email = appointment.patient_email
        if email not in patient_data:
            patient_data[email] = {
                'patient_name': appointment.patient_name,
                'patient_email': email,
                'patient_phone': appointment.patient_phone,
                'total_visits': 0,
                'last_visit': None,
            }
        patient_data[email]['total_visits'] += 1
        if not patient_data[email]['last_visit'] or appointment.date > patient_data[email]['last_visit']:
            patient_data[email]['last_visit'] = appointment.date
    
    patients = sorted(patient_data.values(), key=lambda x: x['last_visit'] or datetime.min.date(), reverse=True)
    
    context = {
        'doctor': doctor,
        'patients': patients,
        'search_query': search_query,
    }
    
    return render(request, 'medicalappointment/patient_history.html', context)

def patient_detail(request):
    """Patient detail view (redirects to patient_history with email param)"""
    return patient_history(request)

# Admin Dashboard Views (Placeholder for now)
def admin_dashboard(request):
    """Admin dashboard - placeholder (will be implemented later)"""
    # Check authentication
    if not is_authenticated(request):
        messages.warning(request, 'Please log in to access the dashboard.')
        return redirect('login')
    
    # Get logged-in user
    admin = get_logged_in_user(request)
    if not admin:
        messages.error(request, 'Session expired. Please log in again.')
        return redirect('login')
    
    # Check if user is admin
    if not admin.is_admin:
        messages.error(request, 'Access denied. This dashboard is for administrators only.')
        return redirect('login')
    
    # For now, redirect to doctor dashboard (will create separate admin dashboard later)
    messages.info(request, 'Admin dashboard coming soon. Redirecting to doctor dashboard.')
    return redirect('doctor_dashboard')

def update_appointment_status(request, appointment_id):
    """Update appointment status via AJAX"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid method'})
    
    # Check authentication
    if not is_authenticated(request):
        return JsonResponse({'success': False, 'error': 'Not authenticated'})
    
    # Get logged-in user
    doctor = get_logged_in_user(request)
    if not doctor:
        return JsonResponse({'success': False, 'error': 'Session expired'})
    
    # Check if user is doctor or admin
    if doctor.role not in ['doctor', 'admin']:
        return JsonResponse({'success': False, 'error': 'Access denied'})
    
    appointment = get_object_or_404(Appointment, appointment_id=appointment_id, user_id=doctor)
    
    data = json.loads(request.body)
    new_status = data.get('status')
    old_status = appointment.status
    
    if new_status in dict(Appointment.STATUS_CHOICES):
        # Update status
        appointment.status = new_status
        appointment.save()
        
        # Send email notification if status changed
        if old_status != new_status:
            try:
                send_status_update_email(appointment, old_status, new_status)
            except Exception as e:
                print(f"Error sending status update email: {e}")
            
            # Create notification for doctor
            notification = None
            try:
                old_status_display = dict(Appointment.STATUS_CHOICES).get(old_status, old_status)
                new_status_display = dict(Appointment.STATUS_CHOICES).get(new_status, new_status)
                notification = Notification.objects.create(
                    user_id=doctor,
                    appointment_id=appointment,
                    message=f"Appointment #{appointment.appointment_id} status changed from {old_status_display} to {new_status_display}",
                    is_read=False
                )
            except Exception as e:
                print(f"Error creating notification: {e}")
            
            # Get updated unread notification count
            unread_count = Notification.objects.filter(user_id=doctor, is_read=False).count()
            
            # Return updated appointment data with notification info
            response_data = {
                'success': True,
                'status': new_status,
                'status_display': appointment.get_status_display(),
                'appointment_id': appointment.appointment_id,
                'notification_created': notification is not None,
                'unread_notifications': unread_count
            }
            
            # Include notification data if created
            if notification:
                from django.utils import timezone
                # Format date to match template format: "M d, Y H:i"
                created_at_formatted = timezone.localtime(notification.created_at).strftime('%b %d, %Y %H:%M')
                response_data['notification'] = {
                    'id': notification.notification_ID,
                    'message': notification.message,
                    'created_at': created_at_formatted
                }
            
            return JsonResponse(response_data)
        
        # Return updated appointment data (no status change)
        return JsonResponse({
            'success': True,
            'status': new_status,
            'status_display': appointment.get_status_display(),
            'appointment_id': appointment.appointment_id,
            'notification_created': False
        })
    
    return JsonResponse({'success': False, 'error': 'Invalid status'})

def mark_notification_as_read(request, notification_id):
    """Mark notification as read via AJAX"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid method'})
    
    # Check authentication
    if not is_authenticated(request):
        return JsonResponse({'success': False, 'error': 'Not authenticated'})
    
    # Get logged-in user
    doctor = get_logged_in_user(request)
    if not doctor:
        return JsonResponse({'success': False, 'error': 'Session expired'})
    
    # Get notification
    notification = get_object_or_404(Notification, notification_ID=notification_id, user_id=doctor)
    
    # Mark as read
    notification.is_read = True
    notification.save()
    
    return JsonResponse({'success': True})

def mark_all_notifications_as_read(request):
    """Mark all notifications as read via AJAX"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid method'})
    
    # Check authentication
    if not is_authenticated(request):
        return JsonResponse({'success': False, 'error': 'Not authenticated'})
    
    # Get logged-in user
    doctor = get_logged_in_user(request)
    if not doctor:
        return JsonResponse({'success': False, 'error': 'Session expired'})
    
    # Mark all unread notifications as read
    updated_count = Notification.objects.filter(user_id=doctor, is_read=False).update(is_read=True)
    
    return JsonResponse({
        'success': True,
        'updated_count': updated_count
    })


def add_service(request):
    """Add a new service via AJAX"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid method'})
    
    # Check authentication
    if not is_authenticated(request):
        return JsonResponse({'success': False, 'error': 'Not authenticated'})
    
    # Get logged-in user
    user = get_logged_in_user(request)
    if not user:
        return JsonResponse({'success': False, 'error': 'Session expired'})
    
    # Check if user is admin or doctor (both can add services)
    if user.role not in ['doctor', 'admin']:
        return JsonResponse({'success': False, 'error': 'Access denied'})
    
    # Parse JSON data
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        # Fallback to POST data if JSON parsing fails
        data = request.POST.dict()
    
    form = AddServiceForm(data)
    if form.is_valid():
        service = form.save()
        return JsonResponse({
            'success': True,
            'message': f'Service "{service.name}" added successfully.',
            'service': {
                'id': service.service_id,
                'name': service.name,
                'price': str(service.price),
                'description': service.description or '',
                'is_active': service.is_active
            }
        })
    else:
        # Return form errors
        errors = {}
        for field, error_list in form.errors.items():
            errors[field] = error_list[0] if error_list else 'Invalid value'
        return JsonResponse({
            'success': False,
            'error': 'Validation failed',
            'errors': errors
        })


def add_doctor(request):
    """Add a new doctor/user via AJAX"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid method'})
    
    # Check authentication
    if not is_authenticated(request):
        return JsonResponse({'success': False, 'error': 'Not authenticated'})
    
    # Get logged-in user
    user = get_logged_in_user(request)
    if not user:
        return JsonResponse({'success': False, 'error': 'Session expired'})
    
    # Only admins can add doctors
    if not user.is_admin:
        return JsonResponse({'success': False, 'error': 'Access denied. Only administrators can add doctors.'})
    
    # Parse JSON data
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        # Fallback to POST data if JSON parsing fails
        data = request.POST.dict()
    
    form = AddDoctorForm(data)
    if form.is_valid():
        doctor = form.save()
        return JsonResponse({
            'success': True,
            'message': f'Doctor "{doctor.get_full_name()}" added successfully.',
            'doctor': {
                'id': doctor.user_id,
                'email': doctor.email,
                'full_name': doctor.get_full_name(),
                'role': doctor.role,
                'specialization': doctor.specialization or '',
                'is_active': doctor.is_active
            }
        })
    else:
        # Return form errors
        errors = {}
        for field, error_list in form.errors.items():
            errors[field] = error_list[0] if error_list else 'Invalid value'
        return JsonResponse({
            'success': False,
            'error': 'Validation failed',
            'errors': errors
        })


def add_user(request):
    """Add a new user via AJAX"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid method'})
    
    # Check authentication
    if not is_authenticated(request):
        return JsonResponse({'success': False, 'error': 'Not authenticated'})
    
    # Get logged-in user
    user = get_logged_in_user(request)
    if not user:
        return JsonResponse({'success': False, 'error': 'Session expired'})
    
    # Only admins can add users
    if not user.is_admin:
        return JsonResponse({'success': False, 'error': 'Access denied. Only administrators can add users.'})
    
    # Parse JSON data
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        # Fallback to POST data if JSON parsing fails
        data = request.POST.dict()
    
    # Set default role to 'doctor' if not provided
    if 'role' not in data or not data['role']:
        data['role'] = 'doctor'
    
    form = AddUserForm(data)
    if form.is_valid():
        new_user = form.save()
        return JsonResponse({
            'success': True,
            'message': f'User "{new_user.get_full_name()}" added successfully.',
            'user': {
                'id': new_user.user_id,
                'email': new_user.email,
                'full_name': new_user.get_full_name(),
                'role': new_user.role,
                'is_active': new_user.is_active,
                'is_admin': new_user.is_admin
            }
        })
    else:
        # Return form errors
        errors = {}
        for field, error_list in form.errors.items():
            errors[field] = error_list[0] if error_list else 'Invalid value'
        return JsonResponse({
            'success': False,
            'error': 'Validation failed',
            'errors': errors
        })