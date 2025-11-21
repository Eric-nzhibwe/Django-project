from rest_framework import viewsets, permissions, status, generics
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model, login, logout, authenticate
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import (
    UserSerializer, 
    DestinationSerializer, 
    BookingSerializer, 
    ContactMessageSerializer,
    RegisterSerializer
)
from core.models import Destination, Booking, ContactMessage
from core.email_utils import (
    send_booking_confirmation_email,
    send_booking_status_update_email,
    send_contact_form_notification
)
from core.availability import check_availability, get_available_dates

User = get_user_model()

@method_decorator(ensure_csrf_cookie, name='dispatch')
class UserViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    queryset = User.objects.all().order_by('-date_joined')
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """
        if self.action == 'create':
            return [permissions.AllowAny()]
        return [permission() for permission in self.permission_classes]

    def get_queryset(self):
        """
        Filter queryset based on the current user.
        Admins can see all users, regular users can only see themselves.
        """
        user = self.request.user
        if not user.is_authenticated:
            return User.objects.none()
        if user.is_staff:
            return User.objects.all()
        return User.objects.filter(id=user.id)


@api_view(['POST'])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def register_user(request):
    """
    Register a new user.
    """
    if request.method == 'POST':
        # Log incoming data for debugging
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Registration attempt with data: {request.data}")
        
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            
            # Send welcome email
            try:
                from core.email_utils import send_welcome_email
                send_welcome_email(user)
                logger.info(f"Welcome email sent to {user.email}")
            except Exception as e:
                logger.error(f"Failed to send welcome email: {str(e)}")
                # Don't fail registration if email fails
            
            # Log the user in after registration
            login(request, user)
            
            # Get the user data to return
            user_data = UserSerializer(user).data
            
            logger.info(f"User registered successfully: {user.username}")
            return Response({
                'success': 'User registered successfully',
                'user': user_data,
                'message': 'Welcome! Check your email for getting started tips.'
            }, status=status.HTTP_201_CREATED)
        
        # If the serializer is not valid, return the errors
        logger.error(f"Registration validation failed: {serializer.errors}")
        print(f"\n=== REGISTRATION VALIDATION ERRORS ===")
        print(f"Request data: {request.data}")
        print(f"Serializer errors: {serializer.errors}")
        print(f"=====================================\n")
        return Response({
            'error': 'Registration failed',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    return Response({
        'error': 'Only POST method is allowed'
    }, status=status.HTTP_405_METHOD_NOT_ALLOWED)


@api_view(['GET'])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def get_csrf_token(request):
    """
    Get CSRF token for the frontend.
    """
    return Response({'detail': 'CSRF cookie set'})


@api_view(['POST'])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def custom_token_obtain(request):
    """
    Custom token obtain view that handles login with username/password
    and returns JWT tokens.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    username = request.data.get('username')
    password = request.data.get('password')
    remember_me = request.data.get('remember_me', False)
    
    logger.info(f"Login attempt for username: {username}")
    logger.info(f"Request data: {request.data}")
    logger.info(f"Request headers: {dict(request.headers)}")
    
    if not username or not password:
        logger.warning("Missing username or password")
        return Response({
            'detail': 'Username and password are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Authenticate user
    user = authenticate(request, username=username, password=password)
    
    if user is None:
        logger.warning(f"Authentication failed for username: {username}")
        return Response({
            'detail': 'Invalid credentials'
        }, status=status.HTTP_401_UNAUTHORIZED)
    
    if not user.is_active:
        logger.warning(f"Inactive user attempted login: {username}")
        return Response({
            'detail': 'User account is disabled'
        }, status=status.HTTP_401_UNAUTHORIZED)
    
    # Log the user in (create session)
    login(request, user)
    
    # Generate JWT tokens
    refresh = RefreshToken.for_user(user)
    
    # Set session expiry based on remember_me
    if not remember_me:
        request.session.set_expiry(0)  # Session expires when browser closes
    
    logger.info(f"Login successful for user: {username}")
    
    return Response({
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': UserSerializer(user).data
    }, status=status.HTTP_200_OK)

class DestinationViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows destinations to be viewed or edited.
    """
    queryset = Destination.objects.all()
    serializer_class = DestinationSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_serializer_context(self):
        """
        Extra context provided to the serializer class.
        """
        return {'request': self.request}
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        """
        Returns a list of featured destinations.
        """
        featured_destinations = self.queryset.filter(is_featured=True)
        serializer = self.get_serializer(featured_destinations, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def availability(self, request, pk=None):
        """
        Check availability for a specific destination.
        """
        destination = self.get_object()
        check_in = request.query_params.get('check_in')
        check_out = request.query_params.get('check_out')
        
        if check_in and check_out:
            try:
                from datetime import datetime
                check_in_date = datetime.strptime(check_in, '%Y-%m-%d').date()
                check_out_date = datetime.strptime(check_out, '%Y-%m-%d').date()
                
                is_available = check_availability(destination, check_in_date, check_out_date)
                return Response({'available': is_available})
            except ValueError:
                return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)
        else:
            # Return available date ranges
            available_ranges = get_available_dates(destination)
            return Response({'available_ranges': available_ranges})

class BookingViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows bookings to be viewed or edited.
    """
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        """
        Filter bookings based on the current user.
        Admins can see all bookings, regular users can only see their own.
        """
        queryset = super().get_queryset()
        user = self.request.user
        
        if not user.is_authenticated:
            # For unauthenticated users, filter by email if provided
            email = self.request.query_params.get('email')
            if email:
                return queryset.filter(email=email)
            return Booking.objects.none()
        
        if user.is_staff:
            return queryset
        return queryset.filter(user=user) | queryset.filter(email=user.email)
    
    def perform_create(self, serializer):
        """
        Set the user to the current user when creating a booking.
        """
        # Set user if authenticated
        user = self.request.user if self.request.user.is_authenticated else None
        
        # Check availability if destination and dates provided
        destination = serializer.validated_data.get('destination')
        check_in = serializer.validated_data.get('check_in')
        check_out = serializer.validated_data.get('check_out')
        
        if destination and check_in and check_out:
            if not check_availability(destination, check_in, check_out):
                from rest_framework.exceptions import ValidationError
                raise ValidationError("The selected dates are not available for this destination.")
        
        booking = serializer.save(user=user)
        
        # Send confirmation email
        try:
            send_booking_confirmation_email(booking)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to send booking confirmation email: {e}")
    
    def perform_update(self, serializer):
        """
        Send email notification when booking status changes.
        """
        old_status = self.get_object().status
        booking = serializer.save()
        
        # Send email if status changed
        if old_status != booking.status:
            try:
                send_booking_status_update_email(booking)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to send status update email: {e}")

class ContactMessageViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows contact messages to be viewed or created.
    """
    queryset = ContactMessage.objects.all()
    serializer_class = ContactMessageSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_permissions(self):
        """
        Only allow authenticated users to see the list of messages.
        Anyone can create a message (contact form).
        """
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = []
        return [permission() for permission in permission_classes]
    
    def create(self, request, *args, **kwargs):
        """
        Override create to allow unauthenticated users to submit contact forms.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        contact_message = serializer.save()
        
        # Send notification email to admin
        send_contact_form_notification(contact_message)
        
        headers = self.get_success_headers(serializer.data)
        return Response(
            serializer.data, 
            status=status.HTTP_201_CREATED, 
            headers=headers
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def create_booking(request):
    """
    Create a new booking from the frontend booking form.
    Allows both authenticated and guest bookings.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    logger.info(f"Booking creation attempt with data: {request.data}")
    
    # Extract data from request
    data = request.data.copy()
    
    # Set user if authenticated
    if request.user.is_authenticated:
        data['user'] = request.user.id
    
    serializer = BookingSerializer(data=data)
    
    if serializer.is_valid():
        # Set user if authenticated
        user = request.user if request.user.is_authenticated else None
        booking = serializer.save(user=user)
        
        logger.info(f"Booking created successfully: {booking.booking_id}")
        
        # Send confirmation email
        try:
            send_booking_confirmation_email(booking)
        except Exception as e:
            logger.error(f"Failed to send confirmation email: {e}")
        
        return Response({
            'success': True,
            'message': 'Booking created successfully',
            'booking': BookingSerializer(booking).data
        }, status=status.HTTP_201_CREATED)
    
    logger.error(f"Booking validation failed: {serializer.errors}")
    return Response({
        'success': False,
        'message': 'Booking creation failed',
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_user_bookings(request):
    """
    Get bookings for the current user or by email.
    """
    if request.user.is_authenticated:
        bookings = Booking.objects.filter(user=request.user) | Booking.objects.filter(email=request.user.email)
    else:
        email = request.query_params.get('email')
        if not email:
            return Response({
                'success': False,
                'message': 'Email parameter required for guest bookings'
            }, status=status.HTTP_400_BAD_REQUEST)
        bookings = Booking.objects.filter(email=email)
    
    bookings = bookings.order_by('-created_at')
    serializer = BookingSerializer(bookings, many=True)
    
    return Response({
        'success': True,
        'bookings': serializer.data
    }, status=status.HTTP_200_OK)


# Admin Dashboard Views
@api_view(['GET'])
@permission_classes([permissions.IsAdminUser])
def admin_dashboard_stats(request):
    """
    Get dashboard statistics for admin panel.
    """
    from django.db.models import Count, Sum
    from datetime import datetime, timedelta
    
    # Get date range for recent stats (last 30 days)
    thirty_days_ago = datetime.now() - timedelta(days=30)
    
    # Total counts
    total_bookings = Booking.objects.count()
    total_users = User.objects.count()
    total_destinations = Destination.objects.count()
    total_messages = ContactMessage.objects.count()
    
    # Recent stats
    recent_bookings = Booking.objects.filter(created_at__gte=thirty_days_ago).count()
    recent_users = User.objects.filter(date_joined__gte=thirty_days_ago).count()
    
    # Booking status breakdown
    booking_status = Booking.objects.values('status').annotate(count=Count('id'))
    
    # Revenue calculation
    total_revenue = Booking.objects.filter(status='confirmed').aggregate(
        total=Sum('total_price')
    )['total'] or 0
    
    # Active tours (destinations)
    active_tours = Destination.objects.filter(is_featured=True).count()
    
    return Response({
        'success': True,
        'total_bookings': total_bookings,
        'total_users': total_users,
        'total_destinations': total_destinations,
        'total_messages': total_messages,
        'total_revenue': float(total_revenue),
        'active_tours': active_tours,
        'recent_bookings': recent_bookings,
        'recent_users': recent_users,
        'booking_status': list(booking_status),
    })


@api_view(['GET'])
@api_view(['GET'])
@permission_classes([permissions.IsAdminUser])
def admin_recent_bookings(request):
    """
    Get recent bookings for admin panel.
    """
    try:
        limit = int(request.query_params.get('limit', 10))
        bookings = Booking.objects.all().order_by('-created_at')[:limit]
        serializer = BookingSerializer(bookings, many=True, context={'request': request})
        
        return Response({
            'success': True,
            'bookings': serializer.data
        })
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error in admin_recent_bookings: {str(e)}")
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.IsAdminUser])
def admin_all_bookings(request):
    """
    Get all bookings with filtering and pagination.
    """
    bookings = Booking.objects.all().order_by('-created_at')
    
    # Filter by status if provided
    status_filter = request.query_params.get('status')
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    
    serializer = BookingSerializer(bookings, many=True)
    
    return Response({
        'success': True,
        'bookings': serializer.data
    })


@api_view(['PUT'])
@permission_classes([permissions.IsAdminUser])
def admin_update_booking_status(request, booking_id):
    """
    Update booking status.
    """
    try:
        booking = get_object_or_404(Booking, booking_id=booking_id)
        new_status = request.data.get('status')
        
        if not new_status:
            return Response({
                'success': False,
                'message': 'Status is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        old_status = booking.status
        booking.status = new_status
        booking.save()
        
        # Send status update email
        try:
            send_booking_status_update_email(booking, old_status, new_status)
        except Exception as e:
            logger.error(f"Failed to send status update email: {e}")
        
        return Response({
            'success': True,
            'message': 'Booking status updated successfully',
            'booking': BookingSerializer(booking).data
        })
    except Exception as e:
        return Response({
            'success': False,
            'message': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([permissions.IsAdminUser])
def admin_all_users(request):
    """
    Get all users for admin panel.
    """
    users = User.objects.all().order_by('-date_joined')
    serializer = UserSerializer(users, many=True)
    
    return Response({
        'success': True,
        'users': serializer.data
    })


@api_view(['GET'])
@permission_classes([permissions.IsAdminUser])
def admin_recent_users(request):
    """
    Get recent users for admin panel.
    """
    try:
        limit = int(request.query_params.get('limit', 5))
        users = User.objects.all().order_by('-date_joined')[:limit]
        serializer = UserSerializer(users, many=True)
        
        return Response(serializer.data)
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error in admin_recent_users: {str(e)}")
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.IsAdminUser])
def admin_all_messages(request):
    """
    Get all contact messages for admin panel.
    """
    messages = ContactMessage.objects.all().order_by('-created_at')
    
    messages_data = [{
        'id': msg.id,
        'name': msg.name,
        'email': msg.email,
        'subject': msg.subject,
        'message': msg.message,
        'created_at': msg.created_at,
        'is_read': msg.is_read if hasattr(msg, 'is_read') else False
    } for msg in messages]
    
    return Response({
        'success': True,
        'messages': messages_data
    })


@api_view(['GET'])
@permission_classes([permissions.IsAdminUser])
def admin_user_profile(request):
    """
    Get current admin user profile information.
    """
    user = request.user
    user_data = UserSerializer(user).data
    
    return Response({
        'success': True,
        'user': user_data
    })


# Payment Processing Views
from core.payment_utils import get_payment_processor
from core.email_utils import send_payment_confirmation_email, send_payment_receipt_email, send_payment_failed_email
from datetime import datetime

@api_view(['POST'])
@permission_classes([AllowAny])
def process_payment(request):
    """
    Process payment for a booking.
    Supports: Card, Mobile Money, Bank Transfer
    """
    try:
        data = request.data
        booking_id = data.get('booking_id')
        payment_method = data.get('payment_method')
        amount = data.get('amount')
        currency = data.get('currency', 'ZMW')
        
        # Validate required fields
        if not all([booking_id, payment_method, amount]):
            return Response({
                'success': False,
                'message': 'Missing required fields'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get booking
        try:
            booking = Booking.objects.get(booking_id=booking_id)
        except Booking.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Booking not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Prepare payment data
        payment_data = {
            'booking_id': booking_id,
            'amount': amount,
            'currency': currency,
            'payment_method': payment_method,
            'name': booking.customer_name,
            'email': booking.email,
            'phone': data.get('phone', ''),
            'redirect_url': data.get('redirect_url', ''),
            # Additional payment method specific data
            'card_token': data.get('card_token'),
            'provider': data.get('provider'),  # For mobile money
            'bank': data.get('bank'),  # For bank transfer
        }
        
        # Process payment
        processor = get_payment_processor()
        result = processor.process(payment_data)
        
        if result.get('success'):
            # Update booking status
            booking.status = 'confirmed' if result.get('status') == 'success' else 'pending'
            booking.payment_status = result.get('status', 'pending')
            booking.transaction_id = result.get('transaction_id')
            booking.save()
            
            # Prepare payment info for emails
            payment_info = {
                'transaction_id': result.get('transaction_id'),
                'amount': amount,
                'currency': currency,
                'payment_method': payment_method,
                'payment_method_display': result.get('payment_method', payment_method).replace('_', ' ').title(),
                'payment_date': datetime.now().strftime('%B %d, %Y at %I:%M %p'),
                'transport_cost': data.get('transport_cost', 0),
                'phone': data.get('phone', ''),
            }
            
            # Send confirmation emails
            try:
                send_payment_confirmation_email(booking, payment_info)
                send_payment_receipt_email(booking, payment_info)
                send_booking_confirmation_email(booking)
            except Exception as e:
                logger.error(f"Failed to send payment emails: {str(e)}")
            
            return Response({
                'success': True,
                'message': 'Payment processed successfully',
                'transaction_id': result.get('transaction_id'),
                'status': result.get('status'),
                'payment_link': result.get('payment_link'),  # For redirect payments
                'instructions': result.get('instructions'),  # For bank transfers
                'booking': BookingSerializer(booking).data
            }, status=status.HTTP_200_OK)
        else:
            # Payment failed
            error_message = result.get('error', 'Payment processing failed')
            
            # Send failure email
            try:
                send_payment_failed_email(booking, payment_info, error_message)
            except Exception as e:
                logger.error(f"Failed to send payment failed email: {str(e)}")
            
            return Response({
                'success': False,
                'message': error_message
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"Payment processing error: {str(e)}")
        return Response({
            'success': False,
            'message': f'Payment error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_payment(request):
    """
    Verify payment status with payment gateway.
    Used for async payments (mobile money, bank transfer)
    """
    try:
        transaction_id = request.data.get('transaction_id')
        payment_method = request.data.get('payment_method')
        
        if not transaction_id:
            return Response({
                'success': False,
                'message': 'Transaction ID required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Verify with payment gateway
        processor = get_payment_processor()
        result = processor.verify_payment(transaction_id, payment_method)
        
        if result.get('verified'):
            # Update booking status
            try:
                booking = Booking.objects.get(transaction_id=transaction_id)
                booking.status = 'confirmed'
                booking.payment_status = 'success'
                booking.save()
                
                return Response({
                    'success': True,
                    'message': 'Payment verified',
                    'status': result.get('status'),
                    'booking': BookingSerializer(booking).data
                })
            except Booking.DoesNotExist:
                return Response({
                    'success': False,
                    'message': 'Booking not found'
                }, status=status.HTTP_404_NOT_FOUND)
        else:
            return Response({
                'success': False,
                'message': 'Payment verification failed'
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"Payment verification error: {str(e)}")
        return Response({
            'success': False,
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def payment_webhook(request):
    """
    Webhook endpoint for payment gateway callbacks.
    Handles async payment notifications from Stripe, Flutterwave, etc.
    """
    try:
        # Get payment gateway signature for verification
        signature = request.headers.get('X-Payment-Signature')
        
        # Verify webhook signature (implement based on your gateway)
        # if not verify_webhook_signature(request.body, signature):
        #     return Response({'success': False}, status=status.HTTP_401_UNAUTHORIZED)
        
        data = request.data
        event_type = data.get('event')
        transaction_id = data.get('transaction_id')
        
        if event_type == 'payment.success':
            # Update booking
            try:
                booking = Booking.objects.get(transaction_id=transaction_id)
                booking.status = 'confirmed'
                booking.payment_status = 'success'
                booking.save()
                
                # Send confirmation emails
                payment_info = {
                    'transaction_id': transaction_id,
                    'amount': data.get('amount'),
                    'currency': data.get('currency', 'ZMW'),
                    'payment_method': data.get('payment_method'),
                    'payment_method_display': data.get('payment_method', '').replace('_', ' ').title(),
                    'payment_date': datetime.now().strftime('%B %d, %Y at %I:%M %p'),
                }
                
                send_payment_confirmation_email(booking, payment_info)
                send_payment_receipt_email(booking, payment_info)
                
            except Booking.DoesNotExist:
                logger.error(f"Booking not found for transaction: {transaction_id}")
        
        elif event_type == 'payment.failed':
            try:
                booking = Booking.objects.get(transaction_id=transaction_id)
                booking.payment_status = 'failed'
                booking.save()
                
                payment_info = {
                    'amount': data.get('amount'),
                    'currency': data.get('currency', 'ZMW'),
                }
                send_payment_failed_email(booking, payment_info, data.get('error', 'Payment failed'))
                
            except Booking.DoesNotExist:
                logger.error(f"Booking not found for transaction: {transaction_id}")
        
        return Response({'success': True}, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Webhook error: {str(e)}")
        return Response({'success': False}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_payment_methods(request):
    """
    Get available payment methods and their details.
    """
    payment_methods = {
        'card': {
            'name': 'Credit/Debit Card',
            'description': 'Pay with Visa, Mastercard, or other cards',
            'icon': 'credit-card',
            'providers': ['Visa', 'Mastercard', 'American Express'],
            'processing_time': 'Instant',
            'fees': '2.9% + K1.50'
        },
        'mobile_money': {
            'name': 'Mobile Money',
            'description': 'Pay with your mobile money account',
            'icon': 'mobile-alt',
            'providers': [
                {'id': 'mtn', 'name': 'MTN Mobile Money'},
                {'id': 'airtel', 'name': 'Airtel Money'},
                {'id': 'zamtel', 'name': 'Zamtel Kwacha'}
            ],
            'processing_time': '1-5 minutes',
            'fees': 'No additional fees'
        },
        'bank_transfer': {
            'name': 'Bank Transfer',
            'description': 'Transfer directly from your bank account',
            'icon': 'university',
            'providers': [
                {'id': 'zanaco', 'name': 'Zanaco'},
                {'id': 'fnb', 'name': 'First National Bank'},
                {'id': 'stanbic', 'name': 'Stanbic Bank'},
                {'id': 'standard_chartered', 'name': 'Standard Chartered'}
            ],
            'processing_time': '1-3 business days',
            'fees': 'Bank charges may apply'
        }
    }
    
    return Response({
        'success': True,
        'payment_methods': payment_methods
    })
