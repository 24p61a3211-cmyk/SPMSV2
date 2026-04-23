from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import CoursePerformance, SemesterGPA, CGPA
from .serializers import CoursePerformanceSerializer, SemesterGPASerializer, CGPASerializer
from spms.access import get_accessible_students, is_staff_role
from spms.permissions import IsStaffOrReadOnly
from spms.services import refresh_student_metrics, refresh_students


class CoursePerformanceViewSet(viewsets.ModelViewSet):
    """
    API endpoints for course performance (grades, marks).
    """
    queryset = CoursePerformance.objects.all()
    serializer_class = CoursePerformanceSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [filters.OrderingFilter]
    ordering = ['-semester', 'course']

    def get_queryset(self):
        queryset = CoursePerformance.objects.all().select_related('student', 'course')
        if is_staff_role(self.request.user):
            return queryset
        students = get_accessible_students(self.request.user)
        return queryset.filter(student__in=students)

    def perform_create(self, serializer):
        instance = serializer.save()
        refresh_student_metrics(instance.student)

    def perform_update(self, serializer):
        instance = serializer.save()
        refresh_student_metrics(instance.student)

    def perform_destroy(self, instance):
        student = instance.student
        instance.delete()
        refresh_student_metrics(student)
    
    @action(detail=False, methods=['get'])
    def by_student_semester(self, request):
        """Get performance for a student in a semester."""
        student_id = request.query_params.get('student_id')
        semester = request.query_params.get('semester')
        
        if not all([student_id, semester]):
            return Response({'error': 'student_id and semester parameters required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        performances = self.get_queryset().filter(student_id=student_id, semester=semester)
        serializer = self.get_serializer(performances, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_student(self, request):
        """Get all performances for a student."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        performances = self.get_queryset().filter(student_id=student_id)
        serializer = self.get_serializer(performances, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def failing_students(self, request):
        """Get students who failed a course."""
        semester = request.query_params.get('semester')
        query = {'course_status': 'failed'}
        if semester:
            query['semester'] = semester
        
        failures = self.get_queryset().filter(**query)
        serializer = self.get_serializer(failures, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def bulk_upload(self, request):
        """
        Bulk upload course performance data from CSV.
        Expected format: List of dicts with student_id, course_id, semester, internal_marks, exam_marks
        """
        performances_data = request.data.get('performances', [])
        if not performances_data:
            return Response({'error': 'performances list required'}, status=status.HTTP_400_BAD_REQUEST)
        
        created_performances = []
        updated_performances = []
        errors = []
        touched_students = set()
        
        for idx, perf_data in enumerate(performances_data):
            try:
                student_id = perf_data.get('student_id')
                course_id = perf_data.get('course_id')
                semester = perf_data.get('semester')
                
                perf, created = CoursePerformance.objects.update_or_create(
                    student_id=student_id,
                    course_id=course_id,
                    semester=semester,
                    defaults={
                        'internal_marks': perf_data.get('internal_marks'),
                        'exam_marks': perf_data.get('exam_marks'),
                    }
                )
                
                if created:
                    created_performances.append(perf)
                else:
                    updated_performances.append(perf)
                touched_students.add(perf.student_id)
            except Exception as e:
                errors.append({'index': idx, 'error': str(e)})

        if touched_students:
            refresh_students(touched_students)
        
        return Response({
            'created': len(created_performances),
            'updated': len(updated_performances),
            'errors': errors
        }, status=status.HTTP_201_CREATED)


class SemesterGPAViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoints for semester GPA.
    """
    queryset = SemesterGPA.objects.all()
    serializer_class = SemesterGPASerializer
    permission_classes = [IsStaffOrReadOnly]

    def get_queryset(self):
        queryset = SemesterGPA.objects.all().select_related('student')
        if is_staff_role(self.request.user):
            return queryset
        students = get_accessible_students(self.request.user)
        return queryset.filter(student__in=students)
    
    @action(detail=False, methods=['get'])
    def by_student(self, request):
        """Get semester GPAs for a student."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        gpas = self.get_queryset().filter(student_id=student_id)
        serializer = self.get_serializer(gpas, many=True)
        return Response(serializer.data)


class CGPAViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoints for CGPA (Cumulative GPA).
    """
    queryset = CGPA.objects.all()
    serializer_class = CGPASerializer
    permission_classes = [IsStaffOrReadOnly]

    def get_queryset(self):
        queryset = CGPA.objects.all().select_related('student')
        if is_staff_role(self.request.user):
            return queryset
        students = get_accessible_students(self.request.user)
        return queryset.filter(student__in=students)
    
    @action(detail=False, methods=['get'])
    def by_student(self, request):
        """Get CGPA for a student."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            cgpa = self.get_queryset().get(student_id=student_id)
            serializer = self.get_serializer(cgpa)
            return Response(serializer.data)
        except CGPA.DoesNotExist:
            return Response({'error': 'CGPA record not found'}, status=status.HTTP_404_NOT_FOUND)
