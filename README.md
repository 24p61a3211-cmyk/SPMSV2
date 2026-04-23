# SPMS - Student Progress Monitoring System (India)

A comprehensive Django web application for monitoring student progress in Indian colleges. Tracks attendance, grades, and predicts at-risk students based on attendance and academic performance.

## Features

### For Teachers
- Dashboard with assigned courses
- Bulk upload attendance records (CSV)
- Bulk upload marks/grades (CSV)
- View class-wide attendance overview
- Monitor student performance

### For Parents
- View child's CGPA and semester performance
- Monitor attendance percentage by course
- Receive risk alerts (attendance, academic)
- Track course-wise grades and progress trends

### For Admins
- User management (create teachers, parents, students)
- Course management and curriculum setup
- College and academic calendar configuration
- Dashboard with system-wide statistics
- Intervention tracking for at-risk students

### Core Features
- **Attendance Tracking**: Daily attendance recording with automatic risk flagging
- **Risk Prediction**: 
  - CRITICAL: <60% attendance or CGPA <5.0
  - HIGH: 60-74% attendance or CGPA 5.0-5.9
  - MEDIUM: 75-79% attendance
  - GOOD: 80%+ or CGPA 8.0+
- **CGPA Calculation**: 10-point scale used in Indian universities
- **Email Notifications**: Alert parents when students enter risk zones
- **Reports & Analytics**: Attendance, academic, and risk summary reports

## Installation

### Prerequisites
- Python 3.8+
- pip (Python package manager)
- SQLite3 (included with Python)

### Setup Steps

1. **Clone the repository** (or navigate to the project folder)
   ```bash
   cd c:\Users\Pavan\SMPSV2
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**
   - **Windows (PowerShell)**:
     ```bash
     .\venv\Scripts\Activate.ps1
     ```
   - **Windows (CMD)**:
     ```bash
     venv\Scripts\activate
     ```
   - **Mac/Linux**:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Create logs directory** (optional, for logs)
   ```bash
   mkdir logs
   ```

6. **Run migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

7. **Create a superuser (admin account)**
   ```bash
   python manage.py createsuperuser
   ```
   Follow the prompts to create an admin user.

8. **Run the development server**
   ```bash
   python manage.py runserver
   ```

   The application will be available at `http://127.0.0.1:8000/`

## Usage

### Access the Admin Panel
- Navigate to: `http://127.0.0.1:8000/admin/`
- Log in with the superuser credentials created above
- Create:
  - Courses (via Courses app)
  - Students (via Students app)
  - Users (Teachers, Parents) with appropriate roles
  - Assign students to courses (via Enrollments)

### API Endpoints

#### Authentication
- **POST** `/api/users/login/` - Login and get auth token
- **POST** `/api/users/logout/` - Logout
- **GET** `/api/users/me/` - Get current user profile

#### Students
- **GET** `/api/students/` - List all students
- **GET** `/api/students/{id}/` - Get student details
- **GET** `/api/students/at_risk/` - Get students at risk
- **GET** `/api/students/by_semester/?semester=3` - Get students by semester

#### Attendance
- **GET** `/api/attendance/records/` - Get attendance records
- **POST** `/api/attendance/records/bulk_upload/` - Bulk upload attendance
- **GET** `/api/attendance/summaries/` - Get attendance summaries by student

#### Performance
- **GET** `/api/performance/courses/` - Get course performance
- **POST** `/api/performance/courses/bulk_upload/` - Bulk upload marks/grades
- **GET** `/api/performance/cgpa/?student_id=1` - Get student CGPA

#### Risks
- **GET** `/api/risks/risks/` - Get all risks
- **GET** `/api/risks/risks/critical_risks/` - Get critical risks
- **POST** `/api/risks/interventions/` - Create intervention record

#### Teachers
- **GET** `/api/teachers/dashboard/my_courses/` - Get teacher's courses
- **POST** `/api/teachers/dashboard/upload_attendance_csv/` - Upload attendance CSV
- **POST** `/api/teachers/dashboard/upload_marks_csv/` - Upload marks CSV

#### Parents
- **GET** `/api/parents/dashboard/my_children/` - Get assigned children
- **GET** `/api/parents/dashboard/child_performance/?student_id=1` - Get child's performance
- **GET** `/api/parents/dashboard/child_attendance/?student_id=1` - Get child's attendance

#### Reports
- **GET** `/api/reports/attendance_report/?semester=3` - Attendance report
- **GET** `/api/reports/academic_report/?semester=3` - Academic report
- **GET** `/api/reports/risk_report/` - Risk summary
- **GET** `/api/reports/student_progress_report/?student_id=1` - Student progress

## Project Structure

