#!/usr/bin/env python
"""
Manually add missing Stripe columns to users_user table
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

def add_missing_stripe_columns():
    """Add missing Stripe columns to users_user table"""
    
    with connection.cursor() as cursor:
        try:
            # Check if columns exist first
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'users_user' 
                AND column_name IN ('stripe_customer_id', 'subscription_status', 'referral_code');
            """)
            
            existing_columns = [row[0] for row in cursor.fetchall()]
            
            # Add stripe_customer_id if not exists
            if 'stripe_customer_id' not in existing_columns:
                cursor.execute("""
                    ALTER TABLE users_user 
                    ADD COLUMN stripe_customer_id VARCHAR(255) NULL;
                """)
                print("✅ Added stripe_customer_id column")
            else:
                print("ℹ️ stripe_customer_id column already exists")
            
            # Add subscription_status if not exists
            if 'subscription_status' not in existing_columns:
                cursor.execute("""
                    ALTER TABLE users_user 
                    ADD COLUMN subscription_status VARCHAR(50) DEFAULT 'free' NOT NULL;
                """)
                print("✅ Added subscription_status column")
            else:
                print("ℹ️ subscription_status column already exists")
            
            # Add referral_code if not exists
            if 'referral_code' not in existing_columns:
                cursor.execute("""
                    ALTER TABLE users_user 
                    ADD COLUMN referral_code VARCHAR(20) NULL;
                """)
                print("✅ Added referral_code column")
            else:
                print("ℹ️ referral_code column already exists")
                
        except Exception as e:
            print(f"❌ Error adding columns: {e}")
            return False
    
    return True

def verify_columns():
    """Verify that all columns were added successfully"""
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns 
            WHERE table_name = 'users_user'
            AND column_name IN ('stripe_customer_id', 'subscription_status', 'referral_code')
            ORDER BY column_name;
        """)
        
        columns = cursor.fetchall()
        
        print("\n📋 Stripe columns verification:")
        print("=" * 60)
        for column_name, data_type, is_nullable, default in columns:
            nullable = "NULL" if is_nullable == "YES" else "NOT NULL"
            default_val = f"DEFAULT {default}" if default else "NO DEFAULT"
            print(f"  {column_name:<20} {data_type:<15} {nullable:<8} {default_val}")
        
        expected_columns = {'stripe_customer_id', 'subscription_status', 'referral_code'}
        found_columns = {col[0] for col in columns}
        
        if expected_columns.issubset(found_columns):
            print("✅ All Stripe columns are present and verified!")
            return True
        else:
            missing = expected_columns - found_columns
            print(f"❌ Still missing columns: {missing}")
            return False

if __name__ == '__main__':
    print("🔧 Adding missing Stripe columns to users_user table...")
    
    if add_missing_stripe_columns():
        print("\n🔍 Verifying columns...")
        if verify_columns():
            print("\n🎉 Schema fix completed successfully!")
        else:
            print("\n❌ Schema fix incomplete!")
    else:
        print("\n❌ Failed to add columns!")
