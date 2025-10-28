@echo off
cd /d "%~dp0"
echo Setting up SumTube for local development...
echo.

REM Check if .env file exists
if not exist ".env" (
    echo ERROR: .env file not found!
    echo.
    echo Please create a .env file with your OpenAI API key:
    echo OPENAI_API_KEY=sk-proj-your-actual-key-here
    echo.
    pause
    exit /b 1
)

echo .env file found ✓
echo.

REM Run migrations
echo Running database migrations...
.\venv\Scripts\python.exe manage.py migrate
echo.

REM Start server
echo Starting development server...
echo.
echo Your SumTube app will be available at: http://127.0.0.1:8000
echo Press Ctrl+C to stop the server
echo.
.\venv\Scripts\python.exe manage.py runserver
pause