```
SMPSV2/
├── manage.py                  # Django CLI
├── requirements.txt           # Python dependencies
├── README.md                  # This file
├── db.sqlite3                 # Database (auto-generated)
├── spms/                      # Main Django project
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── users/                     # User authentication & management
│   ├── models.py
│   ├── views.py
│   ├── serializers.py
│   └── urls.py
├── students/                  # Student data management
│   ├── models.py
│   ├── views.py
│   ├── serializers.py
│   └── urls.py
├── courses/                   # Course management
│   ├── models.py
│   ├── views.py
│   ├── serializers.py
│   └── urls.py
├── attendance/                # Attendance tracking
│   ├── models.py
│   ├── views.py
│   ├── serializers.py
│   └── urls.py
├── performance/               # Grades & CGPA
│   ├── models.py
│   ├── views.py
│   ├── serializers.py
│   └── urls.py
├── risks/                     # Risk management & interventions
│   ├── models.py
│   ├── views.py
│   ├── serializers.py
│   └── urls.py
├── teachers/                  # Teacher features
│   ├── views.py
│   └── urls.py
├── parents/                   # Parent features
│   ├── views.py
│   └── urls.py
├── admin_panel/               # Admin features
│   ├── views.py
│   └── urls.py
├── notifications/             # Email & in-app notifications
│   ├── models.py
│   ├── views.py
│   ├── utils.py
│   └── urls.py
├── reports/                   # Analytics & reports
│   ├── views.py
│   └── urls.py
├── templates/                 # HTML templates
├── static/                    # CSS, JS, images
└── logs/                      # Application logs
```

## Data Model Overview

### Core Entities
- **Student**: Enrollment ID, name, program, semester, CGPA, status
- **Course**: Code, name, credits, type (core/elective/lab), semester
- **Enrollment**: Student-course mapping per semester
- **User**: Customized auth user with roles (teacher, parent, admin, student)

### Academic Data
- **CoursePerformance**: Internal marks, exam marks, grade (A1-F), GPA per student-course
- **SemesterGPA**: Calculated GPA for each semester
- **CGPA**: Cumulative GPA across all semesters

### Attendance Data
- **AttendanceRecord**: Daily attendance (present/absent/leave)
- **CourseAttendanceStats**: Aggregate attendance % per student-course
- **StudentAttendanceSummary**: Overall attendance % per semester with risk level

### Risk Management
- **StudentRisk**: Tracks attendance, academic, conduct risks
- **StudentIntervention**: Records actions taken for at-risk students

### Communication
- **Notification**: In-app alerts for risks, interventions
- **EmailLog**: Log of email notifications sent

## Configuration

### Email Setup (Optional)
To enable email notifications, update `spms/settings.py`:

```python
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your_email@gmail.com'
EMAIL_HOST_PASSWORD = 'your_app_password'  # Use app-specific password for Gmail
```

## Testing

### Seed Test Data
To populate the database with sample data:

```bash
python manage.py shell
```

Then run:
```python
# Example: Create a test student
from students.models import Student
Student.objects.create(
    enrollment_id='E001',
    first_name='John',
    last_name='Doe',
    email='john@example.com',
    program='B.Tech',
    admission_year=2023,
    current_semester=3,
    cgpa=7.5
)
```

### Run Tests
```bash
python manage.py test
```

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'django'"
**Solution**: Ensure your virtual environment is activated and dependencies are installed:
```bash
pip install -r requirements.txt
```

### Issue: "No such table: students_student"
**Solution**: Run migrations:
```bash
python manage.py makemigrations
python manage.py migrate
```

### Issue: Port 8000 already in use
**Solution**: Use a different port:
```bash
python manage.py runserver 8001
```

## Next Steps

### For Production Deployment
1. Set `DEBUG = False` in `settings.py`
2. Use PostgreSQL instead of SQLite
3. Set up proper email backend with Gmail/SMTP
4. Configure SECRET_KEY via environment variables
5. Set up HTTPS/SSL
6. Deploy to cloud platform (AWS, Azure, Heroku, etc.)

### For Enhanced Features
1. **Frontend**: Build React UI for better UX
2. **Mobile App**: Flutter/React Native mobile app
3. **Advanced Analytics**: ML-based risk prediction
4. **Integrations**: SMS notifications, LMS integration
5. **Multi-college Support**: Multi-tenancy for multiple colleges

## Support & Documentation

For more information about Django:
- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)

For Indian college standards:
- [UGC Guidelines](https://ugc.ac.in/)
- [CBCS Framework](https://ugc.ac.in/cbcs.html)

## License
This project is created for educational purposes. Modify and distribute as needed for your institution.

## Contact
For issues, questions, or contributions, please reach out to the development team.
