from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'users', views.UserViewSet)
router.register(r'destinations', views.DestinationViewSet)
router.register(r'bookings', views.BookingViewSet)
router.register(r'contact-messages', views.ContactMessageViewSet, basename='contactmessage')

# Auth endpoints
urlpatterns = [
    path('', include(router.urls)),
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),
    
    # JWT Token endpoint (custom)
    path('token/', views.custom_token_obtain, name='token_obtain_pair'),
    
    # Registration and authentication endpoints
    path('auth/register/', views.register_user, name='register'),
    path('auth/csrf/', views.get_csrf_token, name='get_csrf'),
    
    # Booking endpoints
    path('bookings/create/', views.create_booking, name='create_booking'),
    path('bookings/user/', views.get_user_bookings, name='get_user_bookings'),
    
    # Payment endpoints
    path('payments/process/', views.process_payment, name='process_payment'),
    path('payments/verify/', views.verify_payment, name='verify_payment'),
    path('payments/webhook/', views.payment_webhook, name='payment_webhook'),
    path('payments/methods/', views.get_payment_methods, name='get_payment_methods'),
    
    # Admin Dashboard endpoints
    path('admin/user-profile/', views.admin_user_profile, name='admin_user_profile'),
    path('admin/stats/', views.admin_dashboard_stats, name='admin_stats'),
    path('admin/recent-bookings/', views.admin_recent_bookings, name='admin_recent_bookings'),
    path('admin/recent-users/', views.admin_recent_users, name='admin_recent_users'),
    path('admin/all-bookings/', views.admin_all_bookings, name='admin_all_bookings'),
    path('admin/bookings/<int:booking_id>/status/', views.admin_update_booking_status, name='admin_update_booking_status'),
    path('admin/all-users/', views.admin_all_users, name='admin_all_users'),
    path('admin/all-messages/', views.admin_all_messages, name='admin_all_messages'),
]
