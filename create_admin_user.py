#!/usr/bin/env python
"""
Script to create an admin user for Zam-Travel
Run this with: python manage.py shell < create_admin_user.py
Or copy and paste into: python manage.py shell
"""

from django.contrib.auth import get_user_model

User = get_user_model()

# Admin user details
username = 'admin'
email = 'admin@zamtravel.com'
password = 'admin123'  # Change this to a secure password!
first_name = 'Admin'
last_name = 'User'

# Check if admin user already exists
if User.objects.filter(username=username).exists():
    print(f"❌ User '{username}' already exists!")
    user = User.objects.get(username=username)
    print(f"   Email: {user.email}")
    print(f"   Is staff: {user.is_staff}")
    print(f"   Is superuser: {user.is_superuser}")
    print("\nTo reset password, run:")
    print(f"   python reset_admin_password.py")
else:
    # Create admin user
    user = User.objects.create_superuser(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name
    )
    print("✅ Admin user created successfully!")
    print(f"   Username: {username}")
    print(f"   Email: {email}")
    print(f"   Password: {password}")
    print(f"   Is staff: {user.is_staff}")
    print(f"   Is superuser: {user.is_superuser}")
    print("\n⚠️  IMPORTANT: Change the password after first login!")
    print(f"\nYou can now login at: http://localhost:8000/admin/login/")
