"""
URL configuration for backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function:  from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include, re_path
import os
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView, RedirectView
from django.contrib.staticfiles.views import serve
from django.views.decorators.cache import never_cache
from django.contrib.auth.views import (
    LoginView, LogoutView, 
    PasswordResetView, PasswordResetDoneView,
    PasswordResetConfirmView, PasswordResetCompleteView
)
from django.contrib.auth import views as auth_views
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView
)
from django.contrib.staticfiles.storage import staticfiles_storage
from django.http import Http404, HttpResponse
from django.views.generic.base import RedirectView
from django.urls import reverse_lazy

# Import core views
from core.views import IndexView, SignUpView, CustomLoginView

# Favicon view
def favicon_view(request):
    favicon_path = os.path.join(settings.STATIC_ROOT, 'favicon.ico')
    try:
        with open(favicon_path, 'rb') as f:
            return HttpResponse(f.read(), content_type='image/x-icon')
    except (FileNotFoundError, IOError):
        raise Http404("Favicon not found")

urlpatterns = [
    # Admin URLs
    path('admin-login/', TemplateView.as_view(template_name='admin_login.html'), name='admin_login'),
    path('admin/dashboard/', TemplateView.as_view(template_name='admin_dashboard.html'), name='admin_dashboard'),
    
    # API Authentication - using custom token view
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    
    # AI Assistant API
    path('api/ai/', include('ai_assistant.urls')),
    
    # API URLs
    path('api/', include('api.urls')),
    
    # Admin site
    path('admin/', admin.site.urls),
    
    # Favicon
    path('favicon.ico', favicon_view, name='favicon'),
    
    # Redirects for old allauth URLs (for backward compatibility)
    path('accounts/login/', RedirectView.as_view(url='/auth/', permanent=True), name='old_account_login'),
    path('accounts/logout/', RedirectView.as_view(url='/auth/', permanent=True), name='old_account_logout'),
    path('accounts/signup/', RedirectView.as_view(url='/auth/', permanent=True), name='old_account_signup'),
    
    # Core app URLs (includes custom authentication and all frontend pages)
    # This must be last to catch all remaining URLs
    path('', include('core.urls')),
]

# Add static and media files in development
if settings.DEBUG:
    # Debug logging
    import logging
    logger = logging.getLogger(__name__)
    
    logger.debug(f"MEDIA_URL: {settings.MEDIA_URL}")
    logger.debug(f"MEDIA_ROOT: {settings.MEDIA_ROOT}")
    logger.debug(f"STATIC_URL: {settings.STATIC_URL}")
    logger.debug(f"STATIC_ROOT: {settings.STATIC_ROOT}")
    
    # Debug toolbar
    try:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns
    except ImportError:
        pass
    
    # Create media directory if it doesn't exist
    if not os.path.exists(settings.MEDIA_ROOT):
        os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
        logger.info(f"Created media directory at {settings.MEDIA_ROOT}")
    
    # Add static and media file serving
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    
    # Serve static files with never_cache to prevent caching issues during development
    urlpatterns += [
        path('static/<path:path>', never_cache(serve), {'document_root': settings.STATIC_ROOT}),
    ]
    
    # Serve static files from STATICFILES_DIRS
    for static_dir in settings.STATICFILES_DIRS:
        urlpatterns += static(
            settings.STATIC_URL,
            document_root=static_dir
        )
    
    logger.info("Serving media files from: %s" % settings.MEDIA_ROOT)
    logger.info("Serving static files from: %s" % settings.STATIC_ROOT)
