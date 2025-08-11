#!/usr/bin/env python
"""
Comprehensive API endpoint testing and documentation generator
"""
import requests
import json
import time
from datetime import datetime

# Base URL for the API
BASE_URL = "http://127.0.0.1:8000"

def test_endpoint(method, endpoint, data=None, headers=None, expected_status=None, auth_token=None):
    """Test a single API endpoint"""
    
    url = f"{BASE_URL}{endpoint}"
    
    # Add authentication header if token provided
    if auth_token and headers is None:
        headers = {}
    if auth_token:
        headers['Authorization'] = f'Bearer {auth_token}'
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=10)
        elif method == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=10)
        elif method == "PUT":
            response = requests.put(url, json=data, headers=headers, timeout=10)
        elif method == "PATCH":
            response = requests.patch(url, json=data, headers=headers, timeout=10)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers, timeout=10)
        else:
            return {"error": f"Unsupported method: {method}"}
        
        status = response.status_code
        
        # Check if status matches expected (if provided)
        if expected_status and status != expected_status:
            status_msg = f"❌ Expected {expected_status}, got {status}"
        elif status < 400:
            status_msg = f"✅ {status}"
        elif status == 401:
            status_msg = f"🔒 {status} (Auth Required)"
        elif status == 403:
            status_msg = f"🚫 {status} (Forbidden)"
        elif status == 404:
            status_msg = f"❓ {status} (Not Found)"
        else:
            status_msg = f"❌ {status}"
        
        # Try to parse JSON response
        try:
            response_data = response.json()
        except:
            response_data = response.text[:200] + "..." if len(response.text) > 200 else response.text
        
        return {
            "method": method,
            "endpoint": endpoint,
            "status": status,
            "status_msg": status_msg,
            "response": response_data,
            "success": status < 400 or (expected_status and status == expected_status)
        }
        
    except requests.exceptions.ConnectionError:
        return {
            "method": method,
            "endpoint": endpoint,
            "status": "ERROR",
            "status_msg": "❌ Connection Failed",
            "response": "Server not running or unreachable",
            "success": False
        }
    except Exception as e:
        return {
            "method": method,
            "endpoint": endpoint,
            "status": "ERROR", 
            "status_msg": f"❌ Exception: {str(e)}",
            "response": str(e),
            "success": False
        }

def get_auth_token():
    """Get authentication token by registering and logging in a test user"""
    
    print("🔑 Setting up authentication...")
    
    # Try to register a test user
    test_email = f"test_{int(time.time())}@example.com"
    register_data = {
        "email": test_email,
        "password": "TestPassword123!",
        "full_name": "Test User"
    }
    
    # Register user
    register_result = test_endpoint("POST", "/api/register/", register_data)
    
    if register_result["success"]:
        print(f"✅ Test user registered: {test_email}")
        
        # Extract token from registration response
        if isinstance(register_result["response"], dict) and "tokens" in register_result["response"]:
            token = register_result["response"]["tokens"]["access"]
            print(f"✅ Got auth token from registration")
            return token, test_email
    
    # If registration failed, try login with a potentially existing user
    print("ℹ️ Registration failed, trying login...")
    login_data = {
        "email": test_email,
        "password": "TestPassword123!"
    }
    
    login_result = test_endpoint("POST", "/api/login/", login_data)
    
    if login_result["success"] and isinstance(login_result["response"], dict):
        if "tokens" in login_result["response"]:
            token = login_result["response"]["tokens"]["access"]
            print(f"✅ Got auth token from login")
            return token, test_email
    
    print("❌ Could not get auth token")
    return None, None

