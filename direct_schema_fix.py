#!/usr/bin/env python
"""
Direct database schema fix using raw SQL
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

from django.db import connection

def execute_sql_safely(cursor, sql, description):
    """Execute SQL with error handling"""
    try:
        cursor.execute(sql)
        print(f"✅ {description}")
        return True
    except Exception as e:
        if "already exists" in str(e).lower() or "duplicate column" in str(e).lower():
            print(f"ℹ️ {description} (already exists)")
            return True
        else:
            print(f"❌ {description}: {e}")
            return False

def fix_schema_directly():
    """Fix the schema using direct SQL commands"""
    
    print("🔧 Executing direct SQL schema fixes...")
    
    sql_commands = [
        ("ALTER TABLE users_user ADD COLUMN stripe_customer_id VARCHAR(100);", 
         "Adding stripe_customer_id column"),
        
        ("ALTER TABLE users_user ADD COLUMN subscription_status VARCHAR(20) DEFAULT 'free' NOT NULL;", 
         "Adding subscription_status column"),
        
        ("ALTER TABLE users_user ADD COLUMN subscription_expires TIMESTAMP;", 
         "Adding subscription_expires column"),
        
        ("ALTER TABLE users_user ADD COLUMN trial_start TIMESTAMP;", 
         "Adding trial_start column"),
        
        ("ALTER TABLE users_user ADD COLUMN trial_end TIMESTAMP;", 
         "Adding trial_end column"),
        
        ("ALTER TABLE users_user ADD COLUMN referral_code VARCHAR(20) UNIQUE;", 
         "Adding referral_code column"),
        
        ("ALTER TABLE users_user ADD COLUMN referred_by_id INTEGER;", 
         "Adding referred_by_id column"),
        
        ("ALTER TABLE users_user ADD COLUMN bonus_pages INTEGER DEFAULT 0 NOT NULL;", 
         "Adding bonus_pages column"),
    ]
    
    success_count = 0
    
    with connection.cursor() as cursor:
        for sql, description in sql_commands:
            if execute_sql_safely(cursor, sql, description):
                success_count += 1
        
        # Try to add foreign key constraint
        try:
            cursor.execute("""
                ALTER TABLE users_user 
                ADD CONSTRAINT users_user_referred_by_id_fkey 
                FOREIGN KEY (referred_by_id) REFERENCES users_user(id);
            """)
            print("✅ Added foreign key constraint for referred_by_id")
        except Exception as e:
            if "already exists" not in str(e).lower():
                print(f"⚠️ Could not add foreign key constraint: {e}")
    
    print(f"\n📊 Successfully executed {success_count}/{len(sql_commands)} schema changes")
    
    return success_count == len(sql_commands)

def verify_columns_exist():
    """Verify that all required columns now exist"""
    
    required_columns = [
        'stripe_customer_id', 'subscription_status', 'subscription_expires',
        'trial_start', 'trial_end', 'referral_code', 'referred_by_id', 'bonus_pages'
    ]
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'users_user'
            AND column_name = ANY(%s);
        """, [required_columns])
        
        found_columns = [row[0] for row in cursor.fetchall()]
        
        print(f"\n📋 Found columns: {', '.join(sorted(found_columns))}")
        
        missing = set(required_columns) - set(found_columns)
        if missing:
            print(f"❌ Still missing: {', '.join(missing)}")
            return False
        else:
            print("✅ All required columns are present!")
            return True

def test_user_query():
    """Test if we can now query users with Stripe fields"""
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT id, username, email, stripe_customer_id, subscription_status, referral_code
                FROM users_user 
                LIMIT 1;
            """)
            
            result = cursor.fetchone()
            if result:
                print(f"✅ Successfully queried user: {result}")
            else:
                print("ℹ️ No users in database yet, but query structure is valid")
            
            return True
            
    except Exception as e:
        print(f"❌ User query test failed: {e}")
        return False

if __name__ == '__main__':
    print("🚀 Direct Database Schema Fix")
    print("=" * 50)
    
    if fix_schema_directly():
        print("\n🔍 Verifying schema...")
        if verify_columns_exist():
            print("\n🧪 Testing user queries...")
            if test_user_query():
                print("\n🎉 Schema fix completed successfully!")
                print("✅ User registration should now work!")
            else:
                print("\n⚠️ Schema fixed but queries still failing")
        else:
            print("\n❌ Schema verification failed")
    else:
        print("\n❌ Schema fix failed")
