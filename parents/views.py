from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from students.models import Student
from attendance.models import StudentAttendanceSummary
from performance.models import CoursePerformance, SemesterGPA, CGPA
from risks.models import StudentRisk
from courses.models import Enrollment
from spms.access import get_accessible_students, is_parent_role, user_can_access_student


class ParentDashboardViewSet(viewsets.ViewSet):
    """
    API endpoints for parent dashboard and operations.
    Parents can only view data of their assigned students.
    """
    permission_classes = [IsAuthenticated]
    
    def get_parent_students(self, request):
        """Get students assigned to this parent."""
        if not is_parent_role(request.user):
            raise PermissionDenied("Parent dashboard access is only available to parent accounts.")
        return get_accessible_students(request.user).order_by('enrollment_id')

    def get_student_for_parent(self, request, student_id):
        try:
            student = self.get_parent_students(request).get(id=student_id)
        except Student.DoesNotExist as exc:
            raise PermissionDenied("You do not have access to this student.") from exc
        return student
    
    @action(detail=False, methods=['get'])
    def my_children(self, request):
        """Get all children assigned to this parent."""
        children = self.get_parent_students(request)
        data = []
        for student in children:
            data.append({
                'id': student.id,
                'enrollment_id': student.enrollment_id,
                'name': student.get_full_name(),
                'program': student.program,
                'semester': student.current_semester,
                'cgpa': float(student.cgpa),
                'status': student.status,
            })
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def child_performance(self, request):
        """Get academic performance of a child."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)

        student = self.get_student_for_parent(request, student_id)
        
        # Get CGPA
        try:
            cgpa_record = CGPA.objects.get(student=student)
            cgpa_data = {
                'cgpa': float(cgpa_record.cgpa),
                'credits_earned': cgpa_record.total_credits_earned,
                'semesters_completed': cgpa_record.semesters_completed,
            }
        except CGPA.DoesNotExist:
            cgpa_data = {'cgpa': 0, 'credits_earned': 0, 'semesters_completed': 0}
        
        # Get semester-wise performance
        performances = CoursePerformance.objects.filter(
            student=student,
            gpa__isnull=False
        ).values('semester').distinct()
        
        semester_data = []
        for perf_sem in performances:
            sem = perf_sem['semester']
            try:
                sgpa = SemesterGPA.objects.get(student=student, semester=sem)
                semester_data.append({
                    'semester': sem,
                    'sgpa': float(sgpa.semester_gpa),
                    'credits': sgpa.total_credits,
                })
            except SemesterGPA.DoesNotExist:
                pass
        
        return Response({
            'cgpa': cgpa_data,
            'semester_wise': semester_data,
        })
    
    @action(detail=False, methods=['get'])
    def child_attendance(self, request):
        """Get attendance data for a child."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)

        student = self.get_student_for_parent(request, student_id)
        
        summaries = StudentAttendanceSummary.objects.filter(student=student)
        data = []
        for summary in summaries:
            data.append({
                'semester': summary.semester,
                'attendance_percentage': float(summary.overall_attendance_percentage),
                'risk_level': summary.attendance_risk_level,
                'total_classes': summary.total_classes,
                'classes_present': summary.classes_present,
                'classes_absent': summary.classes_absent,
            })
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def child_risks(self, request):
        """Get risk information for a child."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)

        student = self.get_student_for_parent(request, student_id)
        
        risks = StudentRisk.objects.filter(student=student)
        data = []
        for risk in risks:
            data.append({
                'id': risk.id,
                'risk_type': risk.risk_type,
                'risk_level': risk.risk_level,
                'description': risk.description,
                'status': risk.status,
                'trigger_date': risk.trigger_date,
            })
        return Response(data)
    
    @action(detail=False, methods=['get'])
    def child_courses(self, request):
        """Get current courses for a child."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)

        student = self.get_student_for_parent(request, student_id)

        enrollments = Enrollment.objects.filter(
            student=student,
            semester=student.current_semester
        ).select_related('course')
        
        data = []
        for enrollment in enrollments:
            # Get performance for this course
            try:
                perf = CoursePerformance.objects.get(
                    student=student,
                    course=enrollment.course,
                    semester=student.current_semester
                )
                grade = perf.grade or 'N/A'
                marks = float(perf.total_marks) if perf.total_marks else None
            except CoursePerformance.DoesNotExist:
                grade = 'N/A'
                marks = None
            
            data.append({
                'course_id': enrollment.course.id,
                'course_code': enrollment.course.code,
                'course_name': enrollment.course.name,
                'credits': enrollment.course.credits,
                'enrollment_status': enrollment.status,
                'grade': grade,
                'marks': marks,
            })
        
        return Response(data)
