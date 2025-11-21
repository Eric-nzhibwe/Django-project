"""
Authentication views for the Zam Travel application.
"""
import json
import logging
from datetime import datetime, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import (
    authenticate, login, logout, get_user_model,
    update_session_auth_hash
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.utils.encoding import force_str
from django.views.decorators.csrf import csrf_exempt
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods
from django_ratelimit.decorators import ratelimit
from django_ratelimit.exceptions import Ratelimited

from .auth_utils import (
    validate_email, validate_username, validate_password_strength,
    check_login_attempts, increment_login_attempts, reset_login_attempts,
    send_verification_email, send_password_reset_email
)

# Configure logging
logger = logging.getLogger(__name__)

# Constants
ACCOUNT_LOCKOUT_MINUTES = getattr(settings, 'ACCOUNT_LOCKOUT_MINUTES', 15)
PASSWORD_RESET_TIMEOUT = getattr(settings, 'PASSWORD_RESET_TIMEOUT', 24 * 3600)  # 24 hours

User = get_user_model()

def create_api_response(success=True, message="", data=None, status=200, error_code=None, redirect_url=None):
    """Helper function to create a standardized API response."""
    response_data = {
        'success': success,
        'message': message,
    }
    
    if data is not None:
        response_data['data'] = data
        
    if error_code:
        response_data['error_code'] = error_code
        
    if redirect_url:
        response_data['redirect'] = redirect_url
        
    return JsonResponse(response_data, status=status)

from django_ratelimit.decorators import ratelimit
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import FileSystemStorage
from django.conf import settings

@csrf_exempt  # Using csrf_exempt for API views, use csrf_protect for regular forms
@require_http_methods(["POST"])
@ratelimit(key='post:username', rate='10/m', method='POST', block=False)  # More permissive rate limiting
def register_view(request):
    # Handle rate limiting with a better error message
    was_limited = getattr(request, 'limited', False)
    if was_limited:
        return create_api_response(
            success=False,
            message='Too many registration attempts. Please try again in a few minutes.',
            status=429,
            error_code='rate_limited'
        )
    """
    Handle new user registration with validation.
    
    Expected POST data (JSON or form-data):
    - username: Desired username
    - email: User's email address
    - password1: Password
    - password2: Password confirmation
    - first_name: User's first name
    - last_name: User's last name
    - phone: Contact number
    
    Returns:
    - JSON response with success/error status and appropriate messages
    """
    try:
        # Parse request data
        if request.content_type == 'application/json':
            try:
                data = json.loads(request.body)
            except json.JSONDecodeError:
                return create_api_response(
                    success=False,
                    message='Invalid JSON format',
                    status=400,
                    error_code='invalid_json'
                )
        else:
            data = request.POST.dict()
        
        # Extract and validate required fields
        username = data.get('username', '').strip()
        email = data.get('email', '').strip().lower()
        password1 = data.get('password1', '')
        password2 = data.get('password2', '')
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()
        phone = data.get('phone', '').strip()
        
        # Validate required fields
        if not all([username, email, password1, password2, first_name, last_name, phone]):
            return create_api_response(
                success=False,
                message='All fields are required',
                status=400,
                error_code='missing_fields'
            )
        
        # Validate email format
        if not validate_email(email):
            return create_api_response(
                success=False,
                message='Please enter a valid email address',
                status=400,
                error_code='invalid_email'
            )
        
        # Validate username
        if not validate_username(username):
            return create_api_response(
                success=False,
                message='Username can only contain letters, numbers, and underscores',
                status=400,
                error_code='invalid_username'
            )
        
        # Check if passwords match
        if password1 != password2:
            return create_api_response(
                success=False,
                message='Passwords do not match',
                status=400,
                error_code='password_mismatch'
            )
        
        # Validate password strength
        is_valid, message = validate_password_strength(password1)
        if not is_valid:
            return create_api_response(
                success=False,
                message=message,
                status=400,
                error_code='weak_password'
            )
        
        # Check if username or email already exists
        if User.objects.filter(username__iexact=username).exists():
            return create_api_response(
                success=False,
                message='Username already exists',
                status=400,
                error_code='username_exists'
            )
            
        if User.objects.filter(email__iexact=email).exists():
            return create_api_response(
                success=False,
                message='Email already registered',
                status=400,
                error_code='email_exists'
            )
        
        try:
            # Create the user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password1,
                first_name=first_name,
                last_name=last_name
            )
            
            # Add additional fields
            user.phone_number = phone
            user.is_active = True  # Make user active immediately (disable email verification for now)
            user.save()
            
            # Skip email verification for now
            message = 'Registration successful! You can now log in to your account.'
            
            return create_api_response(
                success=True,
                message=message,
                status=201,
                data={
                    'user_id': user.id,
                    'username': user.username,
                    'email': user.email
                }
            )
            
        except IntegrityError as e:
            logger.error(f'Error creating user: {str(e)}')
            return create_api_response(
                success=False,
                message='An error occurred while creating your account',
                status=500,
                error_code='account_creation_failed'
            )
            
    except Exception as e:
        logger.error(f'Registration error: {str(e)}', exc_info=True)
        return create_api_response(
            success=False,
            message='An error occurred during registration',
            status=500,
            error_code='server_error'
        )