def main():
    """Run comprehensive API testing"""
    
    print("🚀 Comprehensive API Endpoint Testing")
    print("=" * 60)
    print(f"Target: {BASE_URL}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Test results storage
    results = {
        "public_endpoints": [],
        "auth_required_endpoints": [],
        "admin_endpoints": [],
        "summary": {
            "total": 0,
            "success": 0,
            "failed": 0,
            "auth_required": 0
        }
    }
    
    # 1. Test public endpoints (no auth required)
    print("\n📂 Testing Public Endpoints:")
    print("-" * 40)
    
    public_endpoints = [
        ("GET", "/api/plans/"),
        ("GET", "/api/docs/"), 
        ("GET", "/api/redoc/"),
        ("GET", "/api/docs/json/"),
        ("POST", "/api/register/", {
            "email": f"public_test_{int(time.time())}@example.com",
            "password": "TestPassword123!",
            "full_name": "Public Test User"
        }),
        ("GET", "/api/support/status/"),
        ("GET", "/api/support/faqs/"),
    ]
    
    for method, endpoint, *data in public_endpoints:
        request_data = data[0] if data else None
        result = test_endpoint(method, endpoint, request_data)
        results["public_endpoints"].append(result)
        print(f"{result['status_msg']} {method} {endpoint}")
        time.sleep(0.5)
    
    # 2. Get authentication token
    auth_token, test_email = get_auth_token()
    
    # 3. Test authentication required endpoints
    print(f"\n🔐 Testing Authenticated Endpoints:")
    print("-" * 40)
    
    auth_endpoints = [
        ("GET", "/api/user/"),
        ("PUT", "/api/user/", {"full_name": "Updated User"}),
        ("POST", "/api/verify-email/", {"token": "dummy_token"}),
        
        # File conversion endpoints
        ("GET", "/api/files/"),
        ("GET", "/api/conversions/"),
        ("GET", "/api/my-files/"),
        ("GET", "/api/my-conversions/"),
        
        # Analytics
        ("GET", "/api/analytics/"),
        
        # Batch operations
        ("GET", "/api/batch-operations/"),
        
        # Templates
        ("GET", "/api/templates/"),
        
        # Integrations  
        ("GET", "/api/integrations/"),
        
        # Support endpoints
        ("GET", "/api/support/tickets/"),
        ("GET", "/api/support/feedback/"),
        ("GET", "/api/support/referral/code/"),
        ("GET", "/api/support/referral/usages/"),
        
        # Subscription endpoints
        ("POST", "/api/create-session/", {
            "price_id": "price_test", 
            "mode": "subscription"
        }),
        ("GET", "/api/subscription/"),
        ("POST", "/api/subscribe/trial/"),
    ]
    
    for method, endpoint, *data in auth_endpoints:
        request_data = data[0] if data else None
        result = test_endpoint(method, endpoint, request_data, auth_token=auth_token)
        results["auth_required_endpoints"].append(result)
        print(f"{result['status_msg']} {method} {endpoint}")
        time.sleep(0.5)
    
    # 4. Test admin-only endpoints
    print(f"\n👑 Testing Admin Endpoints:")
    print("-" * 40)
    
    admin_endpoints = [
        ("GET", "/api/support/analytics/support/"),
        ("GET", "/api/support/analytics/feedback/"),
        ("GET", "/api/support/analytics/referral/"),
        ("GET", "/api/support/security-logs/"),
    ]
    
    for method, endpoint, *data in admin_endpoints:
        request_data = data[0] if data else None
        result = test_endpoint(method, endpoint, request_data, auth_token=auth_token)
        results["admin_endpoints"].append(result)
        print(f"{result['status_msg']} {method} {endpoint}")
        time.sleep(0.5)
    
    # Calculate summary
    all_results = results["public_endpoints"] + results["auth_required_endpoints"] + results["admin_endpoints"]
    results["summary"]["total"] = len(all_results)
    results["summary"]["success"] = sum(1 for r in all_results if r["success"])
    results["summary"]["failed"] = sum(1 for r in all_results if not r["success"] and r["status"] != 401 and r["status"] != 403)
    results["summary"]["auth_required"] = sum(1 for r in all_results if r["status"] in [401, 403])
    
    # Print summary
    print(f"\n📊 Test Summary:")
    print("=" * 40)
    print(f"Total Endpoints Tested: {results['summary']['total']}")
    print(f"✅ Working: {results['summary']['success']}")
    print(f"❌ Failed: {results['summary']['failed']}")
    print(f"🔒 Auth Required: {results['summary']['auth_required']}")
    
    return results

if __name__ == "__main__":
    test_results = main()
