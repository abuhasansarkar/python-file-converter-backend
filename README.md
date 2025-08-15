# Backend Setup

This project uses Django 5 with PostgreSQL only (no SQLite fallback). A custom User model (email login) and core apps (users, conversions, payments, support) are included.

## Requirements
- Python 3.13
- PostgreSQL 14+ running locally or accessible

## Environment Variables
Create a `.env` file (never commit real secrets) based on `.env.example`:
```
SECRET_KEY=change-me
DEBUG=1
ALLOWED_HOSTS=localhost,127.0.0.1
TIME_ZONE=UTC
POSTGRES_DB=file_converter
POSTGRES_USER=fc_user
POSTGRES_PASSWORD=fc_password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

## Database Setup
1. Create role and database in PostgreSQL:
```
CREATE ROLE fc_user WITH LOGIN PASSWORD 'fc_password';
CREATE DATABASE file_converter OWNER fc_user;
GRANT ALL PRIVILEGES ON DATABASE file_converter TO fc_user;
```
2. (Optional) Adjust password / names for production.

## Install & Run
```
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt  # (generate if needed: pip freeze > requirements.txt)
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
celery -A backend_project worker -l info  # optional: run background tasks
```

## Apps / Models
- users: Custom User
- conversions: UploadedFile, Conversion
- payments: Payment (placeholder)
- support: SupportTicket

## Notes
If required env vars for PostgreSQL are missing, startup will raise ImproperlyConfigured.
