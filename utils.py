"""
Django management command to seed the database with test data.
Usage: python manage.py seed_data
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import datetime, timedelta
import random

from users.models import CustomUser
from students.models import Student
from courses.models import Course, Enrollment
from attendance.models import AttendanceRecord, StudentAttendanceSummary
from performance.models import CoursePerformance, SemesterGPA, CGPA
from risks.models import StudentRisk, StudentIntervention


class Command(BaseCommand):
    help = 'Seed database with sample data for SPMS'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Clear existing data before seeding')

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            Student.objects.all().delete()
            Course.objects.all().delete()
            CustomUser.objects.filter(role__in=['teacher', 'parent']).delete()

        self.stdout.write('Seeding database with test data...')

        # Create users
        self.stdout.write('Creating users...')
        teachers = []
        for i in range(3):
            teacher = CustomUser.objects.create_user(
                username=f'teacher{i+1}',
                email=f'teacher{i+1}@college.edu',
                password='password123',
                first_name=f'Teacher{i+1}',
                last_name='Name',
                role='teacher'
            )
            teachers.append(teacher)

        parents = []
        for i in range(10):
            parent = CustomUser.objects.create_user(
                username=f'parent{i+1}',
                email=f'parent{i+1}@email.com',
                password='password123',
                first_name=f'Parent{i+1}',
                last_name='Name',
                role='parent'
            )
            parents.append(parent)

        # Create courses
        self.stdout.write('Creating courses...')
        courses_data = [
            {'code': 'CS101', 'name': 'Programming Fundamentals', 'credits': 4, 'type': 'core', 'semester': 1},
            {'code': 'CS102', 'name': 'Data Structures', 'credits': 4, 'type': 'core', 'semester': 2},
            {'code': 'CS201', 'name': 'Algorithms', 'credits': 4, 'type': 'core', 'semester': 3},
            {'code': 'CS202', 'name': 'Database Systems', 'credits': 4, 'type': 'core', 'semester': 3},
            {'code': 'CS301', 'name': 'Web Development', 'credits': 3, 'type': 'elective', 'semester': 5},
            {'code': 'CS302', 'name': 'Machine Learning', 'credits': 3, 'type': 'elective', 'semester': 5},
        ]

        courses = []
        for course_data in courses_data:
            course = Course.objects.create(
                code=course_data['code'],
                name=course_data['name'],
                credits=course_data['credits'],
                course_type=course_data['type'],
                semester=course_data['semester'],
                program='B.Tech',
                instructor=random.choice(teachers)
            )
            courses.append(course)

        # Create students
        self.stdout.write('Creating students...')
        students = []
        for i in range(50):
            student = Student.objects.create(
                enrollment_id=f'E{2023001 + i}',
                first_name=f'Student{i+1}',
                last_name='Name',
                email=f'student{i+1}@college.edu',
                phone=f'98000{i:05d}',
                program='B.Tech',
                specialization='Computer Science',
                admission_year=2023,
                current_semester=3,
                cgpa=random.uniform(5.0, 9.0),
                status='active'
            )
            students.append(student)

        # Create enrollments
        self.stdout.write('Creating enrollments...')
        for student in students:
            for course in random.sample(courses, k=random.randint(3, 5)):
                Enrollment.objects.create(
                    student=student,
                    course=course,
                    semester=student.current_semester,
                    status='enrolled'
                )

        # Create attendance records
        self.stdout.write('Creating attendance records...')
        for student in students:
            for course in student.enrollments.all().values_list('course', flat=True):
                course_obj = Course.objects.get(id=course)
                total_classes = random.randint(30, 45)
                present_classes = random.randint(15, total_classes)

                for day in range(total_classes):
                    date = timezone.now().date() - timedelta(days=total_classes - day)
                    status = 'present' if random.random() < (present_classes / total_classes) else 'absent'
                    
                    AttendanceRecord.objects.create(
                        student=student,
                        course=course_obj,
                        date=date,
                        status=status,
                        semester=student.current_semester
                    )

        # Create performance records
        self.stdout.write('Creating performance records...')
        for student in students:
            for enrollment in student.enrollments.all():
                internal_marks = random.uniform(15, 40)
                exam_marks = random.uniform(20, 60)

                CoursePerformance.objects.create(
                    student=student,
                    course=enrollment.course,
                    semester=student.current_semester,
                    internal_marks=round(internal_marks, 2),
                    exam_marks=round(exam_marks, 2)
                )

        # Create risks for some students
        self.stdout.write('Creating risk records...')
        for student in random.sample(students, k=10):
            StudentRisk.objects.create(
                student=student,
                risk_type=random.choice(['attendance', 'academic']),
                risk_level=random.choice(['critical', 'high', 'medium']),
                risk_score=random.randint(40, 95),
                description='Sample risk for testing',
                intervention_required=True,
                status=random.choice(['new', 'acknowledged', 'in_progress'])
            )

        self.stdout.write(self.style.SUCCESS('Successfully seeded database!'))
        self.stdout.write(self.style.SUCCESS(f'Created {len(students)} students'))
        self.stdout.write(self.style.SUCCESS(f'Created {len(courses)} courses'))
        self.stdout.write(self.style.SUCCESS(f'Created {len(teachers)} teachers'))
        self.stdout.write(self.style.SUCCESS(f'Created {len(parents)} parents'))
