from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
import os

def validate_image_file(value):
    """Validate uploaded image files."""
    if value:
        # Check file size (max 5MB)
        if value.size > 5 * 1024 * 1024:
            raise ValidationError(_('Image file too large. Maximum size is 5MB.'))
        
        # Check file extension
        ext = os.path.splitext(value.name)[1].lower()
        valid_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
        if ext not in valid_extensions:
            raise ValidationError(_('Invalid file type. Allowed types: JPG, JPEG, PNG, GIF, WEBP.'))

class User(AbstractUser):
    """Custom user model for the application."""
    email = models.EmailField(_('email address'), unique=True)
    phone_number = models.CharField(_('phone number'), max_length=20, blank=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    
    class Meta:
        verbose_name = _('user')
        verbose_name_plural = _('users')

class Destination(models.Model):
    """Destination model for travel locations."""
    name = models.CharField(_('name'), max_length=100)
    description = models.TextField(_('description'))
    location = models.CharField(_('location'), max_length=255)
    image = models.ImageField(_('image'), upload_to='destinations/', validators=[validate_image_file])
    price_per_night = models.DecimalField(_('price per night'), max_digits=10, decimal_places=2)
    is_featured = models.BooleanField(_('is featured'), default=False)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = _('destination')
        verbose_name_plural = _('destinations')
        ordering = ['name']
        indexes = [
            models.Index(fields=['is_featured']),
            models.Index(fields=['price_per_night']),
            models.Index(fields=['location']),
        ]

class Booking(models.Model):
    """Booking model for travel reservations."""
    PENDING = 'pending'
    CONFIRMED = 'confirmed'
    CANCELLED = 'cancelled'
    COMPLETED = 'completed'
    
    STATUS_CHOICES = [
        (PENDING, _('Pending')),
        (CONFIRMED, _('Confirmed')),
        (CANCELLED, _('Cancelled')),
        (COMPLETED, _('Completed')),
    ]
    
    PAYMENT_CHOICES = [
        ('Credit Card', _('Credit Card')),
        ('Bank Transfer', _('Bank Transfer')),
        ('Mobile Money', _('Mobile Money')),
    ]
    
    # User info (can be null for guest bookings)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings', null=True, blank=True)
    
    # Customer details
    customer_name = models.CharField(_('customer name'), max_length=200)
    email = models.EmailField(_('email'))
    
    # Tour details
    tour = models.CharField(_('tour/destination'), max_length=200)
    destination = models.ForeignKey(Destination, on_delete=models.SET_NULL, related_name='bookings', null=True, blank=True)
    travel_date = models.DateField(_('travel date'))
    number_of_people = models.PositiveIntegerField(_('number of people'), default=1)
    
    # Legacy fields for compatibility
    check_in = models.DateField(_('check in date'), null=True, blank=True)
    check_out = models.DateField(_('check out date'), null=True, blank=True)
    number_of_guests = models.PositiveIntegerField(_('number of guests'), default=1)
    
    # Transport details
    transport_type = models.CharField(_('transport type'), max_length=100)
    departure_location = models.CharField(_('from'), max_length=200)
    arrival_location = models.CharField(_('to'), max_length=200)
    
    # Pricing
    amount_per_person = models.DecimalField(_('amount per person'), max_digits=10, decimal_places=2)
    transport_cost = models.DecimalField(_('transport cost'), max_digits=10, decimal_places=2, default=0)
    total_price = models.DecimalField(_('total price'), max_digits=10, decimal_places=2)
    
    # Payment
    payment_method = models.CharField(_('payment method'), max_length=50, choices=PAYMENT_CHOICES)
    payment_status = models.CharField(_('payment status'), max_length=20, default='Pending')
    transaction_id = models.CharField(_('transaction ID'), max_length=100, blank=True)
    
    # Booking details
    booking_id = models.CharField(_('booking ID'), max_length=50, unique=True)
    status = models.CharField(_('status'), max_length=20, choices=STATUS_CHOICES, default=PENDING)
    special_requests = models.TextField(_('special requests'), blank=True)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    def clean(self):
        """Validate booking data."""
        # Validate travel date
        if self.travel_date and self.travel_date < timezone.now().date():
            raise ValidationError(_('Travel date cannot be in the past.'))
        
        # Legacy validation for check_in/check_out
        if self.check_in and self.check_out:
            if self.check_in >= self.check_out:
                raise ValidationError(_('Check-out date must be after check-in date.'))
            if self.check_in < timezone.now().date():
                raise ValidationError(_('Check-in date cannot be in the past.'))
        
        if self.number_of_people <= 0:
            raise ValidationError(_('Number of people must be at least 1.'))

    def save(self, *args, **kwargs):
        # Generate booking ID if not exists
        if not self.booking_id:
            import random
            import string
            self.booking_id = 'BK' + ''.join(random.choices(string.digits, k=8))
        
        self.clean()
        super().save(*args, **kwargs)

    @property
    def nights(self):
        """Calculate number of nights."""
        if self.check_in and self.check_out:
            return (self.check_out - self.check_in).days
        return 0

    def __str__(self):
        return f"{self.booking_id} - {self.customer_name} - {self.tour}"

    class Meta:
        verbose_name = _('booking')
        verbose_name_plural = _('bookings')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['destination', 'check_in']),
            models.Index(fields=['status']),
            models.Index(fields=['check_in', 'check_out']),
        ]

class ContactMessage(models.Model):
    """Model for storing contact form messages."""
    name = models.CharField(_('name'), max_length=100)
    email = models.EmailField(_('email'))
    subject = models.CharField(_('subject'), max_length=200)
    message = models.TextField(_('message'))
    is_read = models.BooleanField(_('is read'), default=False)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)

    def __str__(self):
        return f"{self.subject} - {self.name}"

    class Meta:
        verbose_name = _('contact message')
        verbose_name_plural = _('contact messages')
        ordering = ['-created_at']
