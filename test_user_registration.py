#!/usr/bin/env python
"""
Test user registration to see if the schema issue is fixed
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

User = get_user_model()

def check_user_model():
    """Check if the User model has all required fields"""
    
    print("🔍 Checking User model fields...")
    
    expected_fields = [
        'stripe_customer_id', 'subscription_status', 'subscription_expires',
        'trial_start', 'trial_end', 'referral_code', 'referred_by', 'bonus_pages'
    ]
    
    model_fields = [field.name for field in User._meta.get_fields()]
    
    print(f"📋 User model fields: {', '.join(sorted(model_fields))}")
    
    missing_fields = []
    for field in expected_fields:
        if field not in model_fields:
            missing_fields.append(field)
    
    if missing_fields:
        print(f"❌ Missing fields in model: {', '.join(missing_fields)}")
        return False
    else:
        print("✅ All Stripe fields are present in the model!")
        return True

def check_database_schema():
    """Check if the database has all required columns"""
    
    print("\n🗄️ Checking database schema...")
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'users_user'
            ORDER BY ordinal_position;
        """)
        
        db_columns = [row[0] for row in cursor.fetchall()]
        
        print(f"📋 Database columns: {', '.join(db_columns)}")
        
        expected_columns = [
            'stripe_customer_id', 'subscription_status', 'subscription_expires',
            'trial_start', 'trial_end', 'referred_by_id', 'bonus_pages'
        ]
        
        missing_columns = []
        for column in expected_columns:
            if column not in db_columns:
                missing_columns.append(column)
        
        if missing_columns:
            print(f"❌ Missing columns in database: {', '.join(missing_columns)}")
            return False
        else:
            print("✅ All required columns are present in the database!")
            return True

def test_user_creation():
    """Test creating a user with Stripe fields"""
    
    print("\n👤 Testing user creation...")
    
    try:
        # Create a test user
        test_user = User.objects.create_user(
            email='test@stripe.com',
            password='testpass123'
        )
        
        # Update with Stripe fields
        test_user.stripe_customer_id = 'cus_test123'
        test_user.subscription_status = 'active'
        test_user.bonus_pages = 10
        test_user.save()
        
        print(f"✅ Successfully created user: {test_user.email}")
        print(f"   Stripe Customer ID: {test_user.stripe_customer_id}")
        print(f"   Subscription Status: {test_user.subscription_status}")
        print(f"   Bonus Pages: {test_user.bonus_pages}")
        
        # Clean up
        try:
            test_user.delete()
            print("🧹 Cleaned up test user")
        except Exception as cleanup_error:
            print(f"⚠️ Cleanup warning (not critical): {cleanup_error}")
            # Manual cleanup
            from django.db import connection
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM users_user WHERE email = %s", [test_user.email])
            print("🧹 Manual cleanup completed")
        
        return True
        
    except Exception as e:
        print(f"❌ User creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print("🧪 Testing User Registration Schema Fix")
    print("=" * 50)
    
    model_ok = check_user_model()
    db_ok = check_database_schema()
    
    if model_ok and db_ok:
        if test_user_creation():
            print("\n🎉 SUCCESS: User registration is now working!")
            print("✅ The schema fix was successful!")
        else:
            print("\n❌ User creation still failing despite schema being correct")
    else:
        print("\n❌ Schema issues detected - need to fix before testing user creation")
        
        if not model_ok:
            print("⚠️ Model fields are missing - check users/models.py")
        if not db_ok:
            print("⚠️ Database columns are missing - run migration or manual SQL fix")
