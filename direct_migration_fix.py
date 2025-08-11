#!/usr/bin/env python
"""
Direct SQL fix for users table schema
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

def add_stripe_columns():
    """Add Stripe columns directly via SQL"""
    
    print("🔧 Adding Stripe columns to users_user table...")
    
    sql_commands = [
        "ALTER TABLE users_user ADD COLUMN stripe_customer_id VARCHAR(100);",
        "ALTER TABLE users_user ADD COLUMN subscription_status VARCHAR(20) DEFAULT 'free' NOT NULL;",
        "ALTER TABLE users_user ADD COLUMN subscription_expires TIMESTAMP;",
        "ALTER TABLE users_user ADD COLUMN trial_start TIMESTAMP;",
        "ALTER TABLE users_user ADD COLUMN trial_end TIMESTAMP;",
        "ALTER TABLE users_user ADD COLUMN referral_code VARCHAR(20) UNIQUE;",
        "ALTER TABLE users_user ADD COLUMN referred_by_id INTEGER;",
        "ALTER TABLE users_user ADD COLUMN bonus_pages INTEGER DEFAULT 0 NOT NULL;",
    ]
    
    with transaction.atomic():
        with connection.cursor() as cursor:
            for i, sql in enumerate(sql_commands, 1):
                try:
                    cursor.execute(sql)
                    column_name = sql.split('ADD COLUMN ')[1].split(' ')[0]
                    print(f"✅ {i}. Added {column_name}")
                except Exception as e:
                    if "already exists" in str(e).lower():
                        column_name = sql.split('ADD COLUMN ')[1].split(' ')[0]
                        print(f"ℹ️ {i}. Column {column_name} already exists")
                    else:
                        print(f"❌ {i}. Error: {e}")
            
            # Add foreign key constraint
            try:
                cursor.execute("""
                    ALTER TABLE users_user 
                    ADD CONSTRAINT users_user_referred_by_id_fkey 
                    FOREIGN KEY (referred_by_id) REFERENCES users_user(id);
                """)
                print("✅ Added foreign key constraint")
            except Exception as e:
                if "already exists" not in str(e).lower():
                    print(f"⚠️ Foreign key constraint error: {e}")

def verify_columns():
    """Verify all columns were added"""
    
    print("\n🔍 Verifying added columns...")
    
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
        
        if columns:
            print("📋 Stripe columns verification:")
            print("=" * 70)
            for column_name, data_type, is_nullable, default in columns:
                nullable = "NULL" if is_nullable == "YES" else "NOT NULL"
                default_val = f"DEFAULT {default}" if default else ""
                print(f"  {column_name:<20} {data_type:<15} {nullable:<8} {default_val}")
            print("=" * 70)
            
            expected_columns = {
                'stripe_customer_id', 'subscription_status', 'subscription_expires',
                'trial_start', 'trial_end', 'referral_code', 'referred_by_id', 'bonus_pages'
            }
            found_columns = {col[0] for col in columns}
            
            if expected_columns.issubset(found_columns):
                print("✅ All Stripe columns are present!")
                return True
            else:
                missing = expected_columns - found_columns
                print(f"❌ Missing columns: {missing}")
                return False
        else:
            print("❌ No Stripe columns found!")
            return False

def mark_migration_applied():
    """Mark the migration as applied in Django's migration table"""
    
    print("\n🏷️ Marking migration as applied...")
    
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO django_migrations (app, name, applied) 
                VALUES ('users', '0003_stripe_integration', NOW())
                ON CONFLICT (app, name) DO NOTHING;
            """)
            print("✅ Migration marked as applied")
            return True
        except Exception as e:
            print(f"⚠️ Error marking migration: {e}")
            return False

def test_user_creation():
    """Test creating a user with Stripe fields"""
    
    print("\n🧪 Testing user creation...")
    
    try:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        # Test creating a user (don't actually save to avoid conflicts)
        test_user = User(
            username='migration_test_user',
            email='test@migration.com',
            stripe_customer_id='cus_test123',
            subscription_status='free',
            referral_code='TEST123',
            bonus_pages=10
        )
        
        # Validate without saving
        test_user.full_clean()
        print("✅ User model validation passed!")
        
        # Test database query
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT stripe_customer_id, subscription_status, bonus_pages 
                FROM users_user 
                LIMIT 1;
            """)
            print("✅ Database query test passed!")
        
        return True
        
    except Exception as e:
        print(f"❌ User creation test failed: {e}")
        return False

if __name__ == '__main__':
    print("🚀 Direct Database Schema Fix")
    print("=" * 40)
    
    add_stripe_columns()
    
    if verify_columns():
        mark_migration_applied()
        
        if test_user_creation():
            print("\n🎉 SUCCESS: Database migration completed!")
            print("✅ User registration should now work!")
        else:
            print("\n⚠️ Schema fixed but user model test failed")
    else:
        print("\n❌ Schema fix failed")
