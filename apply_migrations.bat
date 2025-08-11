@echo off
cd /d "d:\AbuHasan\AI-Project\new-file-converter\backend"

echo Applying Django migrations...
".venv\Scripts\python.exe" manage.py migrate --verbosity=2

echo.
echo Checking migration status...
".venv\Scripts\python.exe" manage.py showmigrations

echo.
echo Migration process completed.
pause
