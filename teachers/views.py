from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from attendance.models import AttendanceRecord, CourseAttendanceStats
from performance.models import CoursePerformance
from courses.models import Course, Enrollment
from students.models import Student
from spms.access import is_staff_role
from spms.permissions import IsStaffUser
from spms.services import refresh_students


class TeacherDashboardViewSet(viewsets.ViewSet):
    """
    API endpoints for teacher dashboard and operations.
    """
    permission_classes = [IsStaffUser]

    def get_course_queryset(self, request):
        queryset = Course.objects.all().select_related('instructor')
        if request.user.role == 'teacher':
            return queryset.filter(instructor=request.user)
        return queryset
    
    @action(detail=False, methods=['get'])
    def my_courses(self, request):
        """Get all courses taught by the logged-in teacher."""
        courses = self.get_course_queryset(request)
        data = []
        for course in courses:
            enrollments = Enrollment.objects.filter(course=course)
            data.append({
                'id': course.id,
                'code': course.code,
                'name': course.name,
                'semester': course.semester,
                'credits': course.credits,
                'enrolled_students': enrollments.count(),
            })
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def course_students(self, request):
        """Get students enrolled in a specific course."""
        course_id = request.query_params.get('course_id')
        if not course_id:
            return Response({'error': 'course_id parameter required'}, 
                          status=status.HTTP_400_BAD_REQUEST)

        try:
            course = self.get_course_queryset(request).get(id=course_id)
        except Course.DoesNotExist:
            return Response({'error': 'Course not found or you are not the instructor'},
                          status=status.HTTP_403_FORBIDDEN)
        
        enrollments = Enrollment.objects.filter(course=course).select_related('student')
        students = []
        for enrollment in enrollments:
            students.append({
                'id': enrollment.student.id,
                'enrollment_id': enrollment.student.enrollment_id,
                'name': enrollment.student.get_full_name(),
                'email': enrollment.student.email,
                'status': enrollment.status,
            })
        return Response(students)
    
    @action(detail=False, methods=['post'])
    def upload_attendance_csv(self, request):
        """
        Upload attendance records from CSV.
        Expected JSON format:
        {
            'course_id': 1,
            'semester': 3,
            'records': [
                {'enrollment_id': 'E001', 'date': '2024-04-23', 'status': 'present'},
                ...
            ]
        }
        """
        course_id = request.data.get('course_id')
        semester = request.data.get('semester')
        records = request.data.get('records', [])
        
        if not all([course_id, semester]):
            return Response({'error': 'course_id and semester required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            course = self.get_course_queryset(request).get(id=course_id)
        except Course.DoesNotExist:
            return Response({'error': 'Course not found'}, status=status.HTTP_403_FORBIDDEN)
        
        created = 0
        errors = []
        touched_students = set()
        
        for idx, record in enumerate(records):
            try:
                student = Student.objects.get(enrollment_id=record['enrollment_id'])
                AttendanceRecord.objects.create(
                    student=student,
                    course=course,
                    date=record['date'],
                    status=record['status'],
                    semester=semester
                )
                created += 1
                touched_students.add(student.id)
            except Exception as e:
                errors.append({'index': idx, 'error': str(e)})

        if touched_students:
            refresh_students(touched_students)
        
        return Response({
            'created': created,
            'errors': errors
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['post'])
    def upload_marks_csv(self, request):
        """
        Upload marks/grades from CSV.
        Expected JSON format:
        {
            'course_id': 1,
            'semester': 3,
            'performances': [
                {'enrollment_id': 'E001', 'internal_marks': 25, 'exam_marks': 45},
                ...
            ]
        }
        """
        course_id = request.data.get('course_id')
        semester = request.data.get('semester')
        performances = request.data.get('performances', [])
        
        if not all([course_id, semester]):
            return Response({'error': 'course_id and semester required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            course = self.get_course_queryset(request).get(id=course_id)
        except Course.DoesNotExist:
            return Response({'error': 'Course not found'}, status=status.HTTP_403_FORBIDDEN)
        
        created = 0
        updated = 0
        errors = []
        touched_students = set()
        
        for idx, perf in enumerate(performances):
            try:
                student = Student.objects.get(enrollment_id=perf['enrollment_id'])
                obj, created_flag = CoursePerformance.objects.update_or_create(
                    student=student,
                    course=course,
                    semester=semester,
                    defaults={
                        'internal_marks': perf.get('internal_marks'),
                        'exam_marks': perf.get('exam_marks'),
                    }
                )
                if created_flag:
                    created += 1
                else:
                    updated += 1
                touched_students.add(student.id)
            except Exception as e:
                errors.append({'index': idx, 'error': str(e)})

        if touched_students:
            refresh_students(touched_students)
        
        return Response({
            'created': created,
            'updated': updated,
            'errors': errors
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'])
    def class_attendance_overview(self, request):
        """Get overall attendance overview for a course."""
        course_id = request.query_params.get('course_id')
        semester = request.query_params.get('semester')
        
        if not all([course_id, semester]):
            return Response({'error': 'course_id and semester required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            course = self.get_course_queryset(request).get(id=course_id)
        except Course.DoesNotExist:
            return Response({'error': 'Course not found'}, status=status.HTTP_403_FORBIDDEN)

        stats = CourseAttendanceStats.objects.filter(course=course, semester=semester)

        total_students = stats.count()
        critical_risk = stats.filter(attendance_percentage__lt=60).count()
        high_risk = stats.filter(attendance_percentage__gte=60, attendance_percentage__lt=75).count()
        medium_risk = stats.filter(attendance_percentage__gte=75, attendance_percentage__lt=80).count()
        
        return Response({
            'total_students': total_students,
            'critical_risk': critical_risk,
            'high_risk': high_risk,
            'medium_risk': medium_risk,
            'good': total_students - critical_risk - high_risk - medium_risk,
            'average_attendance': round(sum(float(item.attendance_percentage) for item in stats) / total_students, 2) if total_students else 0,
        })
