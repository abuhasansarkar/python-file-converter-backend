#!/usr/bin/env python
"""
Check what tables exist in the database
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

print("🔍 Checking database tables...")

with connection.cursor() as cursor:
    # Get all tables
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    
    tables = cursor.fetchall()
    
    if tables:
        print("📋 Existing tables:")
        for table in tables:
            print(f"  • {table[0]}")
        
        # Check for users-related tables
        user_tables = [t[0] for t in tables if 'user' in t[0].lower()]
        if user_tables:
            print(f"\n👤 User-related tables: {', '.join(user_tables)}")
        else:
            print("\n❌ No user-related tables found!")
        
        # Check migration table
        migration_tables = [t[0] for t in tables if 'migration' in t[0].lower()]
        if migration_tables:
            print(f"📜 Migration tables: {', '.join(migration_tables)}")
            
            # Check migration records
            cursor.execute("SELECT app, name FROM django_migrations WHERE app = 'users';")
            user_migrations = cursor.fetchall()
            
            if user_migrations:
                print("📊 Applied user migrations:")
                for app, name in user_migrations:
                    print(f"  • {app}.{name}")
            else:
                print("❌ No user migrations found in django_migrations table!")
        
    else:
        print("❌ No tables found in database!")
        print("💡 Database may not be initialized or connection failed")

# Test database connection
try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        print(f"\n✅ Database connection successful")
        print(f"🗄️ PostgreSQL version: {version}")
except Exception as e:
    print(f"\n❌ Database connection failed: {e}")
