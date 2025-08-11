#!/usr/bin/env python
import os
import sys
import django

# Add the project root to the Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend_project.settings')
django.setup()

try:
    from support.models import SupportTicket, FAQ, Feedback, ReferralCode
    print("✅ All support models imported successfully")
    
    # Test model creation (don't save to avoid database errors)
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    print("✅ Support app is ready for migrations")
    
    # Try to run makemigrations programmatically
    from django.core.management import call_command
    from io import StringIO
    
    out = StringIO()
    try:
        call_command('makemigrations', 'support', verbosity=2, stdout=out)
        print("✅ Migrations created successfully:")
        print(out.getvalue())
    except Exception as e:
        print(f"❌ Error creating migrations: {e}")
        print("Output:", out.getvalue())
        
except Exception as e:
    print(f"❌ Error importing models: {e}")
    import traceback
    traceback.print_exc()
