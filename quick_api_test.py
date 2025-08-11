import requests
import json

print("Testing API connectivity...")

try:
    # Test basic connectivity
    response = requests.get("http://127.0.0.1:8000/admin/", timeout=5)
    print(f"✅ Server reachable - Status: {response.status_code}")
    
    # Test API docs endpoint
    response = requests.get("http://127.0.0.1:8000/api/docs/", timeout=5)
    print(f"✅ API docs - Status: {response.status_code}")
    
    # Test user registration
    test_data = {
        "email": "quicktest@example.com",
        "password": "TestPassword123!",
        "full_name": "Quick Test"
    }
    
    response = requests.post("http://127.0.0.1:8000/api/register/", json=test_data, timeout=5)
    print(f"Registration test - Status: {response.status_code}")
    
    if response.status_code == 201:
        result = response.json()
        print("✅ Registration successful!")
        if "tokens" in result:
            print("✅ Auth tokens received")
        print(f"Response: {result}")
    else:
        print(f"Registration response: {response.text}")

except requests.exceptions.ConnectionError:
    print("❌ Cannot connect to server")
except Exception as e:
    print(f"❌ Error: {e}")
