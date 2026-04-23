from datetime import date, timedelta
from io import BytesIO

from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import Client, RequestFactory, TestCase
from openpyxl import Workbook

from attendance.models import StudentAttendanceSummary
from courses.models import Course, Enrollment
from performance.models import CGPA
from spms.services import import_workbook, refresh_student_metrics
from spms.web_views import dashboard_view
from students.models import Student
from users.models import CustomUser


def build_valid_workbook():
    workbook = Workbook()
    users = workbook.active
    users.title = 'users'
    users.append(['username', 'email', 'first_name', 'last_name', 'role', 'password', 'phone', 'college_name', 'is_active'])
    users.append(['parent_demo', 'parent@example.com', 'Parent', 'Demo', 'parent', 'pass1234', '', 'Demo College', 'TRUE'])
    users.append(['teacher_demo', 'teacher@example.com', 'Teacher', 'Demo', 'teacher', 'pass1234', '', 'Demo College', 'TRUE'])

    students = workbook.create_sheet('students')
    students.append(['enrollment_id', 'first_name', 'last_name', 'email', 'phone', 'date_of_birth', 'parent_username', 'program', 'specialization', 'admission_year', 'current_semester', 'status'])
    students.append(['E001', 'Asha', 'Patel', 'asha@example.com', '9876543210', '2004-01-15', 'parent_demo', 'B.Tech', 'Computer Science', 2023, 3, 'active'])

    courses = workbook.create_sheet('courses')
    courses.append(['code', 'name', 'description', 'course_type', 'credits', 'semester', 'program', 'instructor_username'])
    courses.append(['CS201', 'Algorithms', 'Core algorithms course', 'core', 4, 3, 'B.Tech', 'teacher_demo'])

    enrollments = workbook.create_sheet('enrollments')
    enrollments.append(['enrollment_id', 'course_code', 'semester', 'status'])
    enrollments.append(['E001', 'CS201', 3, 'enrolled'])

    attendance = workbook.create_sheet('attendance')
    attendance.append(['enrollment_id', 'course_code', 'date', 'status', 'semester', 'notes'])
    base_date = date(2026, 1, 10)
    attendance.append(['E001', 'CS201', base_date.isoformat(), 'present', 3, ''])
    attendance.append(['E001', 'CS201', (base_date + timedelta(days=1)).isoformat(), 'present', 3, ''])
    attendance.append(['E001', 'CS201', (base_date + timedelta(days=2)).isoformat(), 'present', 3, ''])
    attendance.append(['E001', 'CS201', (base_date + timedelta(days=3)).isoformat(), 'absent', 3, ''])

    marks = workbook.create_sheet('marks')
    marks.append(['enrollment_id', 'course_code', 'semester', 'internal_marks', 'exam_marks'])
    marks.append(['E001', 'CS201', 3, 32, 44])

    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    stream.name = 'spms_import.xlsx'
    return stream


def build_invalid_workbook():
    stream = build_valid_workbook()
    workbook = Workbook()
    users = workbook.active
    users.title = 'users'
    users.append(['username', 'email', 'first_name', 'last_name', 'role', 'password'])
    users.append(['parent_demo', 'parent@example.com', 'Parent', 'Demo', 'parent', 'pass1234'])
    workbook.create_sheet('students')
    workbook['students'].append(['enrollment_id', 'first_name', 'last_name', 'email', 'program', 'admission_year', 'current_semester', 'status', 'parent_username'])
    workbook['students'].append(['E999', 'Broken', 'Student', 'broken@example.com', 'B.Tech', 2023, 3, 'active', 'missing_parent'])
    workbook.create_sheet('courses')
    workbook['courses'].append(['code', 'name', 'course_type', 'credits', 'semester', 'program', 'instructor_username'])
    workbook['courses'].append(['CS999', 'Broken Course', 'core', 4, 3, 'B.Tech', 'missing_teacher'])
    workbook.create_sheet('enrollments')
    workbook['enrollments'].append(['enrollment_id', 'course_code', 'semester', 'status'])
    workbook['enrollments'].append(['E999', 'CS999', 3, 'enrolled'])
    workbook.create_sheet('attendance')
    workbook['attendance'].append(['enrollment_id', 'course_code', 'date', 'status', 'semester'])
    workbook['attendance'].append(['E999', 'CS999', '2026/01/10', 'present', 3])
    workbook.create_sheet('marks')
    workbook['marks'].append(['enrollment_id', 'course_code', 'semester', 'internal_marks', 'exam_marks'])
    workbook['marks'].append(['E999', 'CS999', 3, 20, 30])

    bad_stream = BytesIO()
    workbook.save(bad_stream)
    bad_stream.seek(0)
    bad_stream.name = 'spms_invalid.xlsx'
    return bad_stream


