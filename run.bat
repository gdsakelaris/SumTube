@echo off
cd /d "%~dp0"
echo Setting up SumTube...
.\venv\Scripts\python.exe manage.py migrate
echo.
echo Starting server...
.\venv\Scripts\python.exe manage.py runserver
pause


