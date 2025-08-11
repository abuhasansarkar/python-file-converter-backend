"""
Django management command to test all API endpoints
"""
import os
import sys
import django
from django.core.management.base import BaseCommand
from django.test import Client
from django.contrib.auth import get_user_model
from django.urls import reverse
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend_project.settings')
django.setup()

User = get_user_model()

class APITester:
    def __init__(self):
        self.client = Client()
        self.auth_token = None
        self.test_user = None
        
    def setup_auth(self):
        """Create test user and get auth token"""
        try:
            # Create test user
            self.test_user = User.objects.create_user(
                email="apittest@example.com",
                password="TestPassword123!",
                full_name="API Test User"
            )
            
            # Login to get token
            response = self.client.post('/api/login/', {
                'email': 'apittest@example.com',
                'password': 'TestPassword123!'
            }, content_type='application/json')
            
            if response.status_code == 200:
                data = response.json()
                if 'tokens' in data:
                    self.auth_token = data['tokens']['access']
                    print(f"✅ Auth token obtained")
                    return True
                    
        except Exception as e:
            print(f"❌ Auth setup failed: {e}")
            
        return False
    
    def test_endpoint(self, method, path, data=None, auth=False):
        """Test a single endpoint"""
        try:
            headers = {}
            if auth and self.auth_token:
                headers['HTTP_AUTHORIZATION'] = f'Bearer {self.auth_token}'
            
            if method == 'GET':
                response = self.client.get(path, **headers)
            elif method == 'POST':
                response = self.client.post(path, data, content_type='application/json', **headers)
            elif method == 'PUT':
                response = self.client.put(path, data, content_type='application/json', **headers)
            elif method == 'PATCH':
                response = self.client.patch(path, data, content_type='application/json', **headers)
            elif method == 'DELETE':
                response = self.client.delete(path, **headers)
            
            status = response.status_code
            
            # Determine status message
            if status < 400:
                status_msg = f"✅ {status}"
            elif status == 401:
                status_msg = f"🔒 {status} (Auth Required)"
            elif status == 403:
                status_msg = f"🚫 {status} (Forbidden)"
            elif status == 404:
                status_msg = f"❓ {status} (Not Found)"
            elif status == 405:
                status_msg = f"🚫 {status} (Method Not Allowed)"
            else:
                status_msg = f"❌ {status}"
            
            print(f"{status_msg} {method} {path}")
            
            return {
                'method': method,
                'path': path,
                'status': status,
                'success': status < 400
            }
            
        except Exception as e:
            print(f"❌ ERROR {method} {path}: {e}")
            return {
                'method': method,
                'path': path,
                'status': 'ERROR',
                'success': False
            }
    
    def run_all_tests(self):
        """Run comprehensive API tests"""
        print("🚀 Comprehensive API Endpoint Testing")
        print("=" * 60)
        
        results = {'total': 0, 'success': 0, 'failed': 0}
        
        # Setup authentication
        if not self.setup_auth():
            print("❌ Could not setup authentication, some tests will fail")
        
        # Test public endpoints
        print("\n📂 Testing Public Endpoints:")
        print("-" * 40)
        
        public_tests = [
            ('GET', '/admin/'),
            ('GET', '/api/docs/'),
            ('GET', '/api/redoc/'),
            ('GET', '/api/plans/'),
            ('POST', '/api/register/', {
                'email': 'newtest@example.com',
                'password': 'TestPassword123!',
                'full_name': 'New Test User'
            }),
            ('GET', '/api/support/status/'),
            ('GET', '/api/support/faqs/'),
        ]
        
        for test in public_tests:
            result = self.test_endpoint(*test)
            results['total'] += 1
            if result['success']:
                results['success'] += 1
            else:
                results['failed'] += 1
        
        # Test authenticated endpoints
        print("\n🔐 Testing Authenticated Endpoints:")
        print("-" * 40)
        
        auth_tests = [
            ('GET', '/api/user/', None, True),
            ('PUT', '/api/user/', {'full_name': 'Updated User'}, True),
            ('GET', '/api/files/', None, True),
            ('GET', '/api/conversions/', None, True),
            ('GET', '/api/my-files/', None, True),
            ('GET', '/api/my-conversions/', None, True),
            ('GET', '/api/analytics/', None, True),
            ('GET', '/api/batch-operations/', None, True),
            ('GET', '/api/templates/', None, True),
            ('GET', '/api/integrations/', None, True),
            ('GET', '/api/support/tickets/', None, True),
            ('GET', '/api/support/feedback/', None, True),
            ('GET', '/api/support/referral/code/', None, True),
            ('GET', '/api/subscription/', None, True),
        ]
        
        for test in auth_tests:
            result = self.test_endpoint(*test)
            results['total'] += 1
            if result['success']:
                results['success'] += 1
            else:
                results['failed'] += 1
        
        # Print summary
        print(f"\n📊 Test Summary:")
        print("=" * 40)
        print(f"Total Endpoints Tested: {results['total']}")
        print(f"✅ Working: {results['success']}")
        print(f"❌ Failed: {results['failed']}")
        
        # Cleanup test user
        if self.test_user:
            self.test_user.delete()
            print(f"🧹 Cleaned up test user")
        
        return results

if __name__ == "__main__":
    tester = APITester()
    results = tester.run_all_tests()
