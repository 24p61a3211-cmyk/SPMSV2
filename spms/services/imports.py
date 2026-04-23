from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from django.contrib.auth import get_user_model
from django.db import transaction
from openpyxl import load_workbook

from attendance.models import AttendanceRecord
from courses.models import Course, Enrollment
from performance.models import CoursePerformance
from students.models import Student

from .metrics import refresh_students


User = get_user_model()

SHEET_SCHEMAS = {
    'users': {
        'required': ['username', 'email', 'first_name', 'last_name', 'role', 'password'],
        'optional': ['phone', 'college_name', 'is_active'],
    },
    'students': {
        'required': [
            'enrollment_id',
            'first_name',
            'last_name',
            'email',
            'program',
            'admission_year',
            'current_semester',
            'status',
            'parent_username',
        ],
        'optional': ['phone', 'date_of_birth', 'specialization'],
    },
    'courses': {
        'required': ['code', 'name', 'course_type', 'credits', 'semester', 'program', 'instructor_username'],
        'optional': ['description'],
    },
    'enrollments': {
        'required': ['enrollment_id', 'course_code', 'semester', 'status'],
        'optional': [],
    },
    'attendance': {
        'required': ['enrollment_id', 'course_code', 'date', 'status', 'semester'],
        'optional': ['notes'],
    },
    'marks': {
        'required': ['enrollment_id', 'course_code', 'semester', 'internal_marks', 'exam_marks'],
        'optional': [],
    },
}


@dataclass
class WorkbookImportResult:
    created: dict = field(default_factory=lambda: {
        'users': 0,
        'students': 0,
        'courses': 0,
        'enrollments': 0,
        'attendance': 0,
        'marks': 0,
    })
    updated: dict = field(default_factory=lambda: {
        'users': 0,
        'students': 0,
        'courses': 0,
        'enrollments': 0,
        'attendance': 0,
        'marks': 0,
    })
    errors: list = field(default_factory=list)
    touched_student_ids: set = field(default_factory=set)

    @property
    def success(self):
        return not self.errors

    def add_error(self, sheet, row, message):
        self.errors.append({
            'sheet': sheet,
            'row': row,
            'message': message,
        })


def import_workbook(source):
    result = WorkbookImportResult()
    if hasattr(source, 'seek'):
        source.seek(0)
    workbook = load_workbook(filename=source, data_only=True)

    try:
        rows = {sheet: _read_sheet_rows(workbook, result, sheet) for sheet in SHEET_SCHEMAS}
        if result.errors:
            return result

        cleaned = _validate_rows(rows, result)
        if result.errors:
            return result

        _apply_import(cleaned, result)
        return result
    finally:
        workbook.close()


def _read_sheet_rows(workbook, result, sheet_name):
    if sheet_name not in workbook.sheetnames:
        result.add_error(sheet_name, 1, f"Missing required sheet '{sheet_name}'.")
        return []

    worksheet = workbook[sheet_name]
    header_row = next(worksheet.iter_rows(min_row=1, max_row=1, values_only=True), None)
    headers = [_normalize_header(value) for value in header_row or []]
    required_headers = SHEET_SCHEMAS[sheet_name]['required']
    missing_headers = [header for header in required_headers if header not in headers]
    if missing_headers:
        result.add_error(
            sheet_name,
            1,
            f"Missing required columns: {', '.join(missing_headers)}",
        )
        return []

    records = []
    for row_number, values in enumerate(worksheet.iter_rows(min_row=2, values_only=True), start=2):
        if not any(value not in (None, '') for value in values):
            continue
        record = {headers[index]: values[index] for index in range(len(headers))}
        records.append((row_number, record))
    return records


