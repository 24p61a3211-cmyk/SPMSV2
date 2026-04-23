"""
SPMS Verification Script
Checks the installation and setup of the SPMS application.
"""

import os
import sys
import django
from pathlib import Path


def check_environment():
    """Check Python and Django environment."""
    print("\n" + "=" * 60)
    print("SPMS VERIFICATION SCRIPT")
    print("=" * 60)
    
    print("\n1. Checking Python version...")
    print(f"   Python {sys.version}")
    print(f"   Executable: {sys.executable}")
    
    print("\n2. Checking Django installation...")
    try:
        import django
        print(f"   ✓ Django {django.get_version()} installed")
    except ImportError:
        print("   ✗ Django not installed!")
        return False
    
    return True


def check_project_structure():
    """Check if all required project files exist."""
    print("\n3. Checking project structure...")
    
    required_files = [
        'manage.py',
        'spms/settings.py',
        'spms/urls.py',
        'requirements.txt',
        'README.md',
    ]
    
    required_dirs = [
        'users',
        'students',
        'courses',
        'attendance',
        'performance',
        'risks',
        'teachers',
        'parents',
        'notifications',
        'reports',
        'templates',
        'static',
    ]
    
    all_exist = True
    for file in required_files:
        if os.path.exists(file):
            print(f"   ✓ {file}")
        else:
            print(f"   ✗ {file} MISSING")
            all_exist = False
    
    for dir in required_dirs:
        if os.path.isdir(dir):
            print(f"   ✓ {dir}/")
        else:
            print(f"   ✗ {dir}/ MISSING")
            all_exist = False
    
    return all_exist


def check_django_apps():
    """Check if all Django apps are properly configured."""
    print("\n4. Checking Django apps configuration...")
    
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'spms.settings')
    django.setup()
    
    from django.apps import apps
    from django.conf import settings
    
    expected_apps = [
        'django.contrib.admin',
        'django.contrib.auth',
        'django.contrib.contenttypes',
        'django.contrib.sessions',
        'django.contrib.messages',
        'rest_framework',
        'users',
        'students',
        'courses',
        'attendance',
        'performance',
        'risks',
        'teachers',
        'parents',
        'notifications',
        'reports',
    ]
    
    installed_apps = [app.name for app in apps.get_app_configs()]
    
    all_present = True
    for app in expected_apps:
        if app in installed_apps:
            print(f"   ✓ {app}")
        else:
            print(f"   ✗ {app} NOT INSTALLED")
            all_present = False
    
    return all_present


def check_models():
    """Check if all models are properly defined."""
    print("\n5. Checking models...")
    
    models_to_check = [
        ('users', 'CustomUser'),
        ('students', 'Student'),
        ('courses', 'Course'),
        ('courses', 'Enrollment'),
        ('attendance', 'AttendanceRecord'),
        ('attendance', 'StudentAttendanceSummary'),
        ('performance', 'CoursePerformance'),
        ('performance', 'SemesterGPA'),
        ('performance', 'CGPA'),
        ('risks', 'StudentRisk'),
        ('risks', 'StudentIntervention'),
        ('notifications', 'Notification'),
        ('notifications', 'EmailLog'),
    ]
    
    all_present = True
    for app, model_name in models_to_check:
        try:
            from django.apps import apps
            model = apps.get_model(app, model_name)
            print(f"   ✓ {app}.{model_name}")
        except Exception as e:
            print(f"   ✗ {app}.{model_name} - {str(e)}")
            all_present = False
    
    return all_present


def check_database():
    """Check if database migrations are up to date."""
    print("\n6. Checking database setup...")
    
    try:
        from django.core.management import call_command
        from django.db import connection
        
        # Try to connect to database
        connection.ensure_connection()
        print("   ✓ Database connection successful")
        
        # Check if migrations are applied
        from django.db.migrations.executor import MigrationExecutor
        executor = MigrationExecutor(connection)
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
        
        if plan:
            print(f"   ⚠ {len(plan)} unapplied migrations found")
            print("   Run: python manage.py migrate")
            return False
        else:
            print("   ✓ All migrations applied")
            return True
    except Exception as e:
        print(f"   ⚠ Database check - {str(e)}")
        print("   Run: python manage.py migrate")
        return False


def check_dependencies():
    """Check if all required Python packages are installed."""
    print("\n7. Checking dependencies...")
    
    required_packages = [
        'django',
        'rest_framework',
        'corsheaders',
        'PIL',  # Pillow
    ]
    
    all_installed = True
    for package in required_packages:
        try:
            __import__(package)
            print(f"   ✓ {package}")
        except ImportError:
            print(f"   ✗ {package} NOT INSTALLED")
            all_installed = False
    
    return all_installed


def check_settings():
    """Check Django settings configuration."""
    print("\n8. Checking Django settings...")
    
    from django.conf import settings
    
    checks = [
        ('DEBUG', settings.DEBUG),
        ('SECRET_KEY', bool(settings.SECRET_KEY)),
        ('ALLOWED_HOSTS', bool(settings.ALLOWED_HOSTS)),
        ('DATABASES', bool(settings.DATABASES)),
        ('AUTH_USER_MODEL', settings.AUTH_USER_MODEL == 'users.CustomUser'),
    ]
    
    all_ok = True
    for check_name, result in checks:
        if result:
            print(f"   ✓ {check_name} configured")
        else:
            print(f"   ✗ {check_name} not configured")
            all_ok = False
    
    return all_ok


def main():
    """Run all checks."""
    try:
        # Basic checks
        if not check_environment():
            return False
        
        if not check_project_structure():
            print("\n   ERROR: Project structure incomplete!")
            return False
        
        # Django checks
        if not check_django_apps():
            print("\n   ERROR: Django apps not properly configured!")
            return False
        
        if not check_models():
            print("\n   ERROR: Some models are missing!")
            return False
        
        if not check_dependencies():
            print("\n   WARNING: Some dependencies are missing!")
            print("   Run: pip install -r requirements.txt")
        
        if not check_settings():
            print("\n   ERROR: Django settings not properly configured!")
            return False
        
        # Database check
        check_database()
        
        # Final summary
        print("\n" + "=" * 60)
        print("VERIFICATION COMPLETE")
        print("=" * 60)
        print("\nSetup Instructions:")
        print("1. Activate virtual environment:")
        print("   Windows: venv\\Scripts\\activate")
        print("   Mac/Linux: source venv/bin/activate")
        print("\n2. Install dependencies:")
        print("   pip install -r requirements.txt")
        print("\n3. Run migrations:")
        print("   python manage.py makemigrations")
        print("   python manage.py migrate")
        print("\n4. Create superuser:")
        print("   python manage.py createsuperuser")
        print("\n5. Seed test data (optional):")
        print("   python manage.py seed_data")
        print("\n6. Run development server:")
        print("   python manage.py runserver")
        print("\n7. Access the application:")
        print("   Admin: http://localhost:8000/admin/")
        print("   API: http://localhost:8000/api/")
        print("\n" + "=" * 60)
        
        return True
    
    except Exception as e:
        print(f"\n✗ Verification failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
