from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_http_methods
from django.middleware.csrf import get_token
import json
import logging

# Twilio SMS integration
try:
    from twilio.rest import Client
    TWILIO_AVAILABLE = True
except ImportError:
    TWILIO_AVAILABLE = False
    Client = None
    logging.warning("Twilio not installed. SMS alerts will not work. Install with: pip install twilio")

logger = logging.getLogger(__name__)

from .models import UserProfile, Event, Purchase, FormSubmission, EventFormSubmission, Subhead, SubheadLogin


def home(request):
    """Landing page - shows signup modal first for non-authenticated users"""
    context = {}
    if request.user.is_authenticated:
        # Check if user has profile, if not create one
        profile, created = UserProfile.objects.get_or_create(
            user=request.user,
            defaults={'role': 'regular'}
        )
        context['user_profile'] = profile
    return render(request, 'base.html', context)


@require_http_methods(["POST"])
@csrf_exempt
@ensure_csrf_cookie
def signup_api(request):
    """API endpoint for signup - returns JSON response"""
    try:
        data = json.loads(request.body)
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        if not username or not email or not password:
            return JsonResponse({
                'success': False,
                'message': 'All fields are required'
            }, status=400)
        
        # Validate password length
        if len(password) < 6:
            return JsonResponse({
                'success': False,
                'message': 'Password must be at least 6 characters long'
            }, status=400)
        
        # Validate email format
        if '@' not in email or '.' not in email:
            return JsonResponse({
                'success': False,
                'message': 'Please enter a valid email address'
            }, status=400)
        
        # Check if user already exists
        from django.contrib.auth.models import User
        if User.objects.filter(username=username).exists():
            return JsonResponse({
                'success': False,
                'message': 'Username already exists. Please choose a different username.'
            }, status=400)
        
        if User.objects.filter(email=email).exists():
            return JsonResponse({
                'success': False,
                'message': 'Email already exists. Please use a different email or try logging in.'
            }, status=400)
        
        # Create user
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': 'Error creating user account. Please try again.'
            }, status=500)
        
        # Create user profile (should be automatic via signals, but ensure it exists)
        try:
            profile, created = UserProfile.objects.get_or_create(
                user=user,
                defaults={'role': 'regular'}
            )
        except Exception as e:
            # If profile creation fails, delete the user
            user.delete()
            return JsonResponse({
                'success': False,
                'message': 'Error creating user profile. Please try again.'
            }, status=500)
        
        return JsonResponse({
            'success': True,
            'message': 'Signup successful! Please login.',
            'username': username
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request data. Please try again.'
        }, status=400)
    except Exception as e:
        # Log the error for debugging but return user-friendly message
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Signup error: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': 'An unexpected error occurred. Please try again later.'
        }, status=500)


@require_http_methods(["POST"])
@csrf_exempt
@ensure_csrf_cookie
def login_api(request):
    """API endpoint for login - returns JSON response"""
    try:
        data = json.loads(request.body)
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return JsonResponse({
                'success': False,
                'message': 'Username and password are required'
            }, status=400)
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if user.is_active:
                login(request, user)
                # Get or create user profile
                try:
                    profile, created = UserProfile.objects.get_or_create(
                        user=user,
                        defaults={'role': 'regular'}
                    )
                except Exception as e:
                    # If profile doesn't exist, create it
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.warning(f"Profile missing for user {username}, creating one: {str(e)}")
                    profile = UserProfile.objects.create(user=user, role='regular')
                
                # Determine redirect URL based on role
                redirect_url = '/'
                if profile.is_superadmin:
                    redirect_url = '/dashboard/'
                elif profile.is_sub_superadmin:
                    redirect_url = '/event-dashboard/'
                elif profile.is_admin:
                    redirect_url = '/dashboard/'
                
                return JsonResponse({
                    'success': True,
                    'message': 'Login successful!',
                    'redirect_url': redirect_url,
                    'user_role': profile.role
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Your account has been deactivated. Please contact support.'
                }, status=403)
        else:
            return JsonResponse({
                'success': False,
                'message': 'Invalid username or password. Please check your credentials and try again.'
            }, status=401)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request data. Please try again.'
        }, status=400)
    except Exception as e:
        # Log the error for debugging but return user-friendly message
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Login error: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': 'An unexpected error occurred. Please try again later.'
        }, status=500)