def _validate_rows(rows, result):
    cleaned = {}
    usernames = set(User.objects.values_list('username', flat=True))
    users = []

    valid_roles = {choice[0] for choice in User.ROLE_CHOICES}
    for row_number, record in rows['users']:
        username = _required_text(record, 'username', 'users', row_number, result)
        email = _required_text(record, 'email', 'users', row_number, result)
        first_name = _required_text(record, 'first_name', 'users', row_number, result)
        last_name = _required_text(record, 'last_name', 'users', row_number, result)
        role = _required_text(record, 'role', 'users', row_number, result).lower()
        password = _required_text(record, 'password', 'users', row_number, result)
        if role and role not in valid_roles:
            result.add_error('users', row_number, f"Invalid role '{role}'.")
        users.append({
            'row': row_number,
            'username': username,
            'email': email,
            'first_name': first_name,
            'last_name': last_name,
            'role': role,
            'password': password,
            'phone': _optional_text(record, 'phone'),
            'college_name': _optional_text(record, 'college_name'),
            'is_active': _parse_bool(record.get('is_active'), default=True),
        })
        if username:
            usernames.add(username)
    cleaned['users'] = users

    parents = {
        user.username
        for user in User.objects.filter(role='parent').only('username')
    }
    parents.update({user['username'] for user in users if user['role'] == 'parent'})

    students = []
    student_keys = set(Student.objects.values_list('enrollment_id', flat=True))
    valid_student_statuses = {choice[0] for choice in Student.STATUS_CHOICES}
    for row_number, record in rows['students']:
        enrollment_id = _required_text(record, 'enrollment_id', 'students', row_number, result)
        parent_username = _optional_text(record, 'parent_username')
        status = _required_text(record, 'status', 'students', row_number, result).lower()
        if status and status not in valid_student_statuses:
            result.add_error('students', row_number, f"Invalid status '{status}'.")
        if parent_username and parent_username not in parents:
            result.add_error('students', row_number, f"Unknown parent username '{parent_username}'.")

        students.append({
            'row': row_number,
            'enrollment_id': enrollment_id,
            'first_name': _required_text(record, 'first_name', 'students', row_number, result),
            'last_name': _required_text(record, 'last_name', 'students', row_number, result),
            'email': _required_text(record, 'email', 'students', row_number, result),
            'phone': _optional_text(record, 'phone'),
            'date_of_birth': _parse_date(
                record.get('date_of_birth'),
                'students',
                row_number,
                result,
                required=False,
                field_name='date_of_birth',
            ),
            'parent_username': parent_username,
            'program': _required_text(record, 'program', 'students', row_number, result),
            'specialization': _optional_text(record, 'specialization'),
            'admission_year': _parse_int(record.get('admission_year'), 'students', row_number, result, 'admission_year'),
            'current_semester': _parse_int(record.get('current_semester'), 'students', row_number, result, 'current_semester'),
            'status': status,
        })
        if enrollment_id:
            student_keys.add(enrollment_id)
    cleaned['students'] = students

    teachers = {
        user.username
        for user in User.objects.filter(role__in=['teacher', 'admin']).only('username')
    }
    teachers.update({user['username'] for user in users if user['role'] in {'teacher', 'admin'}})

    courses = []
    course_keys = set(Course.objects.values_list('code', flat=True))
    valid_course_types = {choice[0] for choice in Course.COURSE_TYPE_CHOICES}
    for row_number, record in rows['courses']:
        code = _required_text(record, 'code', 'courses', row_number, result)
        course_type = _required_text(record, 'course_type', 'courses', row_number, result).lower()
        instructor_username = _optional_text(record, 'instructor_username')
        if course_type and course_type not in valid_course_types:
            result.add_error('courses', row_number, f"Invalid course_type '{course_type}'.")
        if instructor_username and instructor_username not in teachers:
            result.add_error('courses', row_number, f"Unknown instructor username '{instructor_username}'.")
        courses.append({
            'row': row_number,
            'code': code,
            'name': _required_text(record, 'name', 'courses', row_number, result),
            'description': _optional_text(record, 'description'),
            'course_type': course_type,
            'credits': _parse_int(record.get('credits'), 'courses', row_number, result, 'credits'),
            'semester': _parse_int(record.get('semester'), 'courses', row_number, result, 'semester'),
            'program': _required_text(record, 'program', 'courses', row_number, result),
            'instructor_username': instructor_username,
        })
        if code:
            course_keys.add(code)
    cleaned['courses'] = courses

    valid_enrollment_statuses = {choice[0] for choice in Enrollment.STATUS_CHOICES}
    enrollments = []
    for row_number, record in rows['enrollments']:
        enrollment_id = _required_text(record, 'enrollment_id', 'enrollments', row_number, result)
        course_code = _required_text(record, 'course_code', 'enrollments', row_number, result)
        status = _required_text(record, 'status', 'enrollments', row_number, result).lower()
        if enrollment_id and enrollment_id not in student_keys:
            result.add_error('enrollments', row_number, f"Unknown enrollment_id '{enrollment_id}'.")
        if course_code and course_code not in course_keys:
            result.add_error('enrollments', row_number, f"Unknown course_code '{course_code}'.")
        if status and status not in valid_enrollment_statuses:
            result.add_error('enrollments', row_number, f"Invalid status '{status}'.")
        enrollments.append({
            'row': row_number,
            'enrollment_id': enrollment_id,
            'course_code': course_code,
            'semester': _parse_int(record.get('semester'), 'enrollments', row_number, result, 'semester'),
            'status': status,
        })
    cleaned['enrollments'] = enrollments

    valid_attendance_statuses = {choice[0] for choice in AttendanceRecord.STATUS_CHOICES}
    attendance = []
    for row_number, record in rows['attendance']:
        enrollment_id = _required_text(record, 'enrollment_id', 'attendance', row_number, result)
        course_code = _required_text(record, 'course_code', 'attendance', row_number, result)
        status = _required_text(record, 'status', 'attendance', row_number, result).lower()
        if enrollment_id and enrollment_id not in student_keys:
            result.add_error('attendance', row_number, f"Unknown enrollment_id '{enrollment_id}'.")
        if course_code and course_code not in course_keys:
            result.add_error('attendance', row_number, f"Unknown course_code '{course_code}'.")
        if status and status not in valid_attendance_statuses:
            result.add_error('attendance', row_number, f"Invalid status '{status}'.")
        attendance.append({
            'row': row_number,
            'enrollment_id': enrollment_id,
            'course_code': course_code,
            'date': _parse_date(record.get('date'), 'attendance', row_number, result),
            'status': status,
            'semester': _parse_int(record.get('semester'), 'attendance', row_number, result, 'semester'),
            'notes': _optional_text(record, 'notes'),
        })
    cleaned['attendance'] = attendance

    marks = []
    for row_number, record in rows['marks']:
        enrollment_id = _required_text(record, 'enrollment_id', 'marks', row_number, result)
        course_code = _required_text(record, 'course_code', 'marks', row_number, result)
        if enrollment_id and enrollment_id not in student_keys:
            result.add_error('marks', row_number, f"Unknown enrollment_id '{enrollment_id}'.")
        if course_code and course_code not in course_keys:
            result.add_error('marks', row_number, f"Unknown course_code '{course_code}'.")
        marks.append({
            'row': row_number,
            'enrollment_id': enrollment_id,
            'course_code': course_code,
            'semester': _parse_int(record.get('semester'), 'marks', row_number, result, 'semester'),
            'internal_marks': _parse_decimal(record.get('internal_marks'), 'marks', row_number, result, 'internal_marks', required=False),
            'exam_marks': _parse_decimal(record.get('exam_marks'), 'marks', row_number, result, 'exam_marks', required=False),
        })
    cleaned['marks'] = marks

    return cleaned


