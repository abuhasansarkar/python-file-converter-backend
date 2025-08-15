#!/usr/bin/env python
"""
Quick schema verification after migration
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

print("🔍 Checking database schema after migration...")

with connection.cursor() as cursor:
    cursor.execute(
        """
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns 
        WHERE table_name = 'users_user'
        AND column_name IN ('stripe_customer_id', 'subscription_status', 'bonus_pages')
        ORDER BY column_name;
        """
    )

    columns = cursor.fetchall()

    if columns:
        print("✅ User subscription columns found:")
        for column_name, data_type, is_nullable in columns:
            nullable = "NULL" if is_nullable == "YES" else "NOT NULL"
            print(f"  • {column_name:<20} {data_type:<15} {nullable}")

        print("\n🎉 Migration appears successful!")

        # Test a simple query
        cursor.execute("SELECT COUNT(*) FROM users_user;")
        user_count = cursor.fetchone()[0]
        print(f"📊 Total users in database: {user_count}")

    else:
        print("❌ Expected columns not found - migration may have failed")

        # Show all columns
        cursor.execute(
            """
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'users_user'
            ORDER BY ordinal_position;
            """
        )
        all_columns = [row[0] for row in cursor.fetchall()]
        print(f"📋 Available columns: {', '.join(all_columns)}")
