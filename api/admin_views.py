from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, login
import json

# Admin credentials (in production, use environment variables or database)
ADMIN_CREDENTIALS = {
    'username': 'admin',
    'password': 'ericnzhibwe@12'  # In production, use environment variables
}

@csrf_exempt
@require_http_methods(["POST"])
def admin_login(request):
    try:
        # Parse JSON data from request body
        data = json.loads(request.body)
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        # Check credentials (in production, use proper authentication)
        if username == ADMIN_CREDENTIALS['username'] and password == ADMIN_CREDENTIALS['password']:
            # In a real app, you would create a session or JWT token here
            return JsonResponse({
                'success': True,
                'message': 'Login successful',
                'user': {
                    'username': username,
                    'is_admin': True
                }
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Invalid username or password'
            }, status=400)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid JSON data'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)
