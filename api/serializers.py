from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from core.models import Destination, Booking, ContactMessage

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'phone_number', 'is_staff', 'is_superuser']
        read_only_fields = ['id', 'is_staff', 'is_superuser']
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        min_length=8,
        error_messages={
            'min_length': 'Password must be at least 8 characters long.',
            'required': 'Password is required.'
        }
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        min_length=8,
        error_messages={
            'min_length': 'Password confirmation must be at least 8 characters long.',
            'required': 'Please confirm your password.'
        }
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'phone_number', 'password', 'password_confirm']
        extra_kwargs = {
            'username': {'required': True, 'min_length': 3},
            'email': {'required': True},
            'first_name': {'required': True},
            'last_name': {'required': True},
            'phone_number': {'required': True}
        }

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('A user with that username already exists.')
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('A user with that email already exists.')
        return value.lower()

    def validate_phone_number(self, value):
        # Basic phone number validation (adjust regex as needed)
        if not value or not value.strip():
            raise serializers.ValidationError('Phone number is required.')
        # Add more specific validation if needed
        return value.strip()

    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.'
            })
        return data

    def create(self, validated_data):
        # Remove password_confirm as it's not a User model field
        validated_data.pop('password_confirm', None)
        
        # Create and return the user
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            phone_number=validated_data.get('phone_number', '')
        )
        return user

class DestinationSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Destination
        fields = ['id', 'name', 'description', 'location', 'image', 'image_url', 
                 'price_per_night', 'is_featured', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at', 'image_url']
    
    def get_image_url(self, obj):
        if obj.image:
            return self.context['request'].build_absolute_uri(obj.image.url)
        return None

class BookingSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True, required=False, allow_null=True)
    destination = serializers.PrimaryKeyRelatedField(queryset=Destination.objects.all(), required=False, allow_null=True)
    destination_name = serializers.CharField(source='destination.name', read_only=True)
    nights = serializers.ReadOnlyField()
    
    class Meta:
        model = Booking
        fields = [
            'id', 'user', 'booking_id', 'customer_name', 'email', 
            'tour', 'destination', 'destination_name', 'travel_date',
            'number_of_people', 'transport_type', 'departure_location', 
            'arrival_location', 'amount_per_person', 'transport_cost', 
            'total_price', 'payment_method', 'payment_status', 'transaction_id',
            'status', 'special_requests', 'nights', 'created_at', 'updated_at',
            # Legacy fields
            'check_in', 'check_out', 'number_of_guests'
        ]
        read_only_fields = ['id', 'booking_id', 'created_at', 'updated_at', 'user', 'nights']
    
    def validate(self, data):
        """Validate booking data."""
        travel_date = data.get('travel_date')
        if travel_date and travel_date < timezone.now().date():
            raise serializers.ValidationError("Travel date cannot be in the past.")
        
        # Legacy validation
        check_in = data.get('check_in')
        check_out = data.get('check_out')
        
        if check_in and check_out:
            if check_in >= check_out:
                raise serializers.ValidationError("Check-out date must be after check-in date.")
            if check_in < timezone.now().date():
                raise serializers.ValidationError("Check-in date cannot be in the past.")
        
        number_of_people = data.get('number_of_people', 1)
        if number_of_people <= 0:
            raise serializers.ValidationError("Number of people must be at least 1.")
        
        return data

class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ['id', 'name', 'email', 'subject', 'message', 'is_read', 'created_at']
        read_only_fields = ['id', 'created_at', 'is_read']
