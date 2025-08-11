@echo off
echo Starting Django migration process...
cd /d "d:\AbuHasan\AI-Project\new-file-converter\backend"

echo.
echo Checking migration status before applying...
"D:/AbuHasan/AI-Project/new-file-converter/backend/.venv/Scripts/python.exe" manage.py showmigrations

echo.
echo Applying all pending migrations...
"D:/AbuHasan/AI-Project/new-file-converter/backend/.venv/Scripts/python.exe" manage.py migrate --verbosity=2

echo.
echo Checking migration status after applying...
"D:/AbuHasan/AI-Project/new-file-converter/backend/.venv/Scripts/python.exe" manage.py showmigrations

echo.
echo Migration process completed!
echo.
pause
