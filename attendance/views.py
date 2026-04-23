from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import AttendanceRecord, CourseAttendanceStats, StudentAttendanceSummary
from .serializers import AttendanceRecordSerializer, CourseAttendanceStatsSerializer, StudentAttendanceSummarySerializer
from spms.access import get_accessible_students, is_staff_role
from spms.permissions import IsStaffOrReadOnly
from spms.services import refresh_student_metrics, refresh_students


class AttendanceRecordViewSet(viewsets.ModelViewSet):
    """
    API endpoints for attendance records.
    """
    queryset = AttendanceRecord.objects.all()
    serializer_class = AttendanceRecordSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [filters.OrderingFilter]
    ordering = ['-date']

    def get_queryset(self):
        queryset = AttendanceRecord.objects.all().select_related('student', 'course')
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
    def by_student_course(self, request):
        """Get attendance records for a student in a course."""
        student_id = request.query_params.get('student_id')
        course_id = request.query_params.get('course_id')
        semester = request.query_params.get('semester')
        
        if not all([student_id, course_id, semester]):
            return Response({'error': 'student_id, course_id, and semester parameters required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        records = self.get_queryset().filter(
            student_id=student_id,
            course_id=course_id,
            semester=semester
        )
        serializer = self.get_serializer(records, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def bulk_upload(self, request):
        """
        Bulk upload attendance records from CSV-like data.
        Expected format: List of dicts with student_id, course_id, date, status, semester
        """
        records_data = request.data.get('records', [])
        if not records_data:
            return Response({'error': 'records list required'}, status=status.HTTP_400_BAD_REQUEST)
        
        created_records = []
        errors = []
        touched_students = set()
        
        for idx, record_data in enumerate(records_data):
            try:
                record = AttendanceRecord.objects.create(**record_data)
                created_records.append(record)
                touched_students.add(record.student_id)
            except Exception as e:
                errors.append({'index': idx, 'error': str(e)})

        if touched_students:
            refresh_students(touched_students)
        
        return Response({
            'created': len(created_records),
            'errors': errors
        }, status=status.HTTP_201_CREATED)


class CourseAttendanceStatsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoints for course-level attendance statistics.
    """
    queryset = CourseAttendanceStats.objects.all()
    serializer_class = CourseAttendanceStatsSerializer
    permission_classes = [IsStaffOrReadOnly]

    def get_queryset(self):
        queryset = CourseAttendanceStats.objects.all().select_related('student', 'course')
        if is_staff_role(self.request.user):
            return queryset
        students = get_accessible_students(self.request.user)
        return queryset.filter(student__in=students)
    
    @action(detail=False, methods=['get'])
    def by_student_semester(self, request):
        """Get attendance stats for a student in a semester."""
        student_id = request.query_params.get('student_id')
        semester = request.query_params.get('semester')
        
        if not all([student_id, semester]):
            return Response({'error': 'student_id and semester parameters required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        stats = self.get_queryset().filter(student_id=student_id, semester=semester)
        serializer = self.get_serializer(stats, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_course(self, request):
        """Get attendance stats for all students in a course."""
        course_id = request.query_params.get('course_id')
        semester = request.query_params.get('semester')
        
        if not course_id:
            return Response({'error': 'course_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        query = {'course_id': course_id}
        if semester:
            query['semester'] = semester
        
        stats = self.get_queryset().filter(**query)
        serializer = self.get_serializer(stats, many=True)
        return Response(serializer.data)


class StudentAttendanceSummaryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoints for student-level attendance summaries.
    """
    queryset = StudentAttendanceSummary.objects.all()
    serializer_class = StudentAttendanceSummarySerializer
    permission_classes = [IsStaffOrReadOnly]

    def get_queryset(self):
        queryset = StudentAttendanceSummary.objects.all().select_related('student')
        if is_staff_role(self.request.user):
            return queryset
        students = get_accessible_students(self.request.user)
        return queryset.filter(student__in=students)
    
    @action(detail=False, methods=['get'])
    def by_student(self, request):
        """Get attendance summaries for a student."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        summaries = self.get_queryset().filter(student_id=student_id)
        serializer = self.get_serializer(summaries, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def at_risk(self, request):
        """Get students at attendance risk (below 75%)."""
        semester = request.query_params.get('semester')
        query = {'attendance_risk_level__in': ['high', 'critical']}
        if semester:
            query['semester'] = semester
        
        at_risk = self.get_queryset().filter(**query)
        serializer = self.get_serializer(at_risk, many=True)
        return Response(serializer.data)
