#!/usr/bin/env python
"""
Fix admin password - Run with: python manage.py shell < fix_admin_password.py
"""

from django.contrib.auth import get_user_model, authenticate

User = get_user_model()

print("=" * 60)
print("FIXING ADMIN PASSWORDS")
print("=" * 60)

# Fix eric's password
try:
    user = User.objects.get(username='eric')
    user.set_password('eric123')
    user.save()
    print(f"\n✅ Password set for: {user.username}")
    print(f"   Email: {user.email}")
    
    # Test authentication
    test = authenticate(username='eric', password='eric123')
    if test:
        print(f"   ✅ Authentication test: SUCCESS")
    else:
        print(f"   ❌ Authentication test: FAILED")
        
except User.DoesNotExist:
    print("❌ User 'eric' not found")

# Fix admin's password
try:
    user = User.objects.get(username='admin')
    user.set_password('admin123')
    user.save()
    print(f"\n✅ Password set for: {user.username}")
    print(f"   Email: {user.email}")
    
    # Test authentication
    test = authenticate(username='admin', password='admin123')
    if test:
        print(f"   ✅ Authentication test: SUCCESS")
    else:
        print(f"   ❌ Authentication test: FAILED")
        
except User.DoesNotExist:
    print("❌ User 'admin' not found")

print("\n" + "=" * 60)
print("CREDENTIALS:")
print("=" * 60)
print("Username: eric")
print("Password: eric123")
print()
print("Username: admin")
print("Password: admin123")
print("=" * 60)