@csrf_exempt  # Using csrf_exempt for API views, use csrf_protect for regular forms
@require_http_methods(["POST"])
@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def login_view(request):
    """
    Handle user login with rate limiting and security checks.
    
    Expected POST data (JSON or form-data):
    - username: User's username or email
    - password: User's password
    - remember_me: (optional) Boolean to extend session
    
    Returns:
    - JSON response with success/error status and appropriate messages
    """
    # Parse request data
    try:
        if request.content_type == 'application/json':
            try:
                data = json.loads(request.body)
            except json.JSONDecodeError:
                return create_api_response(
                    success=False,
                    message='Invalid JSON format',
                    status=400,
                    error_code='invalid_json'
                )
        else:
            data = request.POST.dict()
            
        # Extract required fields with proper defaults
        username_or_email = data.get('username', '').strip()
        password = data.get('password', '')
        remember_me = data.get('remember_me', False) in (True, 'true', '1', 1)
        
        # Validate required fields
        if not username_or_email or not password:
            increment_login_attempts(request)
            return create_api_response(
                success=False,
                message='Username/Email and password are required',
                status=400,
                error_code='missing_credentials'
            )
            
        # Check if user is already authenticated
        if request.user.is_authenticated:
            next_url = request.GET.get('next', '/')
            return create_api_response(
                success=True,
                message='User is already logged in',
                redirect_url=next_url
            )
            
        # Check for too many login attempts
        if check_login_attempts(request):
            return create_api_response(
                success=False,
                message='Too many login attempts. Please try again later.',
                status=429,
                error_code='too_many_attempts'
            )
        
        # Determine if username_or_email is an email
        is_email = '@' in username_or_email
        
        try:
            # Try to get user by email or username
            if is_email:
                user = User.objects.get(email__iexact=username_or_email)
                username = user.username
            else:
                username = username_or_email
            
            # Authenticate the user
            user = authenticate(
                request,
                username=username,
                password=password
            )
            
            if user is not None:
                # Check if account is active
                if not user.is_active:
                    return create_api_response(
                        success=False,
                        message='This account is not active. Please check your email to verify your account.',
                        status=403,
                        error_code='account_inactive'
                    )
                
                # Login successful
                login(request, user)
                reset_login_attempts(request)
                
                # Set session expiry based on remember_me
                if remember_me:
                    # 30 days
                    request.session.set_expiry(60 * 60 * 24 * 30)
                else:
                    # Session expires when browser is closed
                    request.session.set_expiry(0)
                
                # Get the next URL from the request or default to home
                next_url = data.get('next') or request.POST.get('next') or request.GET.get('next', '/')
                
                # Validate the next URL to prevent open redirects
                if next_url and not next_url.startswith(('/', 'http://localhost:8000/')):
                    next_url = '/'
                
                # Return success response with redirect URL
                return create_api_response(
                    success=True,
                    message='Login successful',
                    redirect_url=next_url,
                    data={
                        'user_id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                        'phone_number': getattr(user, 'phone_number', ''),
                        'is_authenticated': True,
                        'redirect_url': next_url
                    }
                )
            
            # If we get here, credentials were invalid
            increment_login_attempts(request)
            return create_api_response(
                success=False,
                message='Invalid username/email or password',
                status=400,
                error_code='invalid_credentials'
            )
            
        except User.DoesNotExist:
            increment_login_attempts(request)
            return create_api_response(
                success=False,
                message='Invalid username/email or password',
                status=400,
                error_code='invalid_credentials'
            )
            
    except Exception as e:
        logger.error(f'Login error: {str(e)}', exc_info=True)
        return create_api_response(
            message='An error occurred during login',
            status=500,
            error_code='server_error'
        )
        
    except Exception as e:
        logger.error(f'Login error: {str(e)}', exc_info=True)
        return create_api_response(
            success=False,
            message='An error occurred during login',
            status=500,
            error_code='server_error'
        )

        return create_api_response(
        success=False,
        message='Username already exists',
        status=400,
        error_code='username_taken'
        )
            
        if User.objects.filter(email__iexact=email).exists():
            return create_api_response(
                success=False,
                message='Email already registered',
                status=400,
                error_code='email_taken'
            )
            
        # Create the user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password1,
            first_name=first_name,
            last_name=last_name,
            is_active=not settings.EMAIL_VERIFICATION_REQUIRED
        )
        
        # Send verification email if required
        if settings.EMAIL_VERIFICATION_REQUIRED:
            send_verification_email(request, user)
            message = 'Registration successful! Please check your email to verify your account.'
        else:
            message = 'Registration successful! You can now log in.'
            
        return create_api_response(
            success=True,
            message=message,
            status=201,
            data={
                'user_id': user.id,
                'username': user.username,
                'email': user.email,
                'is_active': user.is_active,
                'email_verified': not settings.EMAIL_VERIFICATION_REQUIRED
            }
        )
        
    except IntegrityError as e:
        logger.error(f'Error creating user: {str(e)}')
        return create_api_response(
            success=False,
            message='Error creating user account',
            status=500,
            error_code='user_creation_failed'
        )
            
    except Exception as e:
        logger.error(f'Registration error: {str(e)}', exc_info=True)
        return create_api_response(
            success=False,
            message='An error occurred during registration',
            status=500,
            error_code='server_error'
        )

