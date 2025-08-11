from django.test import Client
from django.contrib.auth import get_user_model
import json

print("🚀 API Endpoint Testing via Django Shell")
print("=" * 50)

# Initialize client
client = Client()
User = get_user_model()

# Test basic endpoints
print("\n📂 Testing Basic Endpoints:")
print("-" * 30)

# Test admin
try:
    response = client.get('/admin/')
    print(f"✅ {response.status_code} GET /admin/")
except Exception as e:
    print(f"❌ GET /admin/: {e}")

# Test API docs
try:
    response = client.get('/api/docs/')
    print(f"✅ {response.status_code} GET /api/docs/")
except Exception as e:
    print(f"❌ GET /api/docs/: {e}")

# Test plans endpoint
try:
    response = client.get('/api/plans/')
    print(f"✅ {response.status_code} GET /api/plans/")
except Exception as e:
    print(f"❌ GET /api/plans/: {e}")

# Test user registration
print("\n🔐 Testing Authentication:")
print("-" * 30)

try:
    reg_data = {
        'email': 'shelltest@example.com',
        'password': 'TestPassword123!',
        'full_name': 'Shell Test User'
    }
    response = client.post('/api/register/', reg_data, content_type='application/json')
    print(f"✅ {response.status_code} POST /api/register/")
    
    if response.status_code == 201:
        result = response.json()
        print("✅ Registration successful!")
        if 'tokens' in result:
            auth_token = result['tokens']['access']
            print("✅ Auth token received")
            
            # Test authenticated endpoint
            headers = {'HTTP_AUTHORIZATION': f'Bearer {auth_token}'}
            auth_response = client.get('/api/user/', **headers)
            print(f"✅ {auth_response.status_code} GET /api/user/ (authenticated)")
            
except Exception as e:
    print(f"❌ Registration test: {e}")

# Test support endpoints
print("\n🎧 Testing Support Endpoints:")
print("-" * 30)

try:
    response = client.get('/api/support/status/')
    print(f"✅ {response.status_code} GET /api/support/status/")
except Exception as e:
    print(f"❌ GET /api/support/status/: {e}")

try:
    response = client.get('/api/support/faqs/')
    print(f"✅ {response.status_code} GET /api/support/faqs/")
except Exception as e:
    print(f"❌ GET /api/support/faqs/: {e}")

print("\n✨ Testing complete!")
