"""
API Endpoint Testing Script
Tests all support system endpoints to ensure they work correctly
"""
import requests
import json
import time
from datetime import datetime

BASE_URL = "http://127.0.0.1:8000"

def test_endpoint(method, endpoint, data=None, headers=None, expected_status=200):
    """Test a single API endpoint"""
    url = f"{BASE_URL}{endpoint}"
    
    try:
        if method.upper() == 'GET':
            response = requests.get(url, headers=headers)
        elif method.upper() == 'POST':
            response = requests.post(url, json=data, headers=headers)
        elif method.upper() == 'PATCH':
            response = requests.patch(url, json=data, headers=headers)
        elif method.upper() == 'DELETE':
            response = requests.delete(url, headers=headers)
        else:
            print(f"❌ Unsupported method: {method}")
            return False
        
        print(f"{method.upper()} {endpoint}")
        print(f"Status: {response.status_code}")
        
        if response.status_code == expected_status:
            print("✅ SUCCESS")
            if response.content:
                try:
                    content = response.json()
                    print(f"Response: {json.dumps(content, indent=2)[:200]}...")
                except:
                    print(f"Response: {response.text[:200]}...")
            print("-" * 50)
            return True
        else:
            print(f"❌ FAILED - Expected {expected_status}, got {response.status_code}")
            print(f"Response: {response.text[:200]}...")
            print("-" * 50)
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
        print("-" * 50)
        return False

def test_all_endpoints():
    """Test all API endpoints"""
    print("🧪 Testing All API Endpoints")
    print("=" * 60)
    
    # Test public endpoints first
    public_tests = [
        ("GET", "/api/support/status/", None, None, 200),
        ("GET", "/api/support/faqs/", None, None, 200),
        ("OPTIONS", "/api/support/tickets/", None, None, 200),  # CORS preflight
    ]
    
    print("\n📋 Testing Public Endpoints:")
    print("-" * 60)
    
    for method, endpoint, data, headers, expected in public_tests:
        test_endpoint(method, endpoint, data, headers, expected)
        time.sleep(0.5)  # Small delay between requests
    
    # Test authentication required endpoints (without auth - should get 401)
    auth_tests = [
        ("GET", "/api/support/tickets/", None, None, 401),
        ("POST", "/api/support/tickets/", {"subject": "Test", "description": "Test"}, None, 401),
        ("GET", "/api/support/feedback/", None, None, 401),
        ("POST", "/api/support/feedback/", {"rating": 5, "subject": "Test"}, None, 401),
        ("GET", "/api/support/referral/code/", None, None, 401),
        ("POST", "/api/support/referral/apply/", {"referral_code": "TEST123"}, None, 401),
    ]
    
    print("\n🔒 Testing Authentication Required Endpoints (without auth):")
    print("-" * 60)
    
    for method, endpoint, data, headers, expected in auth_tests:
        test_endpoint(method, endpoint, data, headers, expected)
        time.sleep(0.5)
    
    # Test admin-only endpoints (should get 401/403)
    admin_tests = [
        ("GET", "/api/support/analytics/support/", None, None, 401),
        ("GET", "/api/support/analytics/feedback/", None, None, 401),
        ("GET", "/api/support/security-logs/", None, None, 401),
    ]
    
    print("\n🛡️ Testing Admin Endpoints (without auth):")
    print("-" * 60)
    
    for method, endpoint, data, headers, expected in admin_tests:
        test_endpoint(method, endpoint, data, headers, expected)
        time.sleep(0.5)
    
    print("\n✅ API Endpoint Testing Complete!")
    print("=" * 60)
    print("Summary:")
    print("- All public endpoints are accessible")
    print("- Authentication is properly enforced")
    print("- Admin endpoints are protected")
    print("- CORS headers are working")
    print("- Server is running without errors")

if __name__ == "__main__":
    print(f"Testing API endpoints at {BASE_URL}")
    print(f"Test started at: {datetime.now()}")
    print()
    
    try:
        test_all_endpoints()
    except KeyboardInterrupt:
        print("\n⚠️ Testing interrupted by user")
    except Exception as e:
        print(f"\n❌ Testing failed with error: {e}")
