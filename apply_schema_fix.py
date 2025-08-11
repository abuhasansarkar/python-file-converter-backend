#!/usr/bin/env python
"""
Execute SQL script to fix users table schema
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

def execute_sql_script():
    """Execute the SQL script to fix schema"""
    
    # Read the SQL file
    sql_file_path = Path(__file__).parent / 'fix_users_schema.sql'
    
    try:
        with open(sql_file_path, 'r') as f:
            sql_content = f.read()
        
        print("📜 Loaded SQL script successfully")
        
        # Split by semicolons and execute each statement
        statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip() and not stmt.strip().startswith('--')]
        
        with connection.cursor() as cursor:
            for i, statement in enumerate(statements):
                if statement and not statement.startswith('SELECT'):
                    try:
                        print(f"🔧 Executing statement {i+1}...")
                        cursor.execute(statement)
                        print(f"✅ Statement {i+1} executed successfully")
                    except Exception as e:
                        print(f"⚠️ Statement {i+1} error: {e}")
                        # Continue with other statements
                elif statement.startswith('SELECT'):
                    # Execute verification query
                    print("🔍 Executing verification query...")
                    cursor.execute(statement)
                    results = cursor.fetchall()
                    
                    print("\n📋 Schema verification results:")
                    print("=" * 60)
                    for row in results:
                        column_name, data_type, is_nullable, column_default = row
                        nullable = "NULL" if is_nullable == "YES" else "NOT NULL"
                        default_val = f"DEFAULT {column_default}" if column_default else ""
                        print(f"  {column_name:<20} {data_type:<15} {nullable:<8} {default_val}")
                    print("=" * 60)
        
        print("\n🎉 SQL script execution completed!")
        return True
        
    except Exception as e:
        print(f"❌ Error executing SQL script: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_fixed_schema():
    """Test if the schema fix worked"""
    
    print("\n🧪 Testing fixed schema...")
    
    try:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        # Try to access the new fields
        user_fields = [field.name for field in User._meta.get_fields()]
        stripe_fields = ['stripe_customer_id', 'subscription_status', 'referral_code', 'bonus_pages']
        
        missing_fields = [field for field in stripe_fields if field not in user_fields]
        
        if missing_fields:
            print(f"❌ Still missing model fields: {missing_fields}")
            return False
        
        # Try a simple database query
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*) as user_count,
                       COUNT(stripe_customer_id) as users_with_stripe
                FROM users_user;
            """)
            
            result = cursor.fetchone()
            user_count, stripe_count = result
            
            print(f"✅ Schema test passed!")
            print(f"   Total users: {user_count}")
            print(f"   Users with Stripe data: {stripe_count}")
            
            return True
            
    except Exception as e:
        print(f"❌ Schema test failed: {e}")
        return False

if __name__ == '__main__':
    print("🔧 Fixing Users Table Schema")
    print("=" * 40)
    
    if execute_sql_script():
        if test_fixed_schema():
            print("\n🎉 SUCCESS: Schema fix completed!")
            print("✅ User registration should now work properly!")
        else:
            print("\n⚠️ Schema was updated but testing failed")
    else:
        print("\n❌ Schema fix failed")
