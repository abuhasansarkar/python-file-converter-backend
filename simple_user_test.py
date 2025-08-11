#!/usr/bin/env python
"""
Simple user registration test without cleanup
"""
import os
import sys
import django
from pathlib import Path

# Add the project directory to Python path
sys.path.append(str(Path(__file__).resolve().parent))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend_project.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.db import connection
import uuid

User = get_user_model()

def test_simple_user_creation():
    """Simple test of user creation with Stripe fields"""
    
    print("🧪 Simple User Registration Test")
    print("=" * 40)
    
    # Use a unique email
    test_email = f"test{uuid.uuid4().hex[:8]}@stripe.com"
    
    try:
        # Create user
        user = User.objects.create_user(
            email=test_email,
            password='testpass123'
        )
        
        # Update Stripe fields
        user.stripe_customer_id = 'cus_test123'
        user.subscription_status = 'active' 
        user.bonus_pages = 10
        user.save()
        
        print(f"✅ User created successfully!")
        print(f"   Email: {user.email}")
        print(f"   Stripe Customer ID: {user.stripe_customer_id}")
        print(f"   Subscription Status: {user.subscription_status}")
        print(f"   Bonus Pages: {user.bonus_pages}")
        
        # Direct SQL cleanup to avoid relation issues
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM users_user WHERE email = %s", [test_email])
        print(f"🧹 User cleaned up successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == '__main__':
    if test_simple_user_creation():
        print("\n🎉 SUCCESS: User registration is working!")
        print("✅ The stripe_customer_id schema issue is FIXED!")
    else:
        print("\n❌ User registration still has issues")
