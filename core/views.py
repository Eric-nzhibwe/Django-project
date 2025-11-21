import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.views.generic import TemplateView, FormView, CreateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.conf import settings
from .models import Destination
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, authenticate
from django.contrib.auth.views import LoginView

from django.http import Http404, HttpResponseServerError, HttpResponseNotFound

def handler404(request, exception, template_name='404.html'):
    """Custom 404 error handler."""
    return HttpResponseNotFound(render(request, '404.html'))

def handler500(request):
    """Custom 500 error handler."""
    return HttpResponseServerError(render(request, '500.html'))
from django.conf import settings

class FrontendView(TemplateView):
    """Base view for serving frontend pages."""
    def get_template_names(self):
        # Skip template resolution for known static files and API endpoints
        if (self.request.path.startswith(settings.STATIC_URL) or 
            self.request.path.startswith(settings.MEDIA_URL) or
            self.request.path.startswith('/api/') or
            self.request.path == '/favicon.ico'):
            raise Http404("Not found")

        # If a concrete view sets template_name, respect it
        if getattr(self, 'template_name', None):
            return [self.template_name]

        # Get the page from URL parameters or path
        page = self.kwargs.get('page', '')
        if not page:
            # Try to get page from the path
            path = self.request.path.strip('/')
            if path.endswith('.html'):
                page = path[:-5]  # Remove .html
            else:
                page = path or 'index'  # Default to index if empty path

        # Handle special case for 'About us' (with space)
        if page == 'about':
            return ['About us.html']

        # Check if template exists
        template_name = f"{page}.html"
        template_path = os.path.join(settings.FRONTEND_DIR, template_name)
        
        if not os.path.exists(template_path):
            # Try with .html extension if not already present
            if not page.endswith('.html'):
                template_name = f"{page}.html"
                template_path = os.path.join(settings.FRONTEND_DIR, template_name)
                if not os.path.exists(template_path):
                    raise Http404(f"Template not found: {template_name}")
            else:
                raise Http404(f"Template not found: {template_name}")
                
        return [template_name]

# Individual page views for better URL pattern matching
class IndexView(FrontendView):
    template_name = 'index.html'

class AboutView(FrontendView):
    template_name = 'About us.html'

class AccommodationsView(FrontendView):
    template_name = 'accommodations.html'

class AuthView(TemplateView):
    """Handle authentication views (login/register)."""
    template_name = 'auth.html'
    
    def get(self, request, *args, **kwargs):
        # Allow both authenticated and non-authenticated users to view the auth page
        # The JavaScript will handle showing appropriate content based on auth status
        context = self.get_context_data(**kwargs)
        context['next'] = request.GET.get('next', '')
        return self.render_to_response(context)
        
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_login'] = True  # Default to login tab
        
        # Check if we should show the register form
        if 'register' in self.request.GET:
            context['is_login'] = False
            
        return context

class BookingView(FrontendView):
    template_name = 'booking.html'

class ContactView(FrontendView):
    template_name = 'contact.html'

class HistoryView(FrontendView):
    template_name = 'history.html'

class PrivacyView(FrontendView):
    template_name = 'privacy.html'

class ProfileView(LoginRequiredMixin, FrontendView):
    """User profile page that requires authentication."""
    template_name = 'profile.html'
    login_url = 'core:auth'
    redirect_field_name = 'next'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        if user.is_authenticated:
            context.update({
                'user_data': {
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'email': user.email,
                    'username': user.username,
                    'is_authenticated': True,
                    'profile': {
                        'phone_number': user.profile.phone_number if hasattr(user, 'profile') and hasattr(user.profile, 'phone_number') else '',
                        'bio': user.profile.bio if hasattr(user, 'profile') and hasattr(user.profile, 'bio') else '',
                        'date_of_birth': user.profile.date_of_birth.strftime('%Y-%m-%d') if hasattr(user, 'profile') and hasattr(user.profile, 'date_of_birth') and user.profile.date_of_birth else '',
                        'profile_picture': user.profile_picture.url if hasattr(user, 'profile_picture') and user.profile_picture else '/static/images/default-avatar.png'
                    }
                }
            })
        else:
            context['user_data'] = {'is_authenticated': False}
            
        return context

class TermsView(FrontendView):
    template_name = 'terms.html'
class TransportView(FrontendView):
    template_name = 'transport.html'

class SignUpView(FormView):
    form_class = UserCreationForm
    template_name = 'auth.html'
    success_url = reverse_lazy('home')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_login'] = False
        return context

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, 'Registration successful. You are now logged in.')
        return super().form_valid(form)
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['destinations'] = Destination.objects.all()
        return context
    
    def post(self, request, *args, **kwargs):
        if 'image' in request.FILES:
            fs = FileSystemStorage(location=settings.MEDIA_ROOT / 'test_uploads')
            filename = fs.save(image.name, image)
            messages.success(request, f'File {filename} uploaded successfully')

from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy

class CustomLoginView(LoginView):
    template_name = 'auth.html'
    success_url = reverse_lazy('core:profile')
    redirect_authenticated_user = True
    authentication_form = AuthenticationForm
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.get_form()
        return context

class TestUploadView(TemplateView):
    template_name = 'test_upload.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['destinations'] = Destination.objects.all()
        return context
    
    def post(self, request, *args, **kwargs):
        if 'image' in request.FILES:
            image = request.FILES['image']
            fs = FileSystemStorage(location=settings.MEDIA_ROOT / 'test_uploads')
            filename = fs.save(image.name, image)
            messages.success(request, f'File {filename} uploaded successfully')
        return redirect('test_upload')

class CreateDestinationView(CreateView):
    model = Destination
    fields = ['name', 'description', 'location', 'image', 'price_per_night', 'is_featured']
    template_name = 'add_destination.html'
    success_url = reverse_lazy('test_upload')