def user_status(request):
    """
    Get current user status and session information.
    """
    if request.user.is_authenticated:
        # Get session expiry information
        expiry = 0
        if request.session.get_expire_at_browser_close():
            expiry = 'browser_close'
        else:
            expiry = request.session.get_expiry_date().isoformat()
        
        return JsonResponse({
            'authenticated': True,
            'user': {
                'id': request.user.id,
                'username': request.user.username,
                'email': request.user.email,
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'phone_number': getattr(request.user, 'phone_number', ''),
                'is_staff': request.user.is_staff,
                'is_active': request.user.is_active,
                'last_login': request.user.last_login.isoformat() if request.user.last_login else None,
                'date_joined': request.user.date_joined.isoformat(),
                'failed_login_attempts': getattr(request.user, 'failed_login_attempts', 0),
                'last_failed_login': request.user.last_failed_login.isoformat() if hasattr(request.user, 'last_failed_login') and request.user.last_failed_login else None,
                'is_locked': getattr(request.user, 'failed_login_attempts', 0) >= getattr(settings, 'MAX_LOGIN_ATTEMPTS', 5)
            },
            'session': {
                'session_key': request.session.session_key,
                'session_expiry': expiry,
                'ip_address': get_client_ip(request),
                'user_agent': request.META.get('HTTP_USER_AGENT', '')
            }
        })
    else:
        return JsonResponse({
            'authenticated': False,
            'session': {
                'ip_address': get_client_ip(request),
                'user_agent': request.META.get('HTTP_USER_AGENT', '')
            }
        })


@require_http_methods(["POST"])
@login_required
def logout_view(request):
    """
    Handle user logout.
    """
    try:
        # Log the logout
        logger.info(f"User {request.user.username} logged out")
        
        # Clear the session
        request.session.flush()
        
        # Log the user out
        logout(request)
        
        return JsonResponse({
            'success': True,
            'message': 'Successfully logged out.'
        })
    except Exception as e:
        logger.error(f'Logout error: {str(e)}', exc_info=True)
        return JsonResponse(
            {'error': 'An error occurred during logout'}, 
            status=500
        )


