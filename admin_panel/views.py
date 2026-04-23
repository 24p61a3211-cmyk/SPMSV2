from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from users.models import CustomUser
from students.models import Student
from courses.models import Course, Enrollment
from notifications.models import Notification
from risks.models import StudentRisk
from spms.permissions import IsStaffUser


class AdminPanelViewSet(viewsets.ViewSet):
    """
    API endpoints for admin panel operations.
    Only admin users can access these endpoints.
    """
    permission_classes = [IsStaffUser]
    
    def check_admin_permission(self, request):
        """Check if user is an admin."""
        if request.user.role not in {'admin', 'teacher'} and not request.user.is_superuser:
            raise PermissionDenied("Only staff users can access this endpoint")
    
    @action(detail=False, methods=['get'])
    def dashboard_stats(self, request):
        """Get admin dashboard statistics."""
        self.check_admin_permission(request)
        
        total_students = Student.objects.count()
        total_courses = Course.objects.count()
        total_teachers = CustomUser.objects.filter(role='teacher').count()
        total_parents = CustomUser.objects.filter(role='parent').count()
        
        at_risk_students = Student.objects.filter(cgpa__lt=5.0).count()
        
        active_risks = StudentRisk.objects.filter(status__in=['new', 'in_progress']).count()
        
        return Response({
            'total_students': total_students,
            'total_courses': total_courses,
            'total_teachers': total_teachers,
            'total_parents': total_parents,
            'at_risk_students': at_risk_students,
            'active_risks': active_risks,
        })
    
    @action(detail=False, methods=['get'])
    def user_management(self, request):
        """Get all users."""
        self.check_admin_permission(request)
        
        users = CustomUser.objects.all()
        data = []
        for user in users:
            data.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'full_name': user.get_full_name(),
                'role': user.role,
                'is_active': user.is_active,
                'created_at': user.created_at,
            })
        return Response(data)
    
    @action(detail=False, methods=['post'])
    def create_user(self, request):
        """Create a new user."""
        self.check_admin_permission(request)
        
        try:
            user = CustomUser.objects.create_user(
                username=request.data.get('username'),
                email=request.data.get('email'),
                password=request.data.get('password'),
                first_name=request.data.get('first_name', ''),
                last_name=request.data.get('last_name', ''),
                role=request.data.get('role', 'student'),
            )
            return Response({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def course_management(self, request):
        """Get all courses."""
        self.check_admin_permission(request)
        
        courses = Course.objects.all()
        data = []
        for course in courses:
            enrollment_count = Enrollment.objects.filter(course=course).count()
            data.append({
                'id': course.id,
                'code': course.code,
                'name': course.name,
                'semester': course.semester,
                'credits': course.credits,
                'program': course.program,
                'instructor_name': course.instructor.get_full_name() if course.instructor else '',
                'enrolled_students': enrollment_count,
            })
        return Response(data)
    
    @action(detail=False, methods=['post'])
    def create_course(self, request):
        """Create a new course."""
        self.check_admin_permission(request)
        
        try:
            course = Course.objects.create(
                code=request.data.get('code'),
                name=request.data.get('name'),
                description=request.data.get('description', ''),
                course_type=request.data.get('course_type'),
                credits=request.data.get('credits'),
                semester=request.data.get('semester'),
                program=request.data.get('program'),
                instructor_id=request.data.get('instructor_id'),
            )
            return Response({
                'id': course.id,
                'code': course.code,
                'name': course.name,
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
