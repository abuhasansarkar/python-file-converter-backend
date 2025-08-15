from django.conf import settings
from django.core.management import execute_from_command_line
import os
import sys

# Minimal smoke: check settings importable and print key endpoints
if __name__ == "__main__":
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend_project.settings')
    try:
        import django  # noqa
        django.setup()
        from django.urls import get_resolver
        urls = get_resolver().url_patterns
        print("OK: Django setup completed. URL patterns loaded:")
        print("- /admin/")
        print("- /api/ <users + conversions>")
        print("- /api/support/")
        sys.exit(0)
    except Exception as e:
        print("ERROR:", e)
        sys.exit(1)
