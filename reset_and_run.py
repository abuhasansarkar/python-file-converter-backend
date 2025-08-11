#!/usr/bin/env python
"""
Simple migration fix script
"""
import os
import sys
import django
from django.core.management import call_command
from django.db import connection

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend_project.settings')
django.setup()

def reset_migrations():
    """Reset migration state and apply clean migrations"""
    print("🔄 Resetting migration state...")
    
    try:
        # Clear migration history for problematic apps
        with connection.cursor() as cursor:
            # Mark migrations as not applied
            cursor.execute("""
                DELETE FROM django_migrations 
                WHERE app IN ('conversions', 'support', 'users') 
                AND name LIKE '%003%' OR name LIKE '%004%'
            """)
            print("✅ Cleared problematic migration records")
        
        # Apply remaining migrations
        print("🚀 Applying clean migrations...")
        call_command('migrate', '--fake-initial', verbosity=1)
        
        print("✅ Migrations completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def start_server():
    """Start the Django server"""
    print("🌐 Starting Django development server...")
    try:
        call_command('runserver', '8000', use_threading=True)
    except KeyboardInterrupt:
        print("\n⏹️ Server stopped by user")

if __name__ == '__main__':
    if reset_migrations():
        start_server()
    else:
        print("❌ Migration reset failed")
