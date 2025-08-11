#!/usr/bin/env python
"""
Complete database setup and migration script
"""
import os
import sys
import django
from pathlib import Path
import subprocess

# Add the project directory to Python path
sys.path.append(str(Path(__file__).resolve().parent))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend_project.settings')
django.setup()

from django.core.management import execute_from_command_line
from django.db import connection

def run_command(cmd, description):
    """Run a shell command"""
    try:
        print(f"🔧 {description}...")
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=Path(__file__).parent)
        
        if result.returncode == 0:
            print(f"✅ {description} - Success")
            if result.stdout.strip():
                print(f"Output: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ {description} - Failed")
            if result.stderr.strip():
                print(f"Error: {result.stderr.strip()}")
            if result.stdout.strip():
                print(f"Output: {result.stdout.strip()}")
            return False
    except Exception as e:
        print(f"❌ {description} - Exception: {e}")
        return False

def setup_database():
    """Complete database setup"""
    
    print("🚀 Complete Database Setup")
    print("=" * 50)
    
    # Step 1: Check current status
    print("\n1️⃣ Checking current database status...")
    
    commands = [
        (".venv\\Scripts\\python.exe manage.py showmigrations", "Show current migration status"),
        (".venv\\Scripts\\python.exe manage.py makemigrations", "Create any missing migrations"),
        (".venv\\Scripts\\python.exe manage.py migrate auth", "Apply auth migrations"),
        (".venv\\Scripts\\python.exe manage.py migrate contenttypes", "Apply contenttypes migrations"),
        (".venv\\Scripts\\python.exe manage.py migrate sessions", "Apply sessions migrations"),
        (".venv\\Scripts\\python.exe manage.py migrate admin", "Apply admin migrations"),
        (".venv\\Scripts\\python.exe manage.py migrate users", "Apply users migrations"),
        (".venv\\Scripts\\python.exe manage.py migrate conversions", "Apply conversions migrations"),
        (".venv\\Scripts\\python.exe manage.py migrate support", "Apply support migrations"),
        (".venv\\Scripts\\python.exe manage.py migrate payments", "Apply payments migrations"),
    ]
    
    for cmd, desc in commands:
        run_command(cmd, desc)
    
    # Final verification
    print("\n🔍 Final verification...")
    run_command(".venv\\Scripts\\python.exe check_database_tables.py", "Check created tables")

if __name__ == '__main__':
    setup_database()
    
    print("\n✅ Database setup completed!")
    print("🎯 Try testing user registration now!")