class WorkbookImportTests(TestCase):
    def test_import_workbook_creates_records_and_metrics(self):
        result = import_workbook(build_valid_workbook())

        self.assertTrue(result.success)
        self.assertEqual(result.created['students'], 1)
        self.assertEqual(Student.objects.count(), 1)
        self.assertEqual(Enrollment.objects.count(), 1)
        self.assertEqual(Course.objects.count(), 1)
        self.assertTrue(StudentAttendanceSummary.objects.filter(student__enrollment_id='E001').exists())
        self.assertTrue(CGPA.objects.filter(student__enrollment_id='E001').exists())

    def test_invalid_workbook_reports_errors_without_writing(self):
        result = import_workbook(build_invalid_workbook())

        self.assertFalse(result.success)
        self.assertGreaterEqual(len(result.errors), 2)
        self.assertEqual(Student.objects.count(), 0)


class WebFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.parent = CustomUser.objects.create_user(
            username='parent1',
            password='pass1234',
            email='parent1@example.com',
            role='parent',
            first_name='Parent',
            last_name='One',
        )
        cls.other_parent = CustomUser.objects.create_user(
            username='parent2',
            password='pass1234',
            email='parent2@example.com',
            role='parent',
            first_name='Parent',
            last_name='Two',
        )
        cls.admin = CustomUser.objects.create_user(
            username='admin1',
            password='pass1234',
            email='admin1@example.com',
            role='admin',
            first_name='Admin',
            last_name='One',
        )
        cls.teacher = CustomUser.objects.create_user(
            username='teacher1',
            password='pass1234',
            email='teacher1@example.com',
            role='teacher',
            first_name='Teacher',
            last_name='One',
        )
        cls.student = Student.objects.create(
            enrollment_id='E100',
            first_name='Riya',
            last_name='Shah',
            email='riya@example.com',
            parent=cls.parent,
            program='B.Tech',
            specialization='AI',
            admission_year=2023,
            current_semester=3,
            status='active',
        )
        course = Course.objects.create(
            code='CS301',
            name='Data Visualization',
            course_type='elective',
            credits=3,
            semester=3,
            program='B.Tech',
            instructor=cls.teacher,
        )
        Enrollment.objects.create(student=cls.student, course=course, semester=3, status='enrolled')
        from attendance.models import AttendanceRecord
        from performance.models import CoursePerformance

        AttendanceRecord.objects.create(student=cls.student, course=course, date=date(2026, 2, 1), status='present', semester=3)
        AttendanceRecord.objects.create(student=cls.student, course=course, date=date(2026, 2, 2), status='absent', semester=3)
        CoursePerformance.objects.create(student=cls.student, course=course, semester=3, internal_marks=28, exam_marks=36)
        refresh_student_metrics(cls.student)

    def setUp(self):
        self.factory = RequestFactory()

    def build_request(self, path, user):
        request = self.factory.get(path)
        SessionMiddleware(lambda req: None).process_request(request)
        request.session.save()
        request.user = user
        setattr(request, '_messages', FallbackStorage(request))
        return request

    def test_parent_dashboard_shows_linked_student(self):
        request = self.build_request('/dashboard/', self.parent)
        response = dashboard_view(request)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Riya Shah', response.content)

    def test_parent_cannot_access_admin_panel(self):
        client = Client()
        self.assertTrue(client.login(username='parent1', password='pass1234'))
        response = client.get('/admin-panel/')
        self.assertEqual(response.status_code, 403)

    def test_api_login_returns_token(self):
        client = Client()
        response = client.post('/api/users/login/', {'username': 'admin1', 'password': 'pass1234'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.json())

    def test_unlinked_parent_sees_empty_dashboard(self):
        request = self.build_request('/dashboard/', self.other_parent)
        response = dashboard_view(request)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'No student linked yet', response.content)