def _apply_import(cleaned, result):
    with transaction.atomic():
        users_by_username = {}
        for row in cleaned['users']:
            defaults = {
                'email': row['email'],
                'first_name': row['first_name'],
                'last_name': row['last_name'],
                'role': row['role'],
                'phone': row['phone'],
                'college_name': row['college_name'],
                'is_active': row['is_active'],
            }
            user = User.objects.filter(username=row['username']).first()
            if user:
                for key, value in defaults.items():
                    setattr(user, key, value)
                user.set_password(row['password'])
                user.save()
                result.updated['users'] += 1
            else:
                user = User.objects.create_user(
                    username=row['username'],
                    password=row['password'],
                    **defaults,
                )
                result.created['users'] += 1
            users_by_username[user.username] = user

        for user in User.objects.filter(username__in={row['parent_username'] for row in cleaned['students']} | {row['instructor_username'] for row in cleaned['courses'] if row['instructor_username']}):
            users_by_username[user.username] = user

        students_by_enrollment = {}
        for row in cleaned['students']:
            defaults = {
                'first_name': row['first_name'],
                'last_name': row['last_name'],
                'email': row['email'],
                'phone': row['phone'],
                'date_of_birth': row['date_of_birth'],
                'parent': users_by_username.get(row['parent_username']),
                'program': row['program'],
                'specialization': row['specialization'],
                'admission_year': row['admission_year'],
                'current_semester': row['current_semester'],
                'status': row['status'],
            }
            student, created = Student.objects.update_or_create(
                enrollment_id=row['enrollment_id'],
                defaults=defaults,
            )
            students_by_enrollment[student.enrollment_id] = student
            if created:
                result.created['students'] += 1
            else:
                result.updated['students'] += 1
            result.touched_student_ids.add(student.id)

        for student in Student.objects.filter(enrollment_id__in={row['enrollment_id'] for row in cleaned['enrollments']} | {row['enrollment_id'] for row in cleaned['attendance']} | {row['enrollment_id'] for row in cleaned['marks']}):
            students_by_enrollment[student.enrollment_id] = student

        courses_by_code = {}
        for row in cleaned['courses']:
            defaults = {
                'name': row['name'],
                'description': row['description'],
                'course_type': row['course_type'],
                'credits': row['credits'],
                'semester': row['semester'],
                'program': row['program'],
                'instructor': users_by_username.get(row['instructor_username']),
            }
            course, created = Course.objects.update_or_create(code=row['code'], defaults=defaults)
            courses_by_code[course.code] = course
            if created:
                result.created['courses'] += 1
            else:
                result.updated['courses'] += 1

        for course in Course.objects.filter(code__in={row['course_code'] for row in cleaned['enrollments']} | {row['course_code'] for row in cleaned['attendance']} | {row['course_code'] for row in cleaned['marks']}):
            courses_by_code[course.code] = course

        for row in cleaned['enrollments']:
            student = students_by_enrollment[row['enrollment_id']]
            course = courses_by_code[row['course_code']]
            enrollment, created = Enrollment.objects.update_or_create(
                student=student,
                course=course,
                semester=row['semester'],
                defaults={'status': row['status']},
            )
            if created:
                result.created['enrollments'] += 1
            else:
                result.updated['enrollments'] += 1
            result.touched_student_ids.add(enrollment.student_id)

        for row in cleaned['attendance']:
            student = students_by_enrollment[row['enrollment_id']]
            course = courses_by_code[row['course_code']]
            record, created = AttendanceRecord.objects.update_or_create(
                student=student,
                course=course,
                date=row['date'],
                semester=row['semester'],
                defaults={
                    'status': row['status'],
                    'notes': row['notes'],
                },
            )
            if created:
                result.created['attendance'] += 1
            else:
                result.updated['attendance'] += 1
            result.touched_student_ids.add(record.student_id)

        for row in cleaned['marks']:
            student = students_by_enrollment[row['enrollment_id']]
            course = courses_by_code[row['course_code']]
            performance, created = CoursePerformance.objects.update_or_create(
                student=student,
                course=course,
                semester=row['semester'],
                defaults={
                    'internal_marks': row['internal_marks'],
                    'exam_marks': row['exam_marks'],
                },
            )
            if created:
                result.created['marks'] += 1
            else:
                result.updated['marks'] += 1
            result.touched_student_ids.add(performance.student_id)

        refresh_students(result.touched_student_ids)