@require_http_methods(["POST"])
@csrf_protect
def request_password_reset(request):
    """
    Handle password reset request.
    """
    try:
        data = json.loads(request.body)
        email = data.get('email', '').strip().lower()
        
        if not email:
            return JsonResponse(
                {'error': 'Email is required'}, 
                status=400
            )
        
        try:
            user = User.objects.get(email__iexact=email)
            
            # Generate password reset token
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            
            # Send password reset email
            send_password_reset_email(request, user)
            
            logger.info(f"Password reset requested for {email}")
            
            # Always return success to prevent user enumeration
            return JsonResponse({
                'success': True,
                'message': 'If an account exists with this email, you will receive a password reset link.'
            })
            
        except User.DoesNotExist:
            # Don't reveal that the user doesn't exist
            logger.warning(f"Password reset attempt for non-existent email: {email}")
            return JsonResponse({
                'success': True,
                'message': 'If an account exists with this email, you will receive a password reset link.'
            })
            
    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'Invalid request format'}, 
            status=400
        )
    except Exception as e:
        logger.error(f'Password reset request error: {str(e)}', exc_info=True)
        return JsonResponse(
            {'error': 'An error occurred while processing your request'}, 
            status=500
        )


@require_http_methods(["POST"])
@csrf_protect
def reset_password_confirm(request, uidb64, token):
    """
    Handle password reset confirmation.
    """
    try:
        data = json.loads(request.body)
        new_password = data.get('new_password')
        
        if not new_password:
            return JsonResponse(
                {'error': 'New password is required'}, 
                status=400
            )
        
        # Validate password strength
        is_valid, error_msg = validate_password_strength(new_password)
        if not is_valid:
            return JsonResponse(
                {'error': error_msg}, 
                status=400
            )
        
        try:
            # Decode the uidb64 to get the user
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
            
            # Check the token
            if not default_token_generator.check_token(user, token):
                return JsonResponse(
                    {'error': 'Invalid or expired reset link'}, 
                    status=400
                )
            
            # Set the new password
            user.set_password(new_password)
            user.save()
            
            # Log the password change
            logger.info(f"Password reset successful for user: {user.username}")
            
            return JsonResponse({
                'success': True,
                'message': 'Your password has been reset successfully. You can now log in with your new password.'
            })
            
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return JsonResponse(
                {'error': 'Invalid reset link'}, 
                status=400
            )
            
    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'Invalid request format'}, 
            status=400
        )
    except Exception as e:
        logger.error(f'Password reset error: {str(e)}', exc_info=True)
        return JsonResponse(
            {'error': 'An error occurred while resetting your password'}, 
            status=500
        )


@require_http_methods(["GET"])
def verify_email(request, uidb64, token):
    """
    Handle email verification.
    """
    try:
        # Decode the uidb64 to get the user
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
        
        # Check if user is already verified
        if user.is_active:
            return JsonResponse({
                'success': True,
                'message': 'Your email is already verified.'
            })
        
        # Check the token
        if not default_token_generator.check_token(user, token):
            return JsonResponse(
                {'error': 'Invalid or expired verification link'}, 
                status=400
            )
        
        # Activate the user
        user.is_active = True
        user.email_verified = True
        user.email_verified_at = timezone.now()
        user.save()
        
        # Log the email verification
        logger.info(f"Email verified for user: {user.username}")
        
        # Auto-login the user after verification
        auth_login(request, user)
        
        return JsonResponse({
            'success': True,
            'message': 'Thank you for verifying your email. Your account is now active.',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_active': user.is_active,
                'email_verified': True,
                'email_verified_at': user.email_verified_at.isoformat() if user.email_verified_at else None
            }
        })
        
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return JsonResponse(
            {'error': 'Invalid verification link'}, 
            status=400
        )
    except Exception as e:
        logger.error(f'Email verification error: {str(e)}', exc_info=True)
        return JsonResponse(
            {'error': 'An error occurred while verifying your email'}, 
            status=500
        )


