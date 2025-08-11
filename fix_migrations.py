#!/usr/bin/env python
"""
Migration reset and application script
Handles migration dependency issues and applies all pending migrations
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

from django.core.management import call_command
from django.db import connection

def reset_and_apply_migrations():
    """Reset and apply all migrations"""
    print("🔄 Starting migration reset and application process...")
    
    try:
        # First, try to apply migrations normally
        print("📋 Checking current migration status...")
        call_command('showmigrations', verbosity=2)
        
        print("\n🔧 Attempting to apply all pending migrations...")
        call_command('migrate', verbosity=2)
        
        print("\n✅ Migration application completed!")
        
        # Show final status
        print("\n📊 Final migration status:")
        call_command('showmigrations')
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")
        
        # Try alternative approaches
        print("\n🔄 Trying alternative migration approach...")
        try:
            # Try fake-initial for problematic apps
            print("Attempting fake-initial for auth...")
            call_command('migrate', 'auth', '--fake-initial', verbosity=1)
            
            print("Attempting fake-initial for users...")
            call_command('migrate', 'users', '--fake-initial', verbosity=1)
            
            print("Attempting fake-initial for support...")
            call_command('migrate', 'support', '--fake-initial', verbosity=1)
            
            # Now try regular migration
            print("Applying remaining migrations...")
            call_command('migrate', verbosity=2)
            
            print("✅ Alternative migration approach successful!")
            
        except Exception as e2:
            print(f"❌ Alternative approach also failed: {e2}")
            print("\n🔍 Database connection info:")
            with connection.cursor() as cursor:
                cursor.execute("SELECT version();")
                version = cursor.fetchone()
                print(f"PostgreSQL version: {version[0]}")
            
            return False
    
    return True

if __name__ == '__main__':
    success = reset_and_apply_migrations()
    if success:
        print("\n🎉 Migration process completed successfully!")
        print("🚀 Your database is now ready for Django server!")
    else:
        print("\n⚠️ Migration process encountered issues.")
        print("🔧 You may need to manually check migration files.")
