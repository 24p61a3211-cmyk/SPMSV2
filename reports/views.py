from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Avg
from students.models import Student
from courses.models import Course
from attendance.models import CourseAttendanceStats, StudentAttendanceSummary
from performance.models import CoursePerformance, SemesterGPA
from risks.models import StudentRisk
from spms.access import is_staff_role, user_can_access_student


class ReportViewSet(viewsets.ViewSet):
    """
    API endpoints for generating reports.
    """
    permission_classes = [IsAuthenticated]

    def _ensure_staff(self, request):
        if not is_staff_role(request.user):
            raise PermissionDenied("This report is only available to staff users.")
    
    @action(detail=False, methods=['get'])
    def attendance_report(self, request):
        """Generate attendance report."""
        self._ensure_staff(request)
        semester = request.query_params.get('semester')
        course_id = request.query_params.get('course_id')
        
        if course_id:
            query = {'course_id': course_id}
            if semester:
                query['semester'] = semester
            course_stats = CourseAttendanceStats.objects.filter(**query)
            details = [
                {
                    'enrollment_id': stat.student.enrollment_id,
                    'student_name': stat.student.get_full_name(),
                    'attendance_percentage': float(stat.attendance_percentage),
                    'risk_level': 'critical' if stat.attendance_percentage < 60 else 'high' if stat.attendance_percentage < 75 else 'medium' if stat.attendance_percentage < 80 else 'good',
                }
                for stat in course_stats.select_related('student')[:100]
            ]
            return Response({
                'total_students': course_stats.count(),
                'by_risk_level': {
                    'good': len([item for item in details if item['risk_level'] == 'good']),
                    'medium': len([item for item in details if item['risk_level'] == 'medium']),
                    'high': len([item for item in details if item['risk_level'] == 'high']),
                    'critical': len([item for item in details if item['risk_level'] == 'critical']),
                },
                'average_attendance': float(course_stats.aggregate(Avg('attendance_percentage'))['attendance_percentage__avg'] or 0),
                'details': details,
            })

        query = {}
        if semester:
            query['semester'] = semester

        summaries = StudentAttendanceSummary.objects.filter(**query).select_related('student')
        
        data = {
            'total_students': summaries.count(),
            'by_risk_level': {
                'good': summaries.filter(attendance_risk_level='good').count(),
                'medium': summaries.filter(attendance_risk_level='medium').count(),
                'high': summaries.filter(attendance_risk_level='high').count(),
                'critical': summaries.filter(attendance_risk_level='critical').count(),
            },
            'average_attendance': float(summaries.aggregate(Avg('overall_attendance_percentage'))['overall_attendance_percentage__avg'] or 0),
            'details': []
        }
        
        for summary in summaries[:100]:  # Limit to 100 for response size
            data['details'].append({
                'enrollment_id': summary.student.enrollment_id,
                'student_name': summary.student.get_full_name(),
                'attendance_percentage': float(summary.overall_attendance_percentage),
                'risk_level': summary.attendance_risk_level,
            })
        
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def academic_report(self, request):
        """Generate academic performance report."""
        self._ensure_staff(request)
        semester = request.query_params.get('semester')
        
        query = {}
        if semester:
            query['semester'] = semester
        
        performances = CoursePerformance.objects.filter(**query)
        
        data = {
            'total_courses': performances.values('course').distinct().count(),
            'by_grade': {
                'A1': performances.filter(grade='A1').count(),
                'A2': performances.filter(grade='A2').count(),
                'B1': performances.filter(grade='B1').count(),
                'B2': performances.filter(grade='B2').count(),
                'C1': performances.filter(grade='C1').count(),
                'C2': performances.filter(grade='C2').count(),
                'F': performances.filter(grade='F').count(),
            },
            'average_marks': float(performances.aggregate(Avg('total_marks'))['total_marks__avg'] or 0),
            'pass_rate': round((performances.exclude(grade='F').count() / max(performances.count(), 1)) * 100, 2),
        }
        
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def risk_report(self, request):
        """Generate risk summary report."""
        self._ensure_staff(request)
        risks = StudentRisk.objects.all()
        
        data = {
            'total_at_risk': risks.count(),
            'by_risk_type': {
                'attendance': risks.filter(risk_type='attendance').count(),
                'academic': risks.filter(risk_type='academic').count(),
                'conduct': risks.filter(risk_type='conduct').count(),
            },
            'by_risk_level': {
                'critical': risks.filter(risk_level='critical').count(),
                'high': risks.filter(risk_level='high').count(),
                'medium': risks.filter(risk_level='medium').count(),
            },
            'by_status': {
                'new': risks.filter(status='new').count(),
                'acknowledged': risks.filter(status='acknowledged').count(),
                'in_progress': risks.filter(status='in_progress').count(),
                'resolved': risks.filter(status='resolved').count(),
            },
        }
        
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def student_progress_report(self, request):
        """Get detailed progress report for a student."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            student = Student.objects.get(id=student_id)
        except Student.DoesNotExist:
            return Response({'error': 'Student not found'}, status=status.HTTP_404_NOT_FOUND)

        if not is_staff_role(request.user) and not user_can_access_student(request.user, student):
            raise PermissionDenied("You do not have access to this student.")
        
        # Attendance data
        attendance_summaries = StudentAttendanceSummary.objects.filter(student=student)
        attendance_data = []
        for summary in attendance_summaries:
            attendance_data.append({
                'semester': summary.semester,
                'attendance_percentage': float(summary.overall_attendance_percentage),
                'risk_level': summary.attendance_risk_level,
            })
        
        # Academic data
        semester_gpas = SemesterGPA.objects.filter(student=student)
        academic_data = []
        for sgpa in semester_gpas:
            academic_data.append({
                'semester': sgpa.semester,
                'gpa': float(sgpa.semester_gpa),
                'total_credits': sgpa.total_credits,
            })
        
        # Risks
        risks = StudentRisk.objects.filter(student=student, status__in=['new', 'in_progress'])
        risk_data = []
        for risk in risks:
            risk_data.append({
                'risk_type': risk.risk_type,
                'risk_level': risk.risk_level,
                'description': risk.description,
                'status': risk.status,
            })
        
        return Response({
            'student': {
                'enrollment_id': student.enrollment_id,
                'name': student.get_full_name(),
                'program': student.program,
                'current_semester': student.current_semester,
                'cgpa': float(student.cgpa),
                'status': student.status,
            },
            'attendance': attendance_data,
            'academics': academic_data,
            'risks': risk_data,
        })
    
    @action(detail=False, methods=['get'])
    def semester_overview(self, request):
        """Get overview of a semester."""
        self._ensure_staff(request)
        semester = request.query_params.get('semester')
        if not semester:
            return Response({'error': 'semester parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        courses = Course.objects.filter(semester=semester)
        from courses.models import Enrollment
        enrollments = Enrollment.objects.filter(course__semester=semester)
        
        data = {
            'semester': semester,
            'total_courses': courses.count(),
            'total_enrollments': enrollments.count(),
            'courses': []
        }
        
        for course in courses:
            course_enrollments = enrollments.filter(course=course)
            course_performances = CoursePerformance.objects.filter(course=course, semester=semester)
            
            data['courses'].append({
                'code': course.code,
                'name': course.name,
                'enrolled_students': course_enrollments.count(),
                'average_marks': float(course_performances.aggregate(Avg('total_marks'))['total_marks__avg'] or 0),
                'pass_rate': round((course_performances.exclude(grade='F').count() / max(course_performances.count(), 1)) * 100, 2),
            })
        
        return Response(data)
