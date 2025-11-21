"""
Authentication utility functions for the Zam Travel application.
"""
import re
import logging
from datetime import datetime, timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.contrib.auth.tokens import default_token_generator

# Configure logging
logger = logging.getLogger(__name__)

# Security constants
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 30
MAX_EMAIL_LENGTH = 254
MAX_LOGIN_ATTEMPTS = getattr(settings, 'MAX_LOGIN_ATTEMPTS', 5)
ACCOUNT_LOCKOUT_MINUTES = getattr(settings, 'ACCOUNT_LOCKOUT_MINUTES', 15)

# Get the User model
User = get_user_model()

# Helper Functions
def get_client_ip(request):
    """Get the client's IP address from the request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def get_login_attempts_cache_key(request):
    """Get the cache key for tracking login attempts."""
    ip = get_client_ip(request)
    return f'login_attempts:{ip}'

# Validation Functions
def validate_password_strength(password):
    """Validate password strength and return (is_valid, error_message) tuple."""
    if not password:
        return False, 'Password is required'
    
    if len(password) < PASSWORD_MIN_LENGTH:
        return False, f'Password must be at least {PASSWORD_MIN_LENGTH} characters long'
    
    if len(password) > PASSWORD_MAX_LENGTH:
        return False, f'Password must be at most {PASSWORD_MAX_LENGTH} characters long'
    
    # Check for common patterns
    if password.lower() == 'password' or '123' in password:
        return False, 'Password is too common or easily guessable'
    
    # Check for character diversity
    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(not c.isalnum() for c in password)
    
    if not (has_upper and has_lower and has_digit):
        return False, 'Password must contain at least one uppercase letter, one lowercase letter, and one number'
    
    return True, ''

def validate_username(username):
    """Validate username format and return (is_valid, error_message) tuple."""
    if not username:
        return False, 'Username is required'
    
    if len(username) < USERNAME_MIN_LENGTH:
        return False, f'Username must be at least {USERNAME_MIN_LENGTH} characters long'
    
    if len(username) > USERNAME_MAX_LENGTH:
        return False, f'Username must be at most {USERNAME_MAX_LENGTH} characters long'
    
    # Only allow alphanumeric characters, underscores, and hyphens
    if not re.match(r'^[a-zA-Z0-9_-]+$', username):
        return False, 'Username can only contain letters, numbers, underscores, and hyphens'
    
    return True, ''

def validate_email(email):
    """Validate email format and return (is_valid, error_message) tuple."""
    if not email:
        return False, 'Email is required'
    
    if len(email) > MAX_EMAIL_LENGTH:
        return False, f'Email must be at most {MAX_EMAIL_LENGTH} characters long'
    
    # Basic email format validation
    if not re.match(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$', email):
        return False, 'Please enter a valid email address'
    
    return True, ''

# Authentication Functions
def check_login_attempts(request):
    """Check if there are too many login attempts from this IP."""
    cache_key = get_login_attempts_cache_key(request)
    attempts = cache.get(cache_key, 0)
    return attempts >= MAX_LOGIN_ATTEMPTS

def increment_login_attempts(request):
    """Increment the login attempt counter for this IP."""
    cache_key = get_login_attempts_cache_key(request)
    timeout = ACCOUNT_LOCKOUT_MINUTES * 60  # Convert minutes to seconds
    cache.add(cache_key, 0, timeout=timeout)
    return cache.incr(cache_key)

def reset_login_attempts(request):
    """Reset the login attempt counter for this IP."""
    cache_key = get_login_attempts_cache_key(request)
    cache.delete(cache_key)

# Email Functions
def send_verification_email(request, user):
    """Send an email with a verification link to the user."""
    try:
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        context = {
            'user': user,
            'domain': request.get_host(),
            'uid': uid,
            'token': token,
            'protocol': 'https' if request.is_secure() else 'http',
        }
        
        subject = 'Verify your email address'
        message = render_to_string('emails/email_verification.html', context)
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com')
        recipient_list = [user.email]
        
        return send_mail(
            subject=subject,
            message='',  # Empty message as we're using html_message
            from_email=from_email,
            recipient_list=recipient_list,
            html_message=message,
            fail_silently=False
        )
    except Exception as e:
        logger.error(f'Failed to send verification email to {user.email}: {str(e)}')
        return False

def send_password_reset_email(request, user):
    """Send a password reset link to the user."""
    try:
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        context = {
            'user': user,
            'domain': request.get_host(),
            'uid': uid,
            'token': token,
            'protocol': 'https' if request.is_secure() else 'http',
            'expiry_hours': getattr(settings, 'PASSWORD_RESET_TIMEOUT', 24 * 3600) // 3600
        }
        
        subject = 'Reset your password'
        message = render_to_string('emails/password_reset_email.html', context)
        from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com')
        recipient_list = [user.email]
        
        return send_mail(
            subject=subject,
            message='',  # Empty message as we're using html_message
            from_email=from_email,
            recipient_list=recipient_list,
            fail_silently=False
        )
    except Exception as e:
        logger.error(f'Failed to send password reset email to {user.email}: {str(e)}')
        return False
