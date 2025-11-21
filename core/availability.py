from django.db.models import Q
from datetime import date, timedelta
from .models import Booking, Destination

def check_availability(destination, check_in, check_out, exclude_booking=None):
    """
    Check if a destination is available for the given date range.
    
    Args:
        destination: Destination instance
        check_in: Check-in date
        check_out: Check-out date
        exclude_booking: Booking instance to exclude from check (for updates)
    
    Returns:
        bool: True if available, False if not
    """
    if not isinstance(check_in, date) or not isinstance(check_out, date):
        return False
    
    if check_in >= check_out:
        return False
    
    # Build query to find conflicting bookings
    conflicting_bookings = Booking.objects.filter(
        destination=destination,
        status__in=['confirmed', 'pending']  # Only check confirmed and pending bookings
    ).filter(
        # Check for date overlap: booking conflicts if:
        # 1. New check-in is before existing check-out AND
        # 2. New check-out is after existing check-in
        Q(check_in__lt=check_out) & Q(check_out__gt=check_in)
    )
    
    # Exclude specific booking if provided (for updates)
    if exclude_booking:
        conflicting_bookings = conflicting_bookings.exclude(id=exclude_booking.id)
    
    return not conflicting_bookings.exists()

def get_available_dates(destination, start_date=None, days_ahead=30):
    """
    Get available dates for a destination.
    
    Args:
        destination: Destination instance
        start_date: Starting date to check from (default: today)
        days_ahead: Number of days to check ahead
    
    Returns:
        list: List of available date ranges
    """
    if start_date is None:
        start_date = date.today()
    
    end_date = start_date + timedelta(days=days_ahead)
    
    # Get all bookings for this destination in the date range
    bookings = Booking.objects.filter(
        destination=destination,
        status__in=['confirmed', 'pending'],
        check_in__lte=end_date,
        check_out__gte=start_date
    ).order_by('check_in')
    
    available_ranges = []
    current_date = start_date
    
    for booking in bookings:
        # If there's a gap before this booking, it's available
        if current_date < booking.check_in:
            available_ranges.append({
                'start': current_date,
                'end': booking.check_in
            })
        
        # Move current date to after this booking
        current_date = max(current_date, booking.check_out)
    
    # If there's time left after the last booking
    if current_date < end_date:
        available_ranges.append({
            'start': current_date,
            'end': end_date
        })
    
    return available_ranges

def get_minimum_stay_dates(destination, min_nights=1):
    """
    Get dates that meet minimum stay requirements.
    
    Args:
        destination: Destination instance
        min_nights: Minimum number of nights required
    
    Returns:
        list: List of date ranges that meet minimum stay
    """
    available_ranges = get_available_dates(destination)
    valid_ranges = []
    
    for date_range in available_ranges:
        nights = (date_range['end'] - date_range['start']).days
        if nights >= min_nights:
            valid_ranges.append(date_range)
    
    return valid_ranges