@require_http_methods(["POST"])
@login_required
@login_required
@require_http_methods(["POST"])
def update_profile(request):
    """
    Handle profile updates including profile picture.
    """
    try:
        user = request.user
        data = request.POST.dict()
        files = request.FILES
        
        # Update basic user info
        if 'first_name' in data:
            user.first_name = data['first_name'].strip()
        if 'last_name' in data:
            user.last_name = data['last_name'].strip()
        if 'email' in data and data['email'] != user.email:
            # Verify email is not already in use
            if User.objects.filter(email=data['email']).exclude(pk=user.pk).exists():
                return create_api_response(
                    success=False,
                    message="Email already in use by another account.",
                    status=400
                )
            user.email = data['email']
            user.email_verified = False
            # Send verification email if email was changed
            send_verification_email(user, request)
        
        # Update profile picture if provided
        if 'profile_picture' in files:
            profile_picture = files['profile_picture']
            # Validate file type
            valid_types = ['image/jpeg', 'image/png', 'image/gif']
            if profile_picture.content_type not in valid_types:
                return create_api_response(
                    success=False,
                    message="Invalid file type. Please upload a JPEG, PNG, or GIF image.",
                    status=400
                )
            # Limit file size (5MB)
            if profile_picture.size > 5 * 1024 * 1024:
                return create_api_response(
                    success=False,
                    message="File too large. Maximum size is 5MB.",
                    status=400
                )
            # Save the file
            fs = FileSystemStorage(location=settings.MEDIA_ROOT / 'profile_pics')
            filename = fs.save(f"user_{user.id}/profile.{profile_picture.name.split('.')[-1]}", profile_picture)
            user.profile_picture = fs.url(filename)
        
        # Save the user model
        user.save()
        
        # Update profile fields if they exist
        if hasattr(user, 'profile'):
            profile = user.profile
            if 'phone_number' in data:
                profile.phone_number = data['phone_number'].strip()
            if 'bio' in data:
                profile.bio = data['bio'].strip()
            if 'date_of_birth' in data and data['date_of_birth']:
                try:
                    profile.date_of_birth = datetime.strptime(data['date_of_birth'], '%Y-%m-%d').date()
                except (ValueError, TypeError):
                    return create_api_response(
                        success=False,
                        message="Invalid date format. Please use YYYY-MM-DD.",
                        status=400
                    )
            profile.save()
        
        return create_api_response(
            success=True,
            message="Profile updated successfully!",
            data={
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email,
                'profile_picture': user.profile_picture.url if hasattr(user, 'profile_picture') and user.profile_picture else None,
                'phone_number': user.profile.phone_number if hasattr(user, 'profile') and hasattr(user.profile, 'phone_number') else None,
                'bio': user.profile.bio if hasattr(user, 'profile') and hasattr(user.profile, 'bio') else None
            }
        )
        
    except Exception as e:
        logger.error(f"Error updating profile: {str(e)}", exc_info=True)
        return create_api_response(
            success=False,
            message="An error occurred while updating your profile. Please try again.",
            status=500
        )

def change_password(request):
    """
    Handle password change for authenticated users.
    """
    try:
        data = json.loads(request.body)
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        
        if not all([current_password, new_password]):
            return JsonResponse(
                {'error': 'Current password and new password are required'}, 
                status=400
            )
        
        # Verify current password
        if not request.user.check_password(current_password):
            return JsonResponse(
                {'error': 'Current password is incorrect'}, 
                status=400
            )
        
        # Validate new password strength
        is_valid, error_msg = validate_password_strength(new_password)
        if not is_valid:
            return JsonResponse(
                {'error': error_msg}, 
                status=400
            )
        
        # Check if new password is different from current password
        if current_password == new_password:
            return JsonResponse(
                {'error': 'New password must be different from current password'}, 
                status=400
            )
        
        # Set the new password
        request.user.set_password(new_password)
        request.user.save()
        
        # Update session to prevent logout
        update_session_auth_hash(request, request.user)
        
        # Log the password change
        logger.info(f"Password changed for user: {request.user.username}")
        
        return JsonResponse({
            'success': True,
            'message': 'Your password has been changed successfully.'
        })
        
    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'Invalid request format'}, 
            status=400
        )
    except Exception as e:
        logger.error(f'Password change error: {str(e)}', exc_info=True)
        return JsonResponse(
            {'error': 'An error occurred while changing your password'}, 
            status=500
        )