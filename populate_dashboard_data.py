#!/usr/bin/env python
"""
Populate the database with sample data for admin dashboard
Run with: python manage.py shell < populate_dashboard_data.py
"""

from django.contrib.auth import get_user_model
from core.models import Destination, Booking, ContactMessage
from datetime import datetime, timedelta
from decimal import Decimal
import random

User = get_user_model()

print("=" * 60)
print("POPULATING ADMIN DASHBOARD WITH SAMPLE DATA")
print("=" * 60)

# Create sample destinations
destinations_data = [
    {
        'name': 'Victoria Falls',
        'description': 'One of the Seven Natural Wonders of the World. Experience the majestic waterfalls and thrilling activities.',
        'location': 'Livingstone, Zambia',
        'price_per_night': Decimal('150.00'),
        'is_featured': True
    },
    {
        'name': 'South Luangwa National Park',
        'description': 'Premier wildlife destination with walking safaris and abundant wildlife viewing opportunities.',
        'location': 'Eastern Zambia',
        'price_per_night': Decimal('200.00'),
        'is_featured': True
    },
    {
        'name': 'Lower Zambezi National Park',
        'description': 'Pristine wilderness area offering canoeing, fishing, and game viewing along the Zambezi River.',
        'location': 'Southern Zambia',
        'price_per_night': Decimal('180.00'),
        'is_featured': True
    },
    {
        'name': 'Lake Kariba',
        'description': 'Massive man-made lake perfect for fishing, boating, and relaxation with stunning sunsets.',
        'location': 'Southern Province',
        'price_per_night': Decimal('120.00'),
        'is_featured': False
    },
    {
        'name': 'Kafue National Park',
        'description': 'One of the largest national parks in Africa with diverse ecosystems and wildlife.',
        'location': 'Central Zambia',
        'price_per_night': Decimal('175.00'),
        'is_featured': True
    }
]

print("\n📍 Creating Destinations...")
destinations = []
for dest_data in destinations_data:
    destination, created = Destination.objects.get_or_create(
        name=dest_data['name'],
        defaults=dest_data
    )
    if created:
        print(f"  ✅ Created: {destination.name}")
    else:
        print(f"  ℹ️  Already exists: {destination.name}")
    destinations.append(destination)

# Get or create sample users
print("\n👥 Creating Sample Users...")
sample_users = []

user_data = [
    {'email': 'john.doe@example.com', 'username': 'johndoe', 'first_name': 'John', 'last_name': 'Doe', 'phone_number': '+260971234567'},
    {'email': 'jane.smith@example.com', 'username': 'janesmith', 'first_name': 'Jane', 'last_name': 'Smith', 'phone_number': '+260972345678'},
    {'email': 'mike.wilson@example.com', 'username': 'mikewilson', 'first_name': 'Mike', 'last_name': 'Wilson', 'phone_number': '+260973456789'},
]

for user_info in user_data:
    user, created = User.objects.get_or_create(
        email=user_info['email'],
        defaults={
            'username': user_info['username'],
            'first_name': user_info['first_name'],
            'last_name': user_info['last_name'],
            'phone_number': user_info['phone_number']
        }
    )
    if created:
        user.set_password('password123')
        user.save()
        print(f"  ✅ Created: {user.email}")
    else:
        print(f"  ℹ️  Already exists: {user.email}")
    sample_users.append(user)

# Create sample bookings
print("\n📅 Creating Sample Bookings...")
booking_statuses = ['pending', 'confirmed', 'cancelled', 'completed']
transport_types = ['Bus', 'Car', 'Flight', 'Train']
payment_methods = ['card', 'mobile_money', 'bank_transfer', 'cash']

for i in range(15):
    days_ago = random.randint(1, 30)
    travel_days_ahead = random.randint(5, 60)
    
    destination = random.choice(destinations)
    user = random.choice(sample_users) if random.random() > 0.3 else None
    
    booking_data = {
        'customer_name': f"{random.choice(['John', 'Jane', 'Mike', 'Sarah', 'David'])} {random.choice(['Smith', 'Johnson', 'Williams', 'Brown', 'Jones'])}",
        'email': f"customer{i}@example.com",
        'tour': destination.name,
        'destination': destination,
        'travel_date': (datetime.now() + timedelta(days=travel_days_ahead)).date(),
        'number_of_people': random.randint(1, 6),
        'transport_type': random.choice(transport_types),
        'departure_location': random.choice(['Lusaka', 'Ndola', 'Kitwe', 'Livingstone']),
        'arrival_location': destination.location,
        'amount_per_person': destination.price_per_night,
        'transport_cost': Decimal(str(random.randint(50, 200))),
        'total_price': destination.price_per_night * random.randint(1, 6) + Decimal(str(random.randint(50, 200))),
        'payment_method': random.choice(payment_methods),
        'payment_status': random.choice(['pending', 'success', 'failed']),
        'status': random.choice(booking_statuses),
        'special_requests': random.choice(['', 'Vegetarian meals', 'Window seat', 'Extra luggage', 'Wheelchair accessible']),
        'user': user
    }
    
    booking = Booking.objects.create(**booking_data)
    print(f"  ✅ Booking #{booking.booking_id}: {booking.customer_name} - {booking.tour} ({booking.status})")

# Create sample contact messages
print("\n📧 Creating Sample Contact Messages...")
contact_data = [
    {
        'name': 'Alice Cooper',
        'email': 'alice.cooper@example.com',
        'subject': 'Inquiry about Victoria Falls tour',
        'message': 'Hi, I would like to know more about the Victoria Falls tour packages. What activities are included?'
    },
    {
        'name': 'Bob Martin',
        'email': 'bob.martin@example.com',
        'subject': 'Group booking discount',
        'message': 'Do you offer discounts for group bookings? We are a party of 10 people interested in South Luangwa.'
    },
    {
        'name': 'Carol White',
        'email': 'carol.white@example.com',
        'subject': 'Payment options',
        'message': 'What payment methods do you accept? Can I pay in installments?'
    },
    {
        'name': 'David Brown',
        'email': 'david.brown@example.com',
        'subject': 'Cancellation policy',
        'message': 'What is your cancellation policy? I need to know before I book.'
    },
    {
        'name': 'Emma Davis',
        'email': 'emma.davis@example.com',
        'subject': 'Accommodation options',
        'message': 'Are there different accommodation options available at Lower Zambezi?'
    }
]

for contact_info in contact_data:
    message, created = ContactMessage.objects.get_or_create(
        email=contact_info['email'],
        subject=contact_info['subject'],
        defaults={
            'name': contact_info['name'],
            'message': contact_info['message']
        }
    )
    if created:
        print(f"  ✅ Message from: {message.name}")
    else:
        print(f"  ℹ️  Already exists: {message.name}")

# Print summary
print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)
print(f"✅ Destinations: {Destination.objects.count()}")
print(f"✅ Users: {User.objects.count()}")
print(f"✅ Bookings: {Booking.objects.count()}")
print(f"✅ Contact Messages: {ContactMessage.objects.count()}")
print(f"✅ Featured Tours: {Destination.objects.filter(is_featured=True).count()}")
print(f"✅ Confirmed Bookings: {Booking.objects.filter(status='confirmed').count()}")
print("\n🎉 Sample data populated successfully!")
print("=" * 60)
