from django.urls import path, include, re_path
from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.conf.urls.static import static
from django.conf import settings
from . import views, auth_views

app_name = 'core'

# Main URL patterns
urlpatterns = [
    # Home page
    path('', views.IndexView.as_view(), name='index'),
    
    # Main pages
    path('about/', views.AboutView.as_view(), name='about'),
    path('accommodations/', views.AccommodationsView.as_view(), name='accommodations'),
    path('booking/', views.BookingView.as_view(), name='booking'),
    path('contact/', views.ContactView.as_view(), name='contact'),
    path('history/', views.HistoryView.as_view(), name='history'),
    path('privacy/', views.PrivacyView.as_view(), name='privacy'),
    path('terms/', views.TermsView.as_view(), name='terms'),
    path('transport/', views.TransportView.as_view(), name='transport'),
    
    # Authentication
    path('auth/', views.AuthView.as_view(), name='auth'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    
    # API endpoints
    path('api/', include([
        path('login/', auth_views.login_view, name='login'),
        path('register/', auth_views.register_view, name='register'),
        path('logout/', auth_views.logout_view, name='logout'),
        path('user-status/', auth_views.user_status, name='user_status'),
        path('update-profile/', auth_views.update_profile, name='update_profile'),
    ])),
    
    # File uploads
    path('test-upload/', views.TestUploadView.as_view(), name='test_upload'),
    path('add-destination/', views.CreateDestinationView.as_view(), name='add_destination'),
    
    # Legacy redirects (for backward compatibility)
    path('core/auth.html', views.AuthView.as_view(), name='auth_legacy'),
    path('history.html', views.HistoryView.as_view(), name='history_html'),
    path('profile.html', views.ProfileView.as_view(), name='profile_html'),
    path('transport.html', views.TransportView.as_view(), name='transport_html'),
    
    # Redirect .html URLs without trailing slash to with .html
    re_path(r'^(?P<page>about|auth|accommodations|booking|contact|history|profile|transport)\/?$', 
        lambda request, page: redirect(f'/{page}.html', permanent=True)),
    path('history.html/', lambda request: redirect('/history/', permanent=True), name='history_redirect'),
    path('privacy.html/', lambda request: redirect('/privacy/', permanent=True), name='privacy_redirect'),
    path('profile.html/', lambda request: redirect('/profile/', permanent=True), name='profile_redirect'),
    path('terms.html/', lambda request: redirect('/terms/', permanent=True), name='terms_redirect'),
    path('transport.html/', lambda request: redirect('/transport/', permanent=True), name='transport_redirect'),
    
]

# Development debug toolbar
if settings.DEBUG:
    import debug_toolbar
    urlpatterns = [
        path('__debug__/', include(debug_toolbar.urls)),
    ] + urlpatterns

    # Serve media files in development
    from django.conf.urls.static import static
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Handle 404 and 500 errors
handler404 = 'core.views.handler404'
handler500 = 'core.views.handler500'
