#!/usr/bin/env python
"""
Migration and server startup script
"""
import os
import sys
import django
from django.core.management import execute_from_command_line, call_command

# Add the project root to the Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend_project.settings')
django.setup()

def main():
    print("🔄 Starting migration process...")
    
    try:
        # Show current migration status
        print("\n📋 Current migration status:")
        call_command('showmigrations', verbosity=1)
        
        # Apply migrations
        print("\n🚀 Applying migrations...")
        call_command('migrate', verbosity=2)
        
        print("\n✅ Migrations completed successfully!")
        
        # Show final status
        print("\n📋 Final migration status:")
        call_command('showmigrations', verbosity=1)
        
        # Start the server
        print("\n🌐 Starting Django development server...")
        call_command('runserver', '8000')
        
    except Exception as e:
        print(f"❌ Error occurred: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    main()
