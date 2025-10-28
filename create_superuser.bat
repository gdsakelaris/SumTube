@echo off
cd /d "%~dp0"
echo Creating a superuser account...
.\venv\Scripts\python.exe manage.py createsuperuser
pause



