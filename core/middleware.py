import re
from django.shortcuts import redirect
from django.urls import resolve, reverse
from django.conf import settings

class RedirectMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        
    def __call__(self, request):
        response = self.get_response(request)
        
        # Skip for static/media files and API endpoints
        if any([
            request.path.startswith(settings.STATIC_URL),
            request.path.startswith(settings.MEDIA_URL),
            request.path.startswith('/api/'),
            request.path == '/favicon.ico'
        ]):
            return response
            
        # Handle .html extensions
        path = request.path_info
        
        # If the path ends with .html, try to resolve it without .html first
        if path.endswith('.html'):
            clean_path = path[:-5] if path != '/index.html' else '/'
            try:
                resolve(clean_path)
                return redirect(clean_path, permanent=True)
            except:
                pass
                
        # Handle clean URLs - try to find a matching .html file
        if not any([
            path == '/',
            path.endswith('/'),
            path.endswith(('.css', '.js', '.png', '.jpg', '.jpeg', '.gif', '.ico')),
            path.startswith(settings.ADMIN_URL) if hasattr(settings, 'ADMIN_URL') else False
        ]):
            try:
                resolve(path)
            except:
                # Try to find a matching .html file
                if not path.endswith('/'):
                    try:
                        resolve(f"{path}.html")
                        return redirect(f"{path}.html")
                    except:
                        pass
                        
        return response