def login_view(request):
    """Traditional login view (fallback)"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, 'Login successful!')
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'login.html')


def signup_view(request):
    """Traditional signup view (fallback)"""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create user profile
            UserProfile.objects.create(user=user, role='regular')
            messages.success(request, 'Signup successful! Please login.')
            return redirect('login')
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})


@login_required
def dashboard(request):
    """Dashboard view - access controlled by role"""
    profile = request.user.profile
    
    context = {
        'user_profile': profile,
    }
    
    # Superadmin can see all
    if profile.is_superadmin:
        from .models import Event, UserProfile, Subhead
        context['events'] = Event.objects.all()
        context['all_users'] = UserProfile.objects.all()
        context['all_sub_superadmins'] = UserProfile.objects.filter(role='sub_superadmin')
        context['all_admins'] = UserProfile.objects.filter(role='admin')
        context['all_subheads'] = Subhead.objects.filter(is_active=True).select_related('sub_superadmin')
    # Sub Superadmin can see their events and admins (only their own)
    elif profile.is_sub_superadmin:
        from .models import Event, AdminAssignment, Subhead
        context['events'] = Event.objects.filter(sub_superadmin=profile)
        context['appointed_admins'] = AdminAssignment.objects.filter(
            sub_superadmin=profile,
            is_active=True
        )
        context['admin_credentials'] = profile.generated_admin_credentials.filter(is_used=False)
        context['subheads'] = Subhead.objects.filter(sub_superadmin=profile, is_active=True)
        # Get the most recent event for display
        context['current_event'] = context['events'].first()
    # Admin can see their assigned events (only their own)
    elif profile.is_admin:
        from .models import AdminAssignment
        assignments = AdminAssignment.objects.filter(
            admin_user=profile,
            is_active=True
        )
        context['assigned_events'] = [a.event for a in assignments if a.event and a.event.is_active]
        context['my_assignments'] = assignments
        # Render admin dashboard instead of regular dashboard
        return render(request, 'admin_dashboard.html', context)
    # Regular users see limited info
    else:
        context['message'] = 'Complete your event registration to access full features.'
    
    return render(request, 'dashboard.html', context)


@login_required
def products_services(request):
    """Products and Services page - only for logged in users"""
    profile = request.user.profile
    context = {
        'user_profile': profile,
    }
    return render(request, 'products_services.html', context)


def logout_view(request):
    """Logout view"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


@login_required
def event_registration(request):
    """Event registration form - first form after purchase"""
    if request.method == 'POST':
        try:
            from .models import Purchase, FormSubmission
            import json
            
            # Get form data
            event_name = request.POST.get('eventName', '').strip()
            event_date = request.POST.get('eventDate', '').strip()
            population = request.POST.get('population', '').strip()
            location = request.POST.get('location', '').strip()
            organizer_name = request.POST.get('organizerName', '').strip()
            email = request.POST.get('email', '').strip()
            phone = request.POST.get('phone', '').strip()
            additional_info = request.POST.get('additionalInfo', '').strip()
            
            # Validate required fields
            if not all([event_name, event_date, population, location, organizer_name, email, phone]):
                return JsonResponse({
                    'success': False,
                    'message': 'Please fill in all required fields.'
                }, status=400)
            
            # Get the most recent purchase for this user
            # In production, this should be created after actual payment
            purchase = Purchase.objects.filter(
                user=request.user,
                payment_status='completed'
            ).order_by('-purchase_date').first()
            
            # If no purchase exists, create one (for testing purposes)
            # In production, users should complete purchase first
            if not purchase:
                purchase = Purchase.objects.create(
                    user=request.user,
                    amount=0.00,
                    payment_status='completed',
                    transaction_id=f'TEMP_{request.user.id}_{request.user.username}'
                )
            
            # Parse event date
            from datetime import datetime
            event_date_obj = None
            if event_date:
                try:
                    event_date_obj = datetime.strptime(event_date, '%Y-%m-%d').date()
                except:
                    return JsonResponse({
                        'success': False,
                        'message': 'Invalid date format. Please use YYYY-MM-DD format.'
                    }, status=400)
            
            # Check if form already submitted and completed (has event_form)
            # Only block if they've completed BOTH forms
            existing_submission = None
            if hasattr(purchase, 'form_submission'):
                existing_submission = purchase.form_submission
                # If they've completed the second form too, redirect to dashboard
                if hasattr(existing_submission, 'event_form'):
                    return JsonResponse({
                        'success': False,
                        'message': 'You have already completed registration. Redirecting to dashboard...',
                        'redirect_url': '/event-dashboard/'
                    }, status=400)
                # If only first form is submitted, allow updating it
            
            # Create or update form submission with all form data
            if existing_submission:
                # Update existing submission
                existing_submission.event_name = event_name
                existing_submission.event_date = event_date_obj
                existing_submission.population = int(population)
                existing_submission.location = location
                existing_submission.organizer_name = organizer_name
                existing_submission.email = email
                existing_submission.phone = phone
                existing_submission.additional_info = additional_info
                existing_submission.save()
                form_submission = existing_submission
            else:
                # Create new submission
                form_submission = FormSubmission.objects.create(
                    purchase=purchase,
                    event_name=event_name,
                    event_date=event_date_obj,
                    population=int(population),
                    location=location,
                    organizer_name=organizer_name,
                    email=email,
                    phone=phone,
                    additional_info=additional_info
                )
            
            # Store form data in session for next form (for backward compatibility)
            request.session['event_registration_data'] = {
                'event_name': event_name,
                'event_date': event_date,
                'population': int(population),
                'location': location,
                'organizer_name': organizer_name,
                'email': email,
                'phone': phone,
                'additional_info': additional_info,
            }
            
            return JsonResponse({
                'success': True,
                'message': 'Event registration successful! Redirecting to event details form...',
                'redirect_url': '/event-details/'
            })
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Event registration error: {str(e)}")
            return JsonResponse({
                'success': False,
                'message': f'An error occurred: {str(e)}. Please try again.'
            }, status=500)
    
    return render(request, 'event_registration.html')


