#!/usr/bin/env python
"""
Comprehensive database migration script to fix users table schema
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

from django.core.management import execute_from_command_line
from django.db import connection
import subprocess

def run_django_command(command_args, description):
    """Run a Django management command"""
    try:
        print(f"🔧 {description}...")
        result = subprocess.run([
            sys.executable, 'manage.py'
        ] + command_args, 
        capture_output=True, 
        text=True, 
        cwd=Path(__file__).parent
        )
        
        if result.returncode == 0:
            print(f"✅ {description} completed")
            if result.stdout:
                print(f"Output: {result.stdout}")
            return True
        else:
            print(f"❌ {description} failed")
            if result.stderr:
                print(f"Error: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ {description} error: {e}")
        return False

def check_migration_status():
    """Check current migration status"""
    print("📊 Checking current migration status...")
    
    return run_django_command(['showmigrations'], "Checking migrations")

def check_database_schema():
    """Check current database schema for users table"""
    print("\n🔍 Checking current database schema...")
    
    with connection.cursor() as cursor:
        try:
            cursor.execute("""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns 
                WHERE table_name = 'users_user'
                ORDER BY ordinal_position;
            """)
            
            columns = cursor.fetchall()
            
            print("📋 Current users_user table columns:")
            for column_name, data_type, is_nullable in columns:
                nullable = "NULL" if is_nullable == "YES" else "NOT NULL"
                print(f"  • {column_name:<25} {data_type:<15} {nullable}")
            
            # Check for Stripe columns
            stripe_columns = ['stripe_customer_id', 'subscription_status', 'referral_code', 'bonus_pages']
            existing_columns = [col[0] for col in columns]
            missing_columns = [col for col in stripe_columns if col not in existing_columns]
            
            if missing_columns:
                print(f"\n❌ Missing Stripe columns: {', '.join(missing_columns)}")
                return False, missing_columns
            else:
                print("\n✅ All Stripe columns are present")
                return True, []
                
        except Exception as e:
            print(f"❌ Database schema check failed: {e}")
            return False, []

def reset_users_migration():
    """Reset users migration to state before Stripe integration"""
    print("\n🔄 Resetting users migration...")
    
    # Mark migration as unapplied
    success = run_django_command(
        ['migrate', 'users', '0002', '--fake'],
        "Marking Stripe migration as unapplied"
    )
    
    return success

def apply_stripe_migration():
    """Apply the Stripe integration migration"""
    print("\n⬆️ Applying Stripe integration migration...")
    
    success = run_django_command(
        ['migrate', 'users', '0003_stripe_integration'],
        "Applying Stripe integration migration"
    )
    
    return success

def manual_schema_fix():
    """Manually add missing columns if migration fails"""
    print("\n🔧 Applying manual schema fix...")
    
    sql_commands = [
        ("ALTER TABLE users_user ADD COLUMN stripe_customer_id VARCHAR(100);", "stripe_customer_id"),
        ("ALTER TABLE users_user ADD COLUMN subscription_status VARCHAR(20) DEFAULT 'free' NOT NULL;", "subscription_status"),
        ("ALTER TABLE users_user ADD COLUMN subscription_expires TIMESTAMP;", "subscription_expires"),
        ("ALTER TABLE users_user ADD COLUMN trial_start TIMESTAMP;", "trial_start"),
        ("ALTER TABLE users_user ADD COLUMN trial_end TIMESTAMP;", "trial_end"),
        ("ALTER TABLE users_user ADD COLUMN referral_code VARCHAR(20) UNIQUE;", "referral_code"),
        ("ALTER TABLE users_user ADD COLUMN referred_by_id INTEGER;", "referred_by_id"),
        ("ALTER TABLE users_user ADD COLUMN bonus_pages INTEGER DEFAULT 0 NOT NULL;", "bonus_pages"),
    ]
    
    success_count = 0
    
    with connection.cursor() as cursor:
        for sql, column_name in sql_commands:
            try:
                cursor.execute(sql)
                print(f"✅ Added {column_name} column")
                success_count += 1
            except Exception as e:
                if "already exists" in str(e).lower():
                    print(f"ℹ️ Column {column_name} already exists")
                    success_count += 1
                else:
                    print(f"❌ Failed to add {column_name}: {e}")
        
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
                print(f"⚠️ Could not add foreign key: {e}")
    
    return success_count == len(sql_commands)

def test_user_model():
    """Test if user model works with new schema"""
    print("\n🧪 Testing user model...")
    
    try:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        # Test model field access
        user_fields = [field.name for field in User._meta.get_fields()]
        required_fields = ['stripe_customer_id', 'subscription_status', 'referral_code', 'bonus_pages']
        
        missing_model_fields = [field for field in required_fields if field not in user_fields]
        
        if missing_model_fields:
            print(f"❌ Missing model fields: {missing_model_fields}")
            return False
        
        # Test database query
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM users_user;")
            user_count = cursor.fetchone()[0]
            print(f"✅ User model test passed! ({user_count} users in database)")
            
        return True
        
    except Exception as e:
        print(f"❌ User model test failed: {e}")
        return False

def main():
    """Main migration process"""
    print("🚀 Starting Database Migration Process")
    print("=" * 50)
    
    # Step 1: Check current status
    check_migration_status()
    schema_ok, missing_columns = check_database_schema()
    
    if schema_ok:
        print("✅ Schema is already correct!")
        if test_user_model():
            print("🎉 Migration process complete - everything is working!")
            return True
    
    # Step 2: Try migration reset and reapply
    print("\n📋 Schema needs fixing. Attempting migration reset...")
    
    if reset_users_migration():
        if apply_stripe_migration():
            # Check if migration worked
            schema_ok, _ = check_database_schema()
            if schema_ok and test_user_model():
                print("🎉 Migration completed successfully!")
                return True
            else:
                print("⚠️ Migration applied but schema still incorrect")
    
    # Step 3: Manual fix if migration fails
    print("\n🔧 Migration approach failed. Applying manual schema fix...")
    
    if manual_schema_fix():
        # Mark migration as applied
        run_django_command(
            ['migrate', 'users', '0003_stripe_integration', '--fake'],
            "Marking Stripe migration as applied"
        )
        
        if test_user_model():
            print("🎉 Manual schema fix completed successfully!")
            return True
        else:
            print("❌ Manual fix applied but testing failed")
    
    print("❌ Migration process failed")
    return False

if __name__ == '__main__':
    success = main()
    
    if success:
        print("\n✅ Database migration completed successfully!")
        print("🎯 User registration should now work properly!")
    else:
        print("\n❌ Database migration failed!")
        print("🔧 Manual intervention may be required")
