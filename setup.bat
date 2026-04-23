@echo off
REM SPMS Setup Script for Windows

echo.
echo ==========================================
echo SPMS - Student Progress Monitoring System
echo Initial Setup Script
echo ==========================================
echo.

REM Check Python version
echo Checking Python version...
python --version

REM Create virtual environment
echo.
echo Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo.
echo Installing dependencies...
pip install -r requirements.txt

REM Create logs directory
echo.
echo Creating logs directory...
if not exist "logs" mkdir logs

REM Run migrations
echo.
echo Running migrations...
python manage.py makemigrations
python manage.py migrate

echo.
echo ==========================================
echo Setup complete!
echo ==========================================
echo.
echo Next steps:
echo 1. Create a superuser: python manage.py createsuperuser
echo 2. Run the server: python manage.py runserver
echo 3. Access admin panel: http://localhost:8000/admin
echo.
pause
