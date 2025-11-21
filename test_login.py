#!/usr/bin/env python
"""
Quick test script to verify login endpoint
"""
import os
import sys
import django

# Add the project directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.contrib.auth import get_user_model
import json

User = get_user_model()

# Create a test user if it doesn't exist
username = 'testuser'
password = 'testpass123'
email = 'test@example.com'

try:
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            'email': email,
            'first_name': 'Test',
            'last_name': 'User'
        }
    )

    if created:
        user.set_password(password)
        user.save()
        print(f"✓ Created test user: {username}")
    else:
        # Update password to make sure it's correct
        user.set_password(password)
        user.save()
        print(f"✓ Test user already exists: {username}, password updated")

    print(f"\nTest credentials:")
    print(f"  Username: {username}")
    print(f"  Password: {password}")
    print(f"\nYou can now try logging in through the browser at http://localhost:8000/auth/")
    
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
