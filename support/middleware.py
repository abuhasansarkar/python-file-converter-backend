"""
Security middleware for the application
"""
import logging
import time
from collections import defaultdict
from django.http import JsonResponse
from django.conf import settings
from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache
from support.models import SecurityLog
from support.utils import get_client_ip, get_user_agent

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Middleware to add security headers to all responses
    """
    
    def process_response(self, request, response):
        # HTTPS enforcement
        if not settings.DEBUG:
            response['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        # Content security policy
        response['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' https:; "
            "connect-src 'self' https:; "
            "frame-ancestors 'none';"
        )
        
        # Other security headers
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        return response


class RateLimitMiddleware(MiddlewareMixin):
    """
    Rate limiting middleware to prevent abuse
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        super().__init__(get_response)
    
    def process_request(self, request):
        # Skip rate limiting for static files and admin
        if request.path.startswith(('/static/', '/admin/', '/media/')):
            return None
        
        client_ip = get_client_ip(request)
        user_agent = get_user_agent(request)
        
        # Rate limits (requests per minute)
        limits = {
            'api': 100,  # API endpoints
            'auth': 10,  # Authentication endpoints
            'upload': 20,  # File upload endpoints
            'default': 60  # Default for other endpoints
        }
        
        # Determine rate limit based on path
        if '/api/auth/' in request.path:
            limit_key = 'auth'
            max_requests = limits['auth']
        elif '/api/conversions/convert/' in request.path:
            limit_key = 'upload'
            max_requests = limits['upload']
        elif request.path.startswith('/api/'):
            limit_key = 'api'
            max_requests = limits['api']
        else:
            limit_key = 'default'
            max_requests = limits['default']
        
        # Create cache key
        cache_key = f'rate_limit:{limit_key}:{client_ip}'
        
        # Get current request count
        current_requests = cache.get(cache_key, 0)
        
        if current_requests >= max_requests:
            # Log rate limit violation
            try:
                SecurityLog.objects.create(
                    event_type='rate_limit_exceeded',
                    description=f'Rate limit exceeded for {limit_key}: {current_requests}/{max_requests}',
                    ip_address=client_ip,
                    user_agent=user_agent,
                    request_path=request.path,
                    metadata={
                        'limit_type': limit_key,
                        'requests': current_requests,
                        'max_requests': max_requests,
                        'method': request.method
                    }
                )
            except Exception as e:
                logger.error(f"Failed to log rate limit violation: {e}")
            
            return JsonResponse({
                'error': 'Rate limit exceeded',
                'message': f'Too many requests. Limit: {max_requests} per minute.',
                'retry_after': 60
            }, status=429)
        
        # Increment request count
        cache.set(cache_key, current_requests + 1, 60)  # Expire after 1 minute
        
        return None


class SecurityLoggingMiddleware(MiddlewareMixin):
    """
    Middleware to log security-related events
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        super().__init__(get_response)
    
    def process_request(self, request):
        # Log suspicious activities
        client_ip = get_client_ip(request)
        user_agent = get_user_agent(request)
        
        # Check for suspicious patterns
        suspicious_patterns = [
            '/admin/',
            '/.env',
            '/wp-admin/',
            '/phpmyadmin/',
            '/xmlrpc.php',
            '/wp-login.php',
            '../',
            'eval(',
            'javascript:',
            '<script',
            'union select',
            'or 1=1',
            'and 1=1'
        ]
        
        path_and_query = request.get_full_path().lower()
        
        for pattern in suspicious_patterns:
            if pattern in path_and_query:
                try:
                    SecurityLog.objects.create(
                        user=request.user if request.user.is_authenticated else None,
                        event_type='suspicious_request',
                        description=f'Suspicious pattern detected: {pattern}',
                        ip_address=client_ip,
                        user_agent=user_agent,
                        request_path=request.path,
                        metadata={
                            'pattern': pattern,
                            'full_path': request.get_full_path(),
                            'method': request.method,
                            'referer': request.META.get('HTTP_REFERER', ''),
                        }
                    )
                except Exception as e:
                    logger.error(f"Failed to log suspicious request: {e}")
                break
        
        return None
    
    def process_response(self, request, response):
        # Log authentication failures
        if response.status_code == 401:
            try:
                SecurityLog.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    event_type='authentication_failed',
                    description='Authentication failed',
                    ip_address=get_client_ip(request),
                    user_agent=get_user_agent(request),
                    request_path=request.path,
                    metadata={
                        'status_code': response.status_code,
                        'method': request.method,
                    }
                )
            except Exception as e:
                logger.error(f"Failed to log authentication failure: {e}")
        
        return response


class HTTPSRedirectMiddleware(MiddlewareMixin):
    """
    Middleware to enforce HTTPS in production
    """
    
    def process_request(self, request):
        if not settings.DEBUG and not request.is_secure():
            # Allow certain paths to be accessed over HTTP (e.g., health checks)
            allowed_http_paths = getattr(settings, 'ALLOWED_HTTP_PATHS', ['/health/', '/status/'])
            
            if not any(request.path.startswith(path) for path in allowed_http_paths):
                # Redirect to HTTPS
                secure_url = request.build_absolute_uri().replace('http://', 'https://')
                return JsonResponse({
                    'error': 'HTTPS required',
                    'message': 'This API requires HTTPS connection',
                    'secure_url': secure_url
                }, status=426)  # 426 Upgrade Required
        
        return None


class CORSMiddleware(MiddlewareMixin):
    """
    Custom CORS middleware with security controls
    """
    
    def process_response(self, request, response):
        # Get allowed origins from settings
        allowed_origins = getattr(settings, 'CORS_ALLOWED_ORIGINS', [])
        
        # Get origin from request
        origin = request.META.get('HTTP_ORIGIN')
        
        if origin and origin in allowed_origins:
            response['Access-Control-Allow-Origin'] = origin
        elif settings.DEBUG:
            # Allow all origins in debug mode
            response['Access-Control-Allow-Origin'] = '*'
        
        # Other CORS headers
        response['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
        response['Access-Control-Allow-Headers'] = (
            'Accept, Accept-Language, Authorization, Content-Type, '
            'X-Requested-With, X-CSRFToken'
        )
        response['Access-Control-Allow-Credentials'] = 'true'
        response['Access-Control-Max-Age'] = '86400'  # 24 hours
        
        return response
    
    def process_request(self, request):
        if request.method == 'OPTIONS':
            response = JsonResponse({'status': 'ok'})
            return self.process_response(request, response)
        return None
