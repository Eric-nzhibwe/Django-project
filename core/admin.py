from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, Destination, Booking, ContactMessage

class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('username', 'first_name', 'last_name', 'email')
    ordering = ('username',)
    filter_horizontal = ('groups', 'user_permissions',)
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Personal info'), {'fields': ('first_name', 'last_name', 'email', 'phone_number')}),
        (_('Permissions'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )

@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ['name', 'location', 'price_per_night', 'is_featured', 'created_at']
    list_filter = ['is_featured', 'created_at']
    search_fields = ['name', 'location', 'description']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['booking_id', 'customer_name', 'email', 'tour', 'travel_date', 'number_of_people', 'total_price', 'status', 'payment_status', 'created_at']
    list_filter = ['status', 'payment_method', 'payment_status', 'travel_date', 'created_at']
    search_fields = ['booking_id', 'customer_name', 'email', 'tour', 'transaction_id']
    readonly_fields = ['booking_id', 'created_at', 'updated_at']
    date_hierarchy = 'travel_date'
    
    fieldsets = (
        ('Customer Information', {
            'fields': ('user', 'customer_name', 'email')
        }),
        ('Tour Details', {
            'fields': ('tour', 'destination', 'travel_date', 'number_of_people', 'departure_location', 'arrival_location', 'transport_type')
        }),
        ('Pricing', {
            'fields': ('amount_per_person', 'transport_cost', 'total_price')
        }),
        ('Payment', {
            'fields': ('payment_method', 'payment_status', 'transaction_id')
        }),
        ('Booking Status', {
            'fields': ('booking_id', 'status', 'special_requests', 'created_at', 'updated_at')
        }),
        ('Legacy Fields', {
            'fields': ('check_in', 'check_out', 'number_of_guests'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_confirmed', 'mark_as_cancelled', 'mark_as_completed']
    
    def mark_as_confirmed(self, request, queryset):
        queryset.update(status='confirmed')
        self.message_user(request, f'{queryset.count()} bookings marked as confirmed.')
    mark_as_confirmed.short_description = 'Mark selected bookings as confirmed'
    
    def mark_as_cancelled(self, request, queryset):
        queryset.update(status='cancelled')
        self.message_user(request, f'{queryset.count()} bookings marked as cancelled.')
    mark_as_cancelled.short_description = 'Mark selected bookings as cancelled'
    
    def mark_as_completed(self, request, queryset):
        queryset.update(status='completed')
        self.message_user(request, f'{queryset.count()} bookings marked as completed.')
    mark_as_completed.short_description = 'Mark selected bookings as completed'

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ['subject', 'name', 'email', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['name', 'email', 'subject', 'message']
    readonly_fields = ['created_at']
    
    actions = ['mark_as_read', 'mark_as_unread']
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
        self.message_user(request, f'{queryset.count()} messages marked as read.')
    mark_as_read.short_description = 'Mark selected messages as read'
    
    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
        self.message_user(request, f'{queryset.count()} messages marked as unread.')
    mark_as_unread.short_description = 'Mark selected messages as unread'

# Register User model
admin.site.register(User, UserAdmin)