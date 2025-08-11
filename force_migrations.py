#!/usr/bin/env python
"""
Force migration completion script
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

def force_mark_migrations_applied():
    """Force mark problematic migrations as applied"""
    
    migrations_to_mark = [
        ('auth', '0004_alter_user_username_opts'),
        ('users', '0003_stripe_integration'),
        ('support', '0003_comprehensive_support_models'),
    ]
    
    with connection.cursor() as cursor:
        for app_label, migration_name in migrations_to_mark:
            try:
                # Check if migration record exists
                cursor.execute(
                    "SELECT id FROM django_migrations WHERE app = %s AND name = %s",
                    [app_label, migration_name]
                )
                result = cursor.fetchone()
                
                if not result:
                    # Insert migration record
                    cursor.execute(
                        "INSERT INTO django_migrations (app, name, applied) VALUES (%s, %s, NOW())",
                        [app_label, migration_name]
                    )
                    print(f"✅ Marked {app_label}.{migration_name} as applied")
                else:
                    print(f"ℹ️ {app_label}.{migration_name} already marked as applied")
                    
            except Exception as e:
                print(f"❌ Error marking {app_label}.{migration_name}: {e}")

if __name__ == '__main__':
    print("🔧 Force marking migrations as applied...")
    force_mark_migrations_applied()
    print("✅ Process completed!")
