from django.shortcuts import render
from django.views.generic import TemplateView
from django.utils import timezone

class FrontendView(TemplateView):
    template_name = 'index.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add current time for cache busting
        context['current_time'] = timezone.now()
        return context