def _normalize_header(value):
    return str(value or '').strip().lower().replace(' ', '_')


def _required_text(record, key, sheet, row, result):
    value = _optional_text(record, key)
    if not value:
        result.add_error(sheet, row, f"'{key}' is required.")
    return value


def _optional_text(record, key):
    value = record.get(key)
    if value is None:
        return ''
    return str(value).strip()


def _parse_int(value, sheet, row, result, field_name):
    if value in (None, ''):
        result.add_error(sheet, row, f"'{field_name}' is required.")
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        result.add_error(sheet, row, f"'{field_name}' must be an integer.")
        return None


def _parse_decimal(value, sheet, row, result, field_name, required=True):
    if value in (None, ''):
        if required:
            result.add_error(sheet, row, f"'{field_name}' is required.")
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        result.add_error(sheet, row, f"'{field_name}' must be numeric.")
        return None


def _parse_date(value, sheet, row, result, required=True, field_name='date'):
    if value in (None, ''):
        if required:
            result.add_error(sheet, row, f"'{field_name}' is required.")
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value).strip(), '%Y-%m-%d').date()
    except ValueError:
        result.add_error(sheet, row, f"'{field_name}' must use YYYY-MM-DD format.")
        return None


def _parse_bool(value, default=True):
    if value in (None, ''):
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {'1', 'true', 'yes', 'y'}:
        return True
    if text in {'0', 'false', 'no', 'n'}:
        return False
    return default
