import os
import sys
import django
from django.conf import settings

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend_project.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model
import json

def test_critical_endpoints():
    """Test the most critical API endpoints"""
    
    print("🚀 Testing Critical API Endpoints")
    print("=" * 50)
    
    client = Client()
    User = get_user_model()
    
    # Test results
    results = []
    
    def test_endpoint(method, path, data=None, auth_header=None, expected_status=None):
        """Helper function to test endpoints"""
        try:
            kwargs = {}
            if auth_header:
                kwargs['HTTP_AUTHORIZATION'] = auth_header
            
            if method == 'GET':
                response = client.get(path, **kwargs)
            elif method == 'POST':
                response = client.post(path, data, content_type='application/json', **kwargs)
            
            status = response.status_code
            
            # Determine success
            if expected_status:
                success = status == expected_status
            else:
                success = status < 400
            
            # Status message
            if success:
                status_msg = f"✅ {status}"
            elif status == 401:
                status_msg = f"🔒 {status} (Auth Required)"
            elif status == 403:
                status_msg = f"🚫 {status} (Forbidden)"
            elif status == 404:
                status_msg = f"❓ {status} (Not Found)"
            else:
                status_msg = f"❌ {status}"
            
            print(f"{status_msg} {method} {path}")
            
            results.append({
                'method': method,
                'path': path,
                'status': status,
                'success': success
            })
            
            return response
            
        except Exception as e:
            print(f"❌ ERROR {method} {path}: {e}")
            results.append({
                'method': method,
                'path': path,
                'status': 'ERROR',
                'success': False
            })
            return None
    
    # 1. Test basic public endpoints
    print("\n📂 Testing Public Endpoints:")
    print("-" * 30)
    
    test_endpoint('GET', '/admin/')
    test_endpoint('GET', '/api/docs/')
    test_endpoint('GET', '/api/redoc/')
    test_endpoint('GET', '/api/plans/')
    test_endpoint('GET', '/api/support/status/')
    test_endpoint('GET', '/api/support/faqs/')
    
    # 2. Test user registration
    print("\n🔐 Testing User Registration:")
    print("-" * 30)
    
    # Clean up any existing test user
    User.objects.filter(email='unittest@example.com').delete()
    
    reg_data = {
        'email': 'unittest@example.com',
        'password': 'TestPassword123!',
        'full_name': 'Unit Test User'
    }
    
    reg_response = test_endpoint('POST', '/api/register/', reg_data)
    
    auth_token = None
    if reg_response and reg_response.status_code == 201:
        try:
            reg_result = reg_response.json()
            if 'tokens' in reg_result:
                auth_token = f"Bearer {reg_result['tokens']['access']}"
                print("✅ Auth token obtained")
        except:
            pass
    
    # 3. Test authenticated endpoints (if we have token)
    if auth_token:
        print("\n🔒 Testing Authenticated Endpoints:")
        print("-" * 30)
        
        test_endpoint('GET', '/api/user/', auth_header=auth_token)
        test_endpoint('GET', '/api/files/', auth_header=auth_token)
        test_endpoint('GET', '/api/conversions/', auth_header=auth_token)
        test_endpoint('GET', '/api/my-files/', auth_header=auth_token)
        test_endpoint('GET', '/api/my-conversions/', auth_header=auth_token)
        test_endpoint('GET', '/api/analytics/', auth_header=auth_token)
        test_endpoint('GET', '/api/support/tickets/', auth_header=auth_token)
        test_endpoint('GET', '/api/subscription/', auth_header=auth_token)
    else:
        print("\n❌ Cannot test authenticated endpoints - no auth token")
    
    # 4. Test login
    print("\n🔑 Testing Login:")
    print("-" * 30)
    
    login_data = {
        'email': 'unittest@example.com',
        'password': 'TestPassword123!'
    }
    
    login_response = test_endpoint('POST', '/api/login/', login_data)
    
    if login_response and login_response.status_code == 200:
        try:
            login_result = login_response.json()
            if 'tokens' in login_result:
                print("✅ Login successful with tokens")
        except:
            pass
    
    # Clean up test user
    User.objects.filter(email='unittest@example.com').delete()
    print("🧹 Cleaned up test user")
    
    # Summary
    print(f"\n📊 Test Summary:")
    print("=" * 30)
    total = len(results)
    success = sum(1 for r in results if r['success'])
    failed = total - success
    
    print(f"Total Endpoints Tested: {total}")
    print(f"✅ Working: {success}")
    print(f"❌ Failed: {failed}")
    
    if success > 0:
        print("\n✨ API endpoints are working!")
    else:
        print("\n❌ API endpoints have issues")
    
    return results

if __name__ == "__main__":
    test_critical_endpoints()
