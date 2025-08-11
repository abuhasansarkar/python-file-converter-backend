#!/usr/bin/env python
"""
Check migration status script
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

print("📊 Current Migration Status:")
print("=" * 50)

try:
    call_command('showmigrations', verbosity=1)
except Exception as e:
    print(f"Error checking migrations: {e}")

print("\n" + "=" * 50)
print("✅ Migration status check completed!")