@login_required
def event_details(request):
    """Event details form - second form that promotes user to sub_superadmin"""
    # Check if user has completed first form (for both GET and POST)
    from .models import FormSubmission, EventFormSubmission, Event
    purchase = Purchase.objects.filter(
        user=request.user,
        payment_status='completed'
    ).order_by('-purchase_date').first()
    
    if request.method == 'POST':
        try:
            
            if not purchase or not hasattr(purchase, 'form_submission'):
                return JsonResponse({
                    'success': False,
                    'message': 'Please complete the event registration form first.'
                }, status=400)
            
            form_submission = purchase.form_submission
            
            # Check if already submitted
            if hasattr(form_submission, 'event_form'):
                return JsonResponse({
                    'success': False,
                    'message': 'You have already completed this form.'
                }, status=400)
            
            # Get form data
            event_type = request.POST.get('eventType', '').strip()
            estimated_crowd = request.POST.get('estimatedCrowd', '').strip()
            number_of_admins = request.POST.get('numberOfAdmins', '').strip()
            
            # Validate
            if not all([event_type, estimated_crowd, number_of_admins]):
                return JsonResponse({
                    'success': False,
                    'message': 'Please fill in all required fields.'
                }, status=400)
            
            try:
                estimated_crowd = int(estimated_crowd)
                number_of_admins = int(number_of_admins)
            except ValueError:
                return JsonResponse({
                    'success': False,
                    'message': 'Please enter valid numbers for crowd size and number of admins.'
                }, status=400)
            
            # Get event registration data from database (preferred) or session (fallback)
            event_data = {}
            if form_submission:
                # Use data from database
                event_data = {
                    'event_name': form_submission.event_name,
                    'event_date': form_submission.event_date,
                    'location': form_submission.location,
                    'additional_info': form_submission.additional_info,
                }
            else:
                # Fallback to session data
                event_data = request.session.get('event_registration_data', {})
            
            # Create event form submission
            event_form = EventFormSubmission.objects.create(
                form_submission=form_submission,
                event_type=event_type,
                estimated_crowd=estimated_crowd,
                number_of_admins=number_of_admins
            )
            
            # Get or create user profile
            profile, created = UserProfile.objects.get_or_create(
                user=request.user,
                defaults={'role': 'regular'}
            )
            
            # Promote user to sub_superadmin
            profile.role = 'sub_superadmin'
            profile.save()
            
            # Create Event record
            from datetime import datetime
            event_date = None
            if event_data.get('event_date'):
                if isinstance(event_data['event_date'], str):
                    try:
                        event_date = datetime.strptime(event_data['event_date'], '%Y-%m-%d')
                    except:
                        pass
                else:
                    # Already a date object
                    event_date = datetime.combine(event_data['event_date'], datetime.min.time())
            
            event = Event.objects.create(
                sub_superadmin=profile,
                event_type=event_type,
                event_name=event_data.get('event_name', 'My Event'),
                estimated_crowd=estimated_crowd,
                number_of_admins=number_of_admins,
                location=event_data.get('location', ''),
                event_date=event_date,
                description=event_data.get('additional_info', '')
            )
            
            # Clear session data
            if 'event_registration_data' in request.session:
                del request.session['event_registration_data']
            
            # Generate unique superadmin_id for sub_superadmin
            import secrets
            import string
            superadmin_id = f"SUPER-{secrets.token_hex(8).upper()}"
            # Ensure uniqueness
            while UserProfile.objects.filter(superadmin_id=superadmin_id).exists():
                superadmin_id = f"SUPER-{secrets.token_hex(8).upper()}"
            profile.superadmin_id = superadmin_id
            profile.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Congratulations! You are now a Sub Superadmin. Your Superadmin ID is: {superadmin_id}. Please save this ID securely.',
                'redirect_url': '/event-dashboard/',
                'superadmin_id': superadmin_id
            })
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Event details error: {str(e)}")
            return JsonResponse({
                'success': False,
                'message': f'An error occurred: {str(e)}. Please try again.'
            }, status=500)
    
    # GET request - check if user has completed first form
    if not purchase or not hasattr(purchase, 'form_submission'):
        messages.error(request, 'Please complete the event registration form first.')
        return redirect('event_registration')
    
    return render(request, 'event_details.html')


@login_required
def manage_admins(request):
    """Admin management dashboard for sub superadmins"""
    profile = request.user.profile
    
    if not profile.is_sub_superadmin:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    from .models import AdminCredential, AdminAssignment, Event
    
    # Get user's events
    events = Event.objects.filter(sub_superadmin=profile)
    
    # Get all admin credentials generated by this sub superadmin
    admin_credentials = AdminCredential.objects.filter(sub_superadmin=profile).order_by('-created_at')
    
    # Get all appointed admins
    appointed_admins = AdminAssignment.objects.filter(sub_superadmin=profile, is_active=True)
    
    context = {
        'user_profile': profile,
        'events': events,
        'admin_credentials': admin_credentials,
        'appointed_admins': appointed_admins,
    }
    
    return render(request, 'manage_admins.html', context)


