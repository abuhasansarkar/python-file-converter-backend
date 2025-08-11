import requests
import json

# Base URL for the API
BASE_URL = "http://127.0.0.1:8000/api"

def test_api_endpoints():
    print("Testing File Converter Authentication API")
    print("=" * 50)
    
    # Test 1: Register a new user
    print("\n1. Testing User Registration")
    register_data = {
        "email": "testuser@example.com",
        "full_name": "Test User",
        "password": "TestPassword123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/register/", json=register_data)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 201:
            register_result = response.json()
            print("✅ Registration successful!")
            print(f"User ID: {register_result['user']['id']}")
            print(f"Email: {register_result['user']['email']}")
            print(f"Tier: {register_result['user']['tier']}")
            print(f"Daily Page Limit: {register_result['user']['daily_page_limit']}")
            print(f"Access Token: {register_result['tokens']['access'][:50]}...")
            
            # Store access token for further tests
            access_token = register_result['tokens']['access']
            email_token = register_result.get('email_verification_token')
            
            # Test 2: Email Verification
            if email_token:
                print(f"\n2. Testing Email Verification")
                verify_data = {"token": email_token}
                verify_response = requests.post(f"{BASE_URL}/verify-email/", json=verify_data)
                print(f"Verification Status: {verify_response.status_code}")
                if verify_response.status_code == 200:
                    print("✅ Email verification successful!")
                else:
                    print("❌ Email verification failed")
            
            # Test 3: Login
            print(f"\n3. Testing User Login")
            login_data = {
                "email": "testuser@example.com",
                "password": "TestPassword123"
            }
            login_response = requests.post(f"{BASE_URL}/login/", json=login_data)
            print(f"Login Status: {login_response.status_code}")
            
            if login_response.status_code == 200:
                login_result = login_response.json()
                print("✅ Login successful!")
                print(f"Pages Remaining: {login_result['user']['pages_remaining']}")
                access_token = login_result['tokens']['access']
            
            # Test 4: Get User Details
            print(f"\n4. Testing User Details Endpoint")
            headers = {"Authorization": f"Bearer {access_token}"}
            user_response = requests.get(f"{BASE_URL}/user/", headers=headers)
            print(f"User Details Status: {user_response.status_code}")
            
            if user_response.status_code == 200:
                user_data = user_response.json()
                print("✅ User details retrieved!")
                print(f"Current Tier: {user_data['tier']}")
                print(f"Pages Used Today: {user_data['pages_used_today']}")
                print(f"Pages Remaining: {user_data['pages_remaining']}")
            
            # Test 5: Update User Profile
            print(f"\n5. Testing User Profile Update")
            update_data = {"full_name": "Updated Test User"}
            update_response = requests.put(f"{BASE_URL}/user/", json=update_data, headers=headers)
            print(f"Update Status: {update_response.status_code}")
            
            if update_response.status_code == 200:
                print("✅ Profile updated successfully!")
                updated_data = update_response.json()
                print(f"New Name: {updated_data['full_name']}")
            
        else:
            print("❌ Registration failed")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server. Make sure Django is running on http://127.0.0.1:8000")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_api_endpoints()
