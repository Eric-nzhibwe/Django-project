#!/usr/bin/env python
"""
Quick script to reset admin password
Usage: python reset_admin_password.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

# Reset admin password
username = 'admin'
new_password = 'admin123'  # Change this to your desired password

try:
    user = User.objects.get(username=username)
    user.set_password(new_password)
    user.is_staff = True
    user.is_superuser = True
    user.save()
    print(f"✅ Password reset successfully for user: {username}")
    print(f"   Username: {username}")
    print(f"   Password: {new_password}")
    print(f"   Email: {user.email}")
    print(f"   is_staff: {user.is_staff}")
    print(f"   is_superuser: {user.is_superuser}")
except User.DoesNotExist:
    print(f"❌ User '{username}' does not exist")