@login_required
@require_http_methods(["POST"])
@csrf_exempt
def generate_admin_credential(request):
    """Generate admin credentials (ID + Code) for sub superadmins"""
    try:
        profile = request.user.profile
        
        if not profile.is_sub_superadmin:
            return JsonResponse({
                'success': False,
                'message': 'Only Sub Superadmins can generate admin credentials.'
            }, status=403)
        
        from .models import AdminCredential, Event
        import secrets
        import string
        
        # Get event ID if provided
        event_id = request.POST.get('event_id')
        event = None
        if event_id:
            try:
                event = Event.objects.get(id=event_id, sub_superadmin=profile)
            except Event.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'Event not found.'
                }, status=404)
        
        # Generate unique admin ID (format: ADMIN-XXXXX)
        admin_id = f"ADMIN-{secrets.token_hex(4).upper()}"
        
        # Generate secure code (12 characters alphanumeric)
        code_chars = string.ascii_letters + string.digits
        admin_code = ''.join(secrets.choice(code_chars) for _ in range(12))
        
        # Ensure uniqueness
        while AdminCredential.objects.filter(admin_id=admin_id).exists():
            admin_id = f"ADMIN-{secrets.token_hex(4).upper()}"
        
        # Create credential
        credential = AdminCredential.objects.create(
            admin_id=admin_id,
            admin_code=admin_code,
            sub_superadmin=profile,
            event=event
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Admin credentials generated successfully!',
            'admin_id': admin_id,
            'admin_code': admin_code,
            'credential_id': credential.id
        })
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Generate admin credential error: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'An error occurred: {str(e)}'
        }, status=500)


