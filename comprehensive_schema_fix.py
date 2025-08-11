#!/usr/bin/env python
"""
Comprehensive fix for users_user table Stripe integration columns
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

from django.db import connection, transaction

def check_existing_columns():
    """Check which columns already exist"""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'users_user'
            ORDER BY ordinal_position;
        """)
        
        existing = [row[0] for row in cursor.fetchall()]
        print(f"📋 Existing columns: {', '.join(existing)}")
        return existing

def add_all_stripe_columns():
    """Add all missing Stripe-related columns"""
    
    stripe_columns = [
        ('stripe_customer_id', 'VARCHAR(100) NULL'),
        ('subscription_status', "VARCHAR(20) DEFAULT 'free' NOT NULL"),
        ('subscription_expires', 'TIMESTAMP NULL'),
        ('trial_start', 'TIMESTAMP NULL'),
        ('trial_end', 'TIMESTAMP NULL'),
        ('referral_code', 'VARCHAR(20) NULL UNIQUE'),
        ('referred_by_id', 'INTEGER NULL'),
        ('bonus_pages', 'INTEGER DEFAULT 0 NOT NULL'),
    ]
    
    existing_columns = check_existing_columns()
    
    with transaction.atomic():
        with connection.cursor() as cursor:
            for column_name, column_def in stripe_columns:
                if column_name not in existing_columns:
                    try:
                        sql = f"ALTER TABLE users_user ADD COLUMN {column_name} {column_def};"
                        print(f"🔧 Adding column: {column_name}")
                        cursor.execute(sql)
                        print(f"✅ Added {column_name}")
                    except Exception as e:
                        print(f"❌ Error adding {column_name}: {e}")
                else:
                    print(f"ℹ️ Column {column_name} already exists")
            
            # Add foreign key constraint for referred_by_id if it was added
            if 'referred_by_id' not in existing_columns:
                try:
                    cursor.execute("""
                        ALTER TABLE users_user 
                        ADD CONSTRAINT users_user_referred_by_id_fkey 
                        FOREIGN KEY (referred_by_id) REFERENCES users_user(id);
                    """)
                    print("✅ Added foreign key constraint for referred_by_id")
                except Exception as e:
                    print(f"⚠️ Could not add foreign key constraint: {e}")

def verify_schema():
    """Verify the final schema"""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns 
            WHERE table_name = 'users_user'
            AND column_name IN (
                'stripe_customer_id', 'subscription_status', 'subscription_expires',
                'trial_start', 'trial_end', 'referral_code', 'referred_by_id', 'bonus_pages'
            )
            ORDER BY column_name;
        """)
        
        columns = cursor.fetchall()
        
        print("\n📋 Final Stripe columns:")
        print("=" * 70)
        for column_name, data_type, is_nullable, default in columns:
            nullable = "NULL" if is_nullable == "YES" else "NOT NULL"
            default_val = f"DEFAULT {default}" if default else ""
            print(f"  {column_name:<20} {data_type:<15} {nullable:<8} {default_val}")
        print("=" * 70)
        
        expected = {
            'stripe_customer_id', 'subscription_status', 'subscription_expires',
            'trial_start', 'trial_end', 'referral_code', 'referred_by_id', 'bonus_pages'
        }
        found = {col[0] for col in columns}
        
        missing = expected - found
        if missing:
            print(f"❌ Still missing: {missing}")
            return False
        else:
            print("✅ All Stripe columns are present!")
            return True

def test_user_creation():
    """Test if user creation works now"""
    try:
        from users.models import User
        
        # Try to create a test user (don't actually save)
        test_user = User(
            username='test_user_temp',
            email='test@example.com',
            stripe_customer_id='cus_test123',
            subscription_status='free',
            referral_code='TEST123',
            bonus_pages=10
        )
        
        # Validate the model (without saving)
        test_user.full_clean()
        print("✅ User model validation passed!")
        return True
        
    except Exception as e:
        print(f"❌ User model test failed: {e}")
        return False

if __name__ == '__main__':
    print("🔧 Fixing users_user table schema for Stripe integration...")
    print("=" * 60)
    
    try:
        add_all_stripe_columns()
        
        print("\n🔍 Verifying schema...")
        if verify_schema():
            print("\n🧪 Testing user model...")
            if test_user_creation():
                print("\n🎉 Schema fix completed successfully!")
                print("✅ User registration should work now!")
            else:
                print("\n⚠️ Schema fixed but model validation failed")
        else:
            print("\n❌ Schema fix incomplete!")
            
    except Exception as e:
        print(f"\n💥 Critical error: {e}")
        import traceback
        traceback.print_exc()
