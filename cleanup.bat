@echo off
echo Cleaning up test and utility files...

REM Delete test files
if exist test_advanced_api.py del test_advanced_api.py
if exist test_api.py del test_api.py
if exist test_api_endpoints.py del test_api_endpoints.py
if exist test_file_converter_api.py del test_file_converter_api.py
if exist test_migrations.py del test_migrations.py
if exist test_pg_conn.py del test_pg_conn.py
if exist test_stripe_subscription.py del test_stripe_subscription.py
if exist test_support_features.py del test_support_features.py
if exist final_api_test.py del final_api_test.py
if exist simple_test.py del simple_test.py
if exist urllib_test.py del urllib_test.py

REM Delete migration utility scripts
if exist check_migrations.py del check_migrations.py
if exist create_migrations.py del create_migrations.py
if exist fix_migrations.py del fix_migrations.py
if exist force_migrations.py del force_migrations.py
if exist apply_migrations.py del apply_migrations.py
if exist migrate_and_run.py del migrate_and_run.py
if exist migrate_and_test.py del migrate_and_test.py
if exist reset_and_run.py del reset_and_run.py

REM Delete batch files
if exist apply_migrations.bat del apply_migrations.bat
if exist migrate.bat del migrate.bat
if exist runserver.bat del runserver.bat

REM Delete documentation files
if exist "ADVANCED_FEATURES_COMPLETE.md" del "ADVANCED_FEATURES_COMPLETE.md"
if exist "API_STATUS_REPORT.md" del "API_STATUS_REPORT.md"
if exist "MIGRATION_RESOLUTION_COMPLETE.md" del "MIGRATION_RESOLUTION_COMPLETE.md"
if exist "NODE_3_COMPLETION_REPORT.md" del "NODE_3_COMPLETION_REPORT.md"
if exist "NODE_4_COMPLETION_REPORT.md" del "NODE_4_COMPLETION_REPORT.md"
if exist "SECURITY_SUPPORT_COMPLETE.md" del "SECURITY_SUPPORT_COMPLETE.md"
if exist "STRIPE_SUBSCRIPTION_COMPLETE.md" del "STRIPE_SUBSCRIPTION_COMPLETE.md"

REM Delete duplicate env file
if exist .env.example del .env.example

echo Cleanup completed!
pause
