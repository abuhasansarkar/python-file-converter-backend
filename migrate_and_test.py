#!/usr/bin/env python
import os
import sys
import django
from pathlib import Path

# Add the project directory to Python path
sys.path.append(r'd:\AbuHasan\AI-Project\new-file-converter\backend')

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend_project.settings')
django.setup()

from django.core.management import call_command
from django.db import connection

def test_database_connection():
    """Test if database connection works"""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            print(f"✅ Database connection successful: {result}")
            return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

def apply_migrations():
    """Apply all pending migrations"""
    try:
        print("📋 Checking migration status...")
        call_command('showmigrations', verbosity=2)
        
        print("\n🔄 Applying migrations...")
        call_command('migrate', verbosity=2)
        
        print("\n✅ Migrations applied successfully!")
        
        print("\n📋 Final migration status:")
        call_command('showmigrations', verbosity=1)
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    print("🚀 Starting migration process...\n")
    
    if test_database_connection():
        apply_migrations()
    else:
        print("Cannot proceed with migrations due to database connection issues.")
