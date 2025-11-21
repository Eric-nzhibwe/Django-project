from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.utils.html import strip_tags
import logging

logger = logging.getLogger(__name__)

def send_booking_confirmation_email(booking):
    """Send booking confirmation email to user."""
    try:
        subject = f'Booking Confirmation - {booking.booking_id}'
        
        # Determine recipient email
        recipient_email = booking.email if booking.email else (booking.user.email if booking.user else None)
        
        if not recipient_email:
            logger.error("No email address found for booking")
            return False
        
        # Create HTML email content
        html_message = render_to_string('emails/booking_confirmation.html', {
            'booking': booking,
            'user': booking.user,
            'destination': booking.destination,
            'customer_name': booking.customer_name,
            'tour': booking.tour,
        })
        
        # Create plain text version
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Booking confirmation email sent to {recipient_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send booking confirmation email: {str(e)}")
        return False

def send_booking_status_update_email(booking):
    """Send email when booking status changes."""
    try:
        subject = f'Booking Update - {booking.booking_id}'
        
        # Determine recipient email
        recipient_email = booking.email if booking.email else (booking.user.email if booking.user else None)
        
        if not recipient_email:
            logger.error("No email address found for booking")
            return False
        
        html_message = render_to_string('emails/booking_status_update.html', {
            'booking': booking,
            'user': booking.user,
            'destination': booking.destination,
            'customer_name': booking.customer_name,
            'tour': booking.tour,
        })
        
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Booking status update email sent to {recipient_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send booking status update email: {str(e)}")
        return False

def send_contact_form_notification(contact_message):
    """Send notification email when contact form is submitted."""
    try:
        subject = f'New Contact Form Submission - {contact_message.subject}'
        
        html_message = render_to_string('emails/contact_form_notification.html', {
            'message': contact_message,
        })
        
        plain_message = strip_tags(html_message)
        
        # Send to admin
        admin_emails = [admin[1] for admin in settings.ADMINS]
        if admin_emails:
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=admin_emails,
                html_message=html_message,
                fail_silently=False,
            )
        
        logger.info(f"Contact form notification sent for message from {contact_message.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send contact form notification: {str(e)}")
        return False


def send_welcome_email(user):
    """Send welcome email to newly registered user."""
    try:
        subject = 'Welcome to Zam-Travel! 🎉'
        
        # Create HTML email content
        html_message = render_to_string('emails/welcome_email.html', {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'email': user.email,
        })
        
        # Create plain text version
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Welcome email sent to {user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send welcome email to {user.email}: {str(e)}")
        return False


def send_account_verification_email(user, verification_link):
    """Send email verification link to user."""
    try:
        subject = 'Verify Your Zam-Travel Account'
        
        html_message = render_to_string('emails/account_verification.html', {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'verification_link': verification_link,
        })
        
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Verification email sent to {user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send verification email to {user.email}: {str(e)}")
        return False


def send_payment_confirmation_email(booking, payment_data):
    """Send payment confirmation email after successful payment."""
    try:
        subject = f'Payment Confirmed - Booking #{booking.booking_id}'
        
        # Determine recipient email
        recipient_email = booking.email if booking.email else (booking.user.email if booking.user else None)
        
        if not recipient_email:
            logger.error("No email address found for booking")
            return False
        
        # Prepare email context
        context = {
            'booking': booking,
            'customer_name': booking.customer_name,
            'transaction_id': payment_data.get('transaction_id'),
            'amount': payment_data.get('amount'),
            'currency': payment_data.get('currency', 'ZMW'),
            'payment_method': payment_data.get('payment_method_display', payment_data.get('payment_method')),
            'payment_date': payment_data.get('payment_date'),
            'booking_id': booking.booking_id,
            'booking_url': f"{settings.SITE_URL}/history/",
            'receipt_url': f"{settings.SITE_URL}/api/bookings/{booking.booking_id}/receipt/",
        }
        
        # Create HTML email content
        html_message = render_to_string('emails/payment_confirmation.html', context)
        
        # Create plain text version
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Payment confirmation email sent to {recipient_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send payment confirmation email: {str(e)}")
        return False


def send_payment_receipt_email(booking, payment_data):
    """Send detailed payment receipt email."""
    try:
        subject = f'Receipt for Booking #{booking.booking_id}'
        
        # Determine recipient email
        recipient_email = booking.email if booking.email else (booking.user.email if booking.user else None)
        
        if not recipient_email:
            logger.error("No email address found for booking")
            return False
        
        # Calculate amounts
        tour_total = float(booking.amount_per_person) * booking.number_of_people
        transport_cost = float(payment_data.get('transport_cost', 0))
        subtotal = tour_total + transport_cost
        tax_rate = 0  # Adjust if applicable
        tax_amount = subtotal * (tax_rate / 100) if tax_rate > 0 else 0
        total_amount = subtotal + tax_amount
        
        # Prepare email context
        context = {
            'booking': booking,
            'customer_name': booking.customer_name,
            'customer_email': recipient_email,
            'customer_phone': payment_data.get('phone', ''),
            'receipt_number': f"RCP{booking.booking_id}",
            'transaction_id': payment_data.get('transaction_id'),
            'booking_id': booking.booking_id,
            'payment_date': payment_data.get('payment_date'),
            'payment_method': payment_data.get('payment_method_display', payment_data.get('payment_method')),
            'tour_name': booking.tour,
            'travel_date': booking.travel_date,
            'number_of_people': booking.number_of_people,
            'amount_per_person': booking.amount_per_person,
            'tour_total': tour_total,
            'transport_type': booking.transport_type,
            'transport_per_person': transport_cost / booking.number_of_people if booking.number_of_people > 0 else 0,
            'transport_cost': transport_cost,
            'departure_location': booking.departure_location,
            'arrival_location': booking.arrival_location,
            'subtotal': subtotal,
            'tax_rate': tax_rate,
            'tax_amount': tax_amount if tax_amount > 0 else None,
            'total_amount': total_amount,
            'currency': payment_data.get('currency', 'ZMW'),
        }
        
        # Create HTML email content
        html_message = render_to_string('emails/payment_receipt.html', context)
        
        # Create plain text version
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Payment receipt email sent to {recipient_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send payment receipt email: {str(e)}")
        return False


def send_payment_failed_email(booking, payment_data, error_message):
    """Send email notification when payment fails."""
    try:
        subject = f'Payment Failed - Booking #{booking.booking_id}'
        
        # Determine recipient email
        recipient_email = booking.email if booking.email else (booking.user.email if booking.user else None)
        
        if not recipient_email:
            logger.error("No email address found for booking")
            return False
        
        # Simple HTML message for failed payment
        html_message = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="color: #dc3545;">Payment Failed</h2>
            <p>Dear {booking.customer_name},</p>
            <p>Unfortunately, your payment for booking #{booking.booking_id} could not be processed.</p>
            <p><strong>Error:</strong> {error_message}</p>
            <p>Please try again or contact our support team for assistance.</p>
            <p>Booking Details:</p>
            <ul>
                <li>Booking ID: {booking.booking_id}</li>
                <li>Tour: {booking.tour}</li>
                <li>Amount: {payment_data.get('currency', 'ZMW')} {payment_data.get('amount')}</li>
            </ul>
            <p>If you need help, please contact us:</p>
            <p>Phone: +260 123 456 789<br>
            Email: support@zamtravel.com</p>
            <p>Best regards,<br>ZamTravel Team</p>
        </body>
        </html>
        """
        
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Payment failed email sent to {recipient_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send payment failed email: {str(e)}")
        return False


def send_travel_reminder_email(booking, days_until_travel):
    """Send reminder email before travel date."""
    try:
        subject = f'Reminder: Your {booking.tour} Trip is in {days_until_travel} Days!'
        
        # Determine recipient email
        recipient_email = booking.email if booking.email else (booking.user.email if booking.user else None)
        
        if not recipient_email:
            logger.error("No email address found for booking")
            return False
        
        html_message = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="color: #4a6ee0;">Your Trip is Coming Up!</h2>
            <p>Dear {booking.customer_name},</p>
            <p>This is a friendly reminder that your trip to <strong>{booking.tour}</strong> is in <strong>{days_until_travel} days</strong>!</p>
            
            <div style="background-color: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0;">
                <h3 style="margin-top: 0;">Trip Details:</h3>
                <p><strong>Booking ID:</strong> {booking.booking_id}</p>
                <p><strong>Destination:</strong> {booking.tour}</p>
                <p><strong>Travel Date:</strong> {booking.travel_date}</p>
                <p><strong>Number of People:</strong> {booking.number_of_people}</p>
                <p><strong>Departure:</strong> {booking.departure_location}</p>
                <p><strong>Arrival:</strong> {booking.arrival_location}</p>
                <p><strong>Transport:</strong> {booking.transport_type}</p>
            </div>
            
            <h3>What to Bring:</h3>
            <ul>
                <li>Valid ID or Passport</li>
                <li>Booking confirmation (this email or booking ID)</li>
                <li>Comfortable clothing and walking shoes</li>
                <li>Sunscreen and hat</li>
                <li>Camera for amazing photos</li>
                <li>Any personal medications</li>
            </ul>
            
            <p>If you have any questions or need to make changes, please contact us immediately.</p>
            <p>Phone: +260 123 456 789<br>
            Email: support@zamtravel.com<br>
            WhatsApp: +260 987 654 321</p>
            
            <p>We look forward to seeing you soon!</p>
            <p>Safe travels,<br>ZamTravel Team</p>
        </body>
        </html>
        """
        
        plain_message = strip_tags(html_message)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Travel reminder email sent to {recipient_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send travel reminder email: {str(e)}")
        return False
