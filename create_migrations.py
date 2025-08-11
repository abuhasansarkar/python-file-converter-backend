#!/usr/bin/env python
"""
Django management script to create migrations for advanced features
"""
import os
import sys
import django
from django.core.management import execute_from_command_line

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend_project.settings')
    
    try:
        django.setup()
        print("✅ Django setup successful!")
        
        # Try to create migrations
        try:
            from django.core.management.commands.makemigrations import Command as MakeMigrationsCommand
            cmd = MakeMigrationsCommand()
            cmd.handle(verbosity=2, interactive=False, app_labels=['conversions'])
            print("✅ Migrations created successfully!")
        except Exception as e:
            print(f"❌ Error creating migrations: {e}")
        
        # Try to apply migrations
        try:
            from django.core.management.commands.migrate import Command as MigrateCommand
            cmd = MigrateCommand()
            cmd.handle(verbosity=2, interactive=False)
            print("✅ Migrations applied successfully!")
        except Exception as e:
            print(f"❌ Error applying migrations: {e}")
            
    except Exception as e:
        print(f"❌ Django setup failed: {e}")
        
        # Print more details about the error
        import traceback
        traceback.print_exc()
