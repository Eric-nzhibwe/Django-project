#!/usr/bin/env python
"""
Test script to verify what data the registration endpoint expects
Run this to see what's actually failing
"""

import json

# This is what the JavaScript is sending
test_data = {
    "username": "testuser123",
    "email": "test@example.com",
    "password": "TestPass123",
    "password_confirm": "TestPass123",
    "first_name": "Test",
    "last_name": "User",
    "phone_number": "+260123456789"
}

print("=" * 50)
print("TEST REGISTRATION DATA")
print("=" * 50)
print(json.dumps(test_data, indent=2))
print("\nThis is what the JavaScript should be sending.")
print("\nTo test, run:")
print("python manage.py shell")
print("\nThen paste:")
print("-" * 50)
print("""
from api.serializers import RegisterSerializer
import json

test_data = {
    "username": "testuser123",
    "email": "test@example.com",
    "password": "TestPass123",
    "password_confirm": "TestPass123",
    "first_name": "Test",
    "last_name": "User",
    "phone_number": "+260123456789"
}

serializer = RegisterSerializer(data=test_data)
if serializer.is_valid():
    print("✅ Data is valid!")
    print("User would be created successfully")
else:
    print("❌ Validation failed:")
    print(json.dumps(serializer.errors, indent=2))
""")
print("-" * 50)