def admin_login(request):
    """Admin login page (using ID + Code instead of username/password)"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'admin_login.html')


def superadmin_login(request):
    """Super admin login page"""
    if request.user.is_authenticated:
        profile = request.user.profile
        if profile.is_superadmin:
            return redirect('dashboard')
    return render(request, 'superadmin_login.html')


@require_http_methods(["POST"])
@csrf_exempt
@ensure_csrf_cookie
def admin_login_api(request):
    """API endpoint for admin login using ID + Code - Admin ID + Code are final credentials"""
    try:
        data = json.loads(request.body)
        admin_id = data.get('admin_id', '').strip().upper()
        admin_code = data.get('admin_code', '').strip()
        
        if not admin_id or not admin_code:
            return JsonResponse({
                'success': False,
                'message': 'Admin ID and Code are required'
            }, status=400)
        
        from .models import AdminCredential, UserProfile, User, AdminAssignment
        from django.utils import timezone
        
        # Find credential - Admin ID + Code are the final credentials
        try:
            credential = AdminCredential.objects.get(
                admin_id=admin_id,
                admin_code=admin_code
            )
        except AdminCredential.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Invalid Admin ID or Code. Please check your credentials.'
            }, status=401)
        
        # Mark credential as used (first login)
        if not credential.is_used:
            credential.is_used = True
            credential.save()
        
        # Get or create admin user account (for Django session management)
        # Admin ID + Code remain the primary credentials
        if not credential.admin_user:
            # Create admin user account for session management
            username = f"admin_{admin_id.lower().replace('-', '_')}"
            # Ensure unique username
            base_username = username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}_{counter}"
                counter += 1
            
            # Create user with a random password (admin uses ID+Code to login, not password)
            from django.utils.crypto import get_random_string
            password = get_random_string(20)
            user = User.objects.create_user(
                username=username,
                email=f"{username}@crowdshield.local",
                password=password
            )
            
            # Create admin profile
            admin_profile = UserProfile.objects.create(
                user=user,
                role='admin'
            )
            
            # Link credential to admin profile - Admin ID + Code are stored as final credentials
            credential.admin_user = admin_profile
            credential.save()
            
            # Create admin assignment if it doesn't exist
            if not AdminAssignment.objects.filter(
                sub_superadmin=credential.sub_superadmin,
                admin_user=admin_profile,
                event=credential.event
            ).exists():
                AdminAssignment.objects.create(
                    sub_superadmin=credential.sub_superadmin,
                    admin_user=admin_profile,
                    event=credential.event,
                    credential=credential,
                    is_active=True
                )
        else:
            # Admin account exists, get user
            user = credential.admin_user.user
            
            # Ensure admin assignment exists
            if not AdminAssignment.objects.filter(
                sub_superadmin=credential.sub_superadmin,
                admin_user=credential.admin_user,
                event=credential.event
            ).exists():
                AdminAssignment.objects.create(
                    sub_superadmin=credential.sub_superadmin,
                    admin_user=credential.admin_user,
                    event=credential.event,
                    credential=credential,
                    is_active=True
                )
        
        # Store admin_id in session for reference
        request.session['admin_id'] = admin_id
        request.session['admin_credential_id'] = credential.id
        
        # Login the admin user (for Django session)
        login(request, user)
        
        return JsonResponse({
            'success': True,
            'message': 'Login successful!',
            'redirect_url': '/dashboard/',
            'user_role': 'admin',
            'admin_id': admin_id  # Return admin_id to confirm
        })
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request data. Please try again.'
        }, status=400)
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Admin login error: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'An error occurred: {str(e)}. Please try again later.'
        }, status=500)


@login_required
def admin_panel(request):
    """Admin panel for sub superadmins to manage subheads"""
    profile = request.user.profile
    
    # Only sub_superadmins and superadmins can access
    if not (profile.is_sub_superadmin or profile.is_superadmin):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    context = {
        'user_profile': profile,
    }
    return render(request, 'admin_panel.html', context)


@login_required
def complete_subhead_details(request):
    """Complete subhead details page - shown after event registration"""
    profile = request.user.profile
    
    # Only sub_superadmins and superadmins can access
    if not (profile.is_sub_superadmin or profile.is_superadmin):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    context = {
        'user_profile': profile,
    }
    return render(request, 'complete_subhead_details.html', context)


@login_required
@csrf_exempt
@ensure_csrf_cookie
def subheads_api(request, subhead_id=None):
    """API endpoint for subhead CRUD operations"""
    profile = request.user.profile
    
    # Only sub_superadmins and superadmins can access
    if not (profile.is_sub_superadmin or profile.is_superadmin):
        return JsonResponse({
            'success': False,
            'message': 'You do not have permission to access this endpoint.'
        }, status=403)
    
    if request.method == 'GET':
        # Get all subheads
        if profile.is_superadmin:
            # Superadmin can see all subheads
            subheads = Subhead.objects.filter(is_active=True).order_by('-created_at')
        else:
            # Sub superadmin can only see their own subheads
            subheads = Subhead.objects.filter(
                sub_superadmin=profile,
                is_active=True
            ).order_by('-created_at')
        
        subheads_data = [{
            'id': subhead.id,
            'name': subhead.name,
            'email': subhead.email,
            'area': subhead.area,
            'created_at': subhead.created_at.strftime('%Y-%m-%d %H:%M:%S')
        } for subhead in subheads]
        
        return JsonResponse({
            'success': True,
            'subheads': subheads_data
        })
    
    elif request.method == 'POST':
        # Create new subhead
        try:
            data = json.loads(request.body)
            name = data.get('name', '').strip()
            email = data.get('email', '').strip()
            area = data.get('area', '').strip()
            
            if not all([name, email, area]):
                return JsonResponse({
                    'success': False,
                    'message': 'All fields are required.'
                }, status=400)
            
            # Validate email format
            if '@' not in email or '.' not in email:
                return JsonResponse({
                    'success': False,
                    'message': 'Please enter a valid email address.'
                }, status=400)
            
            # Check if email already exists for this sub_superadmin
            existing = Subhead.objects.filter(
                sub_superadmin=profile,
                email=email,
                is_active=True
            ).exists()
            
            if existing:
                return JsonResponse({
                    'success': False,
                    'message': 'A subhead with this email already exists.'
                }, status=400)
            
            # Generate password for subhead (or use provided one)
            import secrets
            import string
            from django.contrib.auth.hashers import make_password
            
            # Generate a random password if not provided
            password = data.get('password', '')
            if not password:
                password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
            
            # Create subhead with hashed password
            subhead = Subhead.objects.create(
                sub_superadmin=profile,
                name=name,
                email=email,
                area=area,
                password=make_password(password)
            )
            
            # Create login credentials
            from .models import SubheadLogin
            login_id = f"SUB-{secrets.token_hex(6).upper()}"
            # Ensure uniqueness
            while SubheadLogin.objects.filter(login_id=login_id).exists():
                login_id = f"SUB-{secrets.token_hex(6).upper()}"
            
            SubheadLogin.objects.create(
                subhead=subhead,
                login_id=login_id,
                password_hash=make_password(password)
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Subhead added successfully!',
                'subhead': {
                    'id': subhead.id,
                    'name': subhead.name,
                    'email': subhead.email,
                    'area': subhead.area,
                    'login_id': login_id,
                    'password': password  # Return plain password only once for sharing
                }
            })
            
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'message': 'Invalid request data.'
            }, status=400)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Create subhead error: {str(e)}")
            return JsonResponse({
                'success': False,
                'message': f'An error occurred: {str(e)}'
            }, status=500)
    
    elif request.method == 'PUT':
        # Update subhead
        if not subhead_id:
            return JsonResponse({
                'success': False,
                'message': 'Subhead ID is required.'
            }, status=400)
        
        try:
            subhead = Subhead.objects.get(id=subhead_id)
            
            # Check permissions
            if not profile.is_superadmin and subhead.sub_superadmin != profile:
                return JsonResponse({
                    'success': False,
                    'message': 'You do not have permission to edit this subhead.'
                }, status=403)
            
            data = json.loads(request.body)
            name = data.get('name', '').strip()
            email = data.get('email', '').strip()
            area = data.get('area', '').strip()
            
            if not all([name, email, area]):
                return JsonResponse({
                    'success': False,
                    'message': 'All fields are required.'
                }, status=400)
            
            # Validate email format
            if '@' not in email or '.' not in email:
                return JsonResponse({
                    'success': False,
                    'message': 'Please enter a valid email address.'
                }, status=400)
            
            # Check if email already exists for another subhead
            existing = Subhead.objects.filter(
                sub_superadmin=profile,
                email=email,
                is_active=True
            ).exclude(id=subhead_id).exists()
            
            if existing:
                return JsonResponse({
                    'success': False,
                    'message': 'A subhead with this email already exists.'
                }, status=400)
            
            # Update subhead
            subhead.name = name
            subhead.email = email
            subhead.area = area
            subhead.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Subhead updated successfully!',
                'subhead': {
                    'id': subhead.id,
                    'name': subhead.name,
                    'email': subhead.email,
                    'area': subhead.area
                }
            })
            
        except Subhead.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Subhead not found.'
            }, status=404)
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'message': 'Invalid request data.'
            }, status=400)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Update subhead error: {str(e)}")
            return JsonResponse({
                'success': False,
                'message': f'An error occurred: {str(e)}'
            }, status=500)
    
    elif request.method == 'DELETE':
        # Delete subhead (soft delete)
        if not subhead_id:
            return JsonResponse({
                'success': False,
                'message': 'Subhead ID is required.'
            }, status=400)
        
        try:
            subhead = Subhead.objects.get(id=subhead_id)
            
            # Check permissions
            if not profile.is_superadmin and subhead.sub_superadmin != profile:
                return JsonResponse({
                    'success': False,
                    'message': 'You do not have permission to delete this subhead.'
                }, status=403)
            
            # Soft delete
            subhead.is_active = False
            subhead.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Subhead deleted successfully!'
            })
            
        except Subhead.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Subhead not found.'
            }, status=404)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Delete subhead error: {str(e)}")
            return JsonResponse({
                'success': False,
                'message': f'An error occurred: {str(e)}'
            }, status=500)
    
    return JsonResponse({
        'success': False,
        'message': 'Method not allowed.'
    }, status=405)


@require_http_methods(["GET", "POST"])
@csrf_exempt
@ensure_csrf_cookie
def subhead_login_api(request):
    """API endpoint for subhead login using login_id, password, and superadmin_id"""
    if request.method == 'GET':
        return render(request, 'subhead_login.html')
    
    try:
        data = json.loads(request.body)
        login_id = data.get('login_id', '').strip()
        password = data.get('password', '').strip()
        superadmin_id = data.get('superadmin_id', '').strip()
        has_superadmin_id = data.get('has_superadmin_id', False)
        
        if not login_id or not password:
            return JsonResponse({
                'success': False,
                'message': 'Login ID and password are required.'
            }, status=400)
        
        if has_superadmin_id and not superadmin_id:
            return JsonResponse({
                'success': False,
                'message': 'Superadmin ID is required when checkbox is checked.'
            }, status=400)
        
        from django.contrib.auth.hashers import check_password
        
        try:
            subhead_login = SubheadLogin.objects.get(login_id=login_id, is_active=True)
        except SubheadLogin.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Invalid login credentials.'
            }, status=401)
        
        # Verify password
        if not check_password(password, subhead_login.password_hash):
            return JsonResponse({
                'success': False,
                'message': 'Invalid login credentials.'
            }, status=401)
        
        # Verify superadmin_id if provided
        if has_superadmin_id:
            subhead = subhead_login.subhead
            if subhead.sub_superadmin.superadmin_id != superadmin_id:
                return JsonResponse({
                    'success': False,
                    'message': 'Invalid Superadmin ID.'
                }, status=401)
        
        # Update last login
        from django.utils import timezone
        subhead_login.last_login = timezone.now()
        subhead_login.save()
        
        # Store subhead info in session
        request.session['subhead_id'] = subhead_login.subhead.id
        request.session['subhead_name'] = subhead_login.subhead.name
        request.session['subhead_login_id'] = login_id
        
        return JsonResponse({
            'success': True,
            'message': 'Login successful!',
            'redirect_url': '/subhead-dashboard/'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request data.'
        }, status=400)
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Subhead login error: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'An error occurred: {str(e)}'
        }, status=500)


def subhead_login(request):
    """Subhead login page"""
    if request.session.get('subhead_id'):
        return redirect('subhead_dashboard')
    return render(request, 'subhead_login.html')


def subhead_dashboard(request):
    """Subhead dashboard with live stream, heatmap, and charts"""
    # Check if superadmin is accessing subhead dashboard
    subhead_id = request.GET.get('subhead_id') or request.session.get('subhead_id')
    
    if not subhead_id:
        messages.error(request, 'Please login to access your dashboard.')
        return redirect('subhead_login')
    
    try:
        subhead = Subhead.objects.get(id=subhead_id, is_active=True)
    except Subhead.DoesNotExist:
        messages.error(request, 'Subhead not found.')
        if not request.user.is_authenticated or not request.user.profile.is_superadmin:
            request.session.flush()
            return redirect('subhead_login')
        else:
            return redirect('dashboard')
    
    # Get the event for this subhead's sub_superadmin
    event = Event.objects.filter(sub_superadmin=subhead.sub_superadmin).order_by('-created_at').first()
    
    context = {
        'subhead': subhead,
        'subhead_name': request.session.get('subhead_name', subhead.name),
        'event': event,
        'is_superadmin_view': request.user.is_authenticated and request.user.profile.is_superadmin
    }
    return render(request, 'subhead_dashboard.html', context)


def subhead_logout(request):
    """Subhead logout"""
    request.session.flush()
    messages.success(request, 'You have been logged out successfully.')
    return redirect('subhead_login')


@login_required
def event_dashboard(request):
    """Event dashboard with live stream, heatmap, and analytics - shown after event details form submission"""
    profile = request.user.profile
    
    # Only sub_superadmins can access
    if not profile.is_sub_superadmin:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    # Get the most recent event for this sub_superadmin
    from .models import Event, FormSubmission, EventFormSubmission, Purchase, Subhead
    event = Event.objects.filter(sub_superadmin=profile).order_by('-created_at').first()
    
    if not event:
        messages.error(request, 'No event found. Please complete event registration first.')
        return redirect('event_registration')
    
    # Get form submission data
    purchase = Purchase.objects.filter(user=request.user, payment_status='completed').order_by('-purchase_date').first()
    form_submission = None
    event_form = None
    if purchase and hasattr(purchase, 'form_submission'):
        form_submission = purchase.form_submission
        if hasattr(form_submission, 'event_form'):
            event_form = form_submission.event_form
    
    # Get subheads for this event
    subheads = Subhead.objects.filter(sub_superadmin=profile, is_active=True)
    
    context = {
        'user_profile': profile,
        'event': event,
        'form_submission': form_submission,
        'event_form': event_form,
        'subheads': subheads,
        'superadmin_id': profile.superadmin_id,
    }
    
    return render(request, 'event_dashboard.html', context)


# SMS alert cooldown - prevent spam (store last alert time per event)
_sms_alert_cooldown = {}  # {event_id: last_alert_timestamp}
SMS_ALERT_COOLDOWN_SECONDS = 300  # 5 minutes between SMS alerts for same event

def send_sms_alert(event, alert_message, alert_type='general'):
    """
    Send SMS alert via Twilio when alerts are detected
    Includes cooldown to prevent spam (5 minutes between alerts per event)
    Returns True if SMS was sent successfully, False otherwise
    """
    if not TWILIO_AVAILABLE:
        logger.warning("Twilio not available. Cannot send SMS alerts.")
        return False
    
    # Check if SMS alerts are enabled for this event
    if not getattr(event, 'enable_sms_alerts', False):
        return False
    
    # Check cooldown - prevent spam
    from django.utils import timezone
    now = timezone.now().timestamp()
    last_alert_time = _sms_alert_cooldown.get(event.id, 0)
    if now - last_alert_time < SMS_ALERT_COOLDOWN_SECONDS:
        logger.debug(f"SMS alert cooldown active for event {event.id}. Skipping SMS.")
        return False
    
    # Check if all required Twilio credentials are present
    twilio_sid = getattr(event, 'twilio_sid', '').strip()
    twilio_auth = getattr(event, 'twilio_auth_token', '').strip()
    twilio_from = getattr(event, 'twilio_from_number', '').strip()
    twilio_to = getattr(event, 'twilio_to_number', '').strip()
    
    if not all([twilio_sid, twilio_auth, twilio_from, twilio_to]):
        logger.warning(f"Twilio credentials incomplete for event {event.id}. Cannot send SMS.")
        return False
    
    try:
        client = Client(twilio_sid, twilio_auth)
        
        # Format message based on alert type
        if alert_type == 'threshold_breach':
            message_body = f"🚨 ALERT: {event.event_name}\n\n{alert_message}\n\nLocation: {event.location or 'N/A'}\nTime: {event.event_date.strftime('%Y-%m-%d %H:%M') if event.event_date else 'N/A'}"
        elif alert_type == 'population_increase':
            message_body = f"⚠️ ALERT: {event.event_name}\n\n{alert_message}\n\nLocation: {event.location or 'N/A'}"
        else:
            message_body = f"📢 ALERT: {event.event_name}\n\n{alert_message}"
        
        # Send SMS
        message = client.messages.create(
            body=message_body,
            from_=twilio_from,
            to=twilio_to
        )
        
        # Update cooldown
        _sms_alert_cooldown[event.id] = now
        
        logger.info(f"SMS alert sent successfully for event {event.id}. Message SID: {message.sid}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send SMS alert for event {event.id}: {str(e)}")
        return False


@login_required
def analytics_api(request):
    """API endpoint to get analytics data for charts and heatmap"""
    profile = request.user.profile
    
    # Get event ID from request
    event_id = request.GET.get('event_id')
    if not event_id:
        return JsonResponse({'success': False, 'message': 'Event ID is required'}, status=400)
    
    try:
        from .models import Event, CrowdAnalytics
        from django.utils import timezone
        from datetime import timedelta
        import json
        
        # Get event and verify permissions
        from .models import AdminAssignment
        event = Event.objects.get(id=event_id)
        
        # Check permissions
        has_permission = False
        if profile.is_superadmin:
            # Super admin can access all events
            has_permission = True
        elif profile.is_sub_superadmin and event.sub_superadmin == profile:
            # Sub superadmin can access their own events
            has_permission = True
        elif profile.is_admin:
            # Admin can access their assigned events
            has_permission = AdminAssignment.objects.filter(
                admin_user=profile,
                event=event,
                is_active=True
            ).exists()
        elif hasattr(request, 'session') and request.session.get('subhead_id'):
            # Subhead can access their event
            has_permission = True
        
        if not has_permission:
            return JsonResponse({'success': False, 'message': 'Permission denied'}, status=403)
        
        # Get analytics for last 24 hours
        since = timezone.now() - timedelta(hours=24)
        analytics = CrowdAnalytics.objects.filter(
            event=event,
            timestamp__gte=since
        ).order_by('-timestamp')  # Order by most recent first
        
        # Prepare hourly data (need ascending order for chart)
        hourly_data = {}
        for analytic in analytics.order_by('timestamp'):
            hour = analytic.timestamp.strftime('%Y-%m-%d %H:00')
            if hour not in hourly_data:
                hourly_data[hour] = []
            hourly_data[hour].append(analytic.crowd_count)
        
        # Calculate average per hour
        hourly_chart_data = []
        for hour, counts in sorted(hourly_data.items()):
            hourly_chart_data.append({
                'hour': hour,
                'count': int(sum(counts) / len(counts)) if counts else 0,
                'max': max(counts) if counts else 0,
                'min': min(counts) if counts else 0
            })
        
        # Get latest density map data (first item since ordered by -timestamp)
        latest_analytic = analytics.first()
        density_map_data = None
        if latest_analytic and latest_analytic.density_map_data:
            try:
                density_map_data = json.loads(latest_analytic.density_map_data)
            except:
                pass
        
        # Get threshold from event (default to estimated_crowd if threshold not set)
        threshold = getattr(event, 'threshold', None) or event.estimated_crowd
        
        # Detect alerts: threshold breach and significant population increase
        alerts = []
        latest_count = latest_analytic.crowd_count if latest_analytic else 0
        
        # Check threshold breach
        if threshold and latest_count > threshold:
            alert_msg = f'Crowd count ({latest_count}) exceeds threshold ({threshold})'
            alerts.append({
                'type': 'threshold_breach',
                'message': alert_msg,
                'severity': 'high',
                'count': latest_count,
                'threshold': threshold,
                'timestamp': latest_analytic.timestamp.isoformat() if latest_analytic else timezone.now().isoformat()
            })
            # Send SMS alert for threshold breach
            send_sms_alert(event, alert_msg, 'threshold_breach')
        
        # Check for significant population increase (more than 20% increase in last 5 minutes)
        # Get recent analytics ordered by timestamp descending (most recent first)
        recent_analytics = list(analytics[:10])  # Last 10 records (assuming ~30s intervals)
        if len(recent_analytics) >= 2:
            # Compare with previous reading (second item in the list)
            previous_analytic = recent_analytics[1]
            previous_count = previous_analytic.crowd_count
            if previous_count > 0:
                increase_percentage = ((latest_count - previous_count) / previous_count) * 100
                if increase_percentage > 20:  # 20% increase threshold
                    alert_msg = f'Significant population increase detected: {increase_percentage:.1f}% increase ({previous_count} → {latest_count})'
                    alerts.append({
                        'type': 'population_increase',
                        'message': alert_msg,
                        'severity': 'medium',
                        'increase_percentage': round(increase_percentage, 1),
                        'previous_count': previous_count,
                        'current_count': latest_count,
                        'timestamp': latest_analytic.timestamp.isoformat() if latest_analytic else timezone.now().isoformat()
                    })
                    # Send SMS alert for population increase
                    send_sms_alert(event, alert_msg, 'population_increase')
        
        # Check for rapid increase in specific areas (if density map data is available)
        if density_map_data and isinstance(density_map_data, list) and len(density_map_data) > 0:
            # Get previous density map for comparison
            if len(recent_analytics) >= 2:
                previous_analytic = recent_analytics[1]
                if previous_analytic.density_map_data:
                    try:
                        previous_density = json.loads(previous_analytic.density_map_data)
                        if isinstance(previous_density, list) and len(previous_density) > 0:
                            # Compare density maps to find areas with significant increase
                            # This is a simplified check - you can enhance it to detect specific regions
                            current_max_density = max([max(row) if isinstance(row, list) else 0 for row in density_map_data])
                            previous_max_density = max([max(row) if isinstance(row, list) else 0 for row in previous_density])
                            if previous_max_density > 0:
                                density_increase = ((current_max_density - previous_max_density) / previous_max_density) * 100
                                if density_increase > 30:  # 30% density increase in hot spots
                                    alert_msg = f'High density area detected: {density_increase:.1f}% increase in crowd density in specific areas'
                                    alerts.append({
                                        'type': 'area_density_increase',
                                        'message': alert_msg,
                                        'severity': 'medium',
                                        'density_increase': round(density_increase, 1),
                                        'timestamp': latest_analytic.timestamp.isoformat() if latest_analytic else timezone.now().isoformat()
                                    })
                                    # Send SMS alert for area density increase
                                    send_sms_alert(event, alert_msg, 'area_density_increase')
                    except:
                        pass
        
        return JsonResponse({
            'success': True,
            'hourly_data': hourly_chart_data,
            'latest_count': latest_count,
            'density_map': density_map_data,
            'model_used': latest_analytic.model_used if latest_analytic else 'YOLO',
            'threshold': threshold,
            'alerts': alerts
        })
        
    except Event.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Event not found'}, status=404)
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Analytics API error: {str(e)}")
        return JsonResponse({'success': False, 'message': str(e)}, status=500)


@csrf_exempt
def save_analytics(request):
    """API endpoint to save analytics data from Streamlit"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Method not allowed'}, status=405)
    
    try:
        data = json.loads(request.body)
        event_id = data.get('event_id')
        crowd_count = data.get('crowd_count', 0)
        density_map_data = data.get('density_map_data', '')
        model_used = data.get('model_used', 'YOLO')
        
        if not event_id:
            return JsonResponse({'success': False, 'message': 'Event ID is required'}, status=400)
        
        from .models import Event, CrowdAnalytics
        import json as json_module
        
        event = Event.objects.get(id=event_id)
        
        # Save analytics
        analytic = CrowdAnalytics.objects.create(
            event=event,
            crowd_count=int(crowd_count),
            density_map_data=json_module.dumps(density_map_data) if density_map_data else '',
            model_used=model_used
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Analytics saved successfully',
            'analytic_id': analytic.id
        })
        
    except Event.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Event not found'}, status=404)
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Save analytics error: {str(e)}")
        return JsonResponse({'success': False, 'message': str(e)}, status=500)
