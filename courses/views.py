from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Course, Enrollment
from .serializers import CourseSerializer, EnrollmentSerializer
from spms.access import get_accessible_students, is_staff_role
from spms.permissions import IsStaffOrReadOnly


class CourseViewSet(viewsets.ModelViewSet):
    """
    API endpoints for course management.
    """
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['code', 'name', 'program']
    ordering_fields = ['semester', 'code', 'credits']
    ordering = ['semester', 'code']

    def get_queryset(self):
        queryset = Course.objects.all().select_related('instructor')
        if is_staff_role(self.request.user):
            return queryset
        students = get_accessible_students(self.request.user)
        return queryset.filter(enrollments__student__in=students).distinct()
    
    @action(detail=False, methods=['get'])
    def by_semester(self, request):
        """Get courses by semester."""
        semester = request.query_params.get('semester')
        if semester:
            courses = self.get_queryset().filter(semester=semester)
            serializer = self.get_serializer(courses, many=True)
            return Response(serializer.data)
        return Response({'error': 'semester parameter required'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def by_program(self, request):
        """Get courses by program."""
        program = request.query_params.get('program')
        if program:
            courses = self.get_queryset().filter(program=program)
            serializer = self.get_serializer(courses, many=True)
            return Response(serializer.data)
        return Response({'error': 'program parameter required'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def by_instructor(self, request):
        """Get courses by instructor."""
        instructor_id = request.query_params.get('instructor_id')
        if instructor_id:
            courses = self.get_queryset().filter(instructor_id=instructor_id)
            serializer = self.get_serializer(courses, many=True)
            return Response(serializer.data)
        return Response({'error': 'instructor_id parameter required'}, status=status.HTTP_400_BAD_REQUEST)


class EnrollmentViewSet(viewsets.ModelViewSet):
    """
    API endpoints for student-course enrollment.
    """
    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ['student', 'course', 'semester']

    def get_queryset(self):
        queryset = Enrollment.objects.all().select_related('student', 'course')
        if is_staff_role(self.request.user):
            return queryset
        students = get_accessible_students(self.request.user)
        return queryset.filter(student__in=students)
    
    @action(detail=False, methods=['get'])
    def by_student(self, request):
        """Get enrollments for a specific student."""
        student_id = request.query_params.get('student_id')
        if student_id:
            enrollments = self.get_queryset().filter(student_id=student_id)
            serializer = self.get_serializer(enrollments, many=True)
            return Response(serializer.data)
        return Response({'error': 'student_id parameter required'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def by_course(self, request):
        """Get enrollments for a specific course."""
        course_id = request.query_params.get('course_id')
        if course_id:
            enrollments = self.get_queryset().filter(course_id=course_id)
            serializer = self.get_serializer(enrollments, many=True)
            return Response(serializer.data)
        return Response({'error': 'course_id parameter required'}, status=status.HTTP_400_BAD_REQUEST)
