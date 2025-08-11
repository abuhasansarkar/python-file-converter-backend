#!/usr/bin/env python
"""
Check database schema for users_user table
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

def check_user_table_schema():
    """Check the actual schema of the users_user table"""
    
    with connection.cursor() as cursor:
        # Get table schema
        cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = 'users_user'
            ORDER BY ordinal_position;
        """)
        
        columns = cursor.fetchall()
        
        print("📋 Current users_user table schema:")
        print("=" * 50)
        for column_name, data_type, is_nullable in columns:
            nullable = "NULL" if is_nullable == "YES" else "NOT NULL"
            print(f"  {column_name:<25} {data_type:<15} {nullable}")
        
        print("=" * 50)
        
        # Check specifically for Stripe columns
        stripe_columns = ['stripe_customer_id', 'subscription_status', 'referral_code']
        missing_columns = []
        
        existing_columns = [col[0] for col in columns]
        
        for stripe_col in stripe_columns:
            if stripe_col not in existing_columns:
                missing_columns.append(stripe_col)
        
        if missing_columns:
            print(f"❌ Missing Stripe columns: {', '.join(missing_columns)}")
        else:
            print("✅ All Stripe columns are present")
        
        return missing_columns

if __name__ == '__main__':
    print("🔍 Checking users_user table schema...")
    missing = check_user_table_schema()
    
    if missing:
        print(f"\n⚠️ Migration 0003_stripe_integration was marked as applied but didn't actually create the columns!")
        print("📝 Need to manually apply the migration or recreate it.")
    else:
        print("\n✅ Schema is correct!")
