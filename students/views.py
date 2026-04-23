from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Student
from .serializers import StudentSerializer, StudentDetailSerializer
from spms.access import get_accessible_students
from spms.permissions import IsStaffOrReadOnly


class StudentViewSet(viewsets.ModelViewSet):
    """
    API endpoints for student management.
    """
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['enrollment_id', 'first_name', 'last_name', 'email']
    ordering_fields = ['enrollment_id', 'cgpa', 'current_semester', 'created_at']
    ordering = ['enrollment_id']

    def get_queryset(self):
        return get_accessible_students(self.request.user).order_by('enrollment_id')
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return StudentDetailSerializer
        return StudentSerializer
    
    @action(detail=False, methods=['get'])
    def at_risk(self, request):
        """Get students at academic risk (CGPA < 5.0)."""
        at_risk_students = self.get_queryset().filter(cgpa__lt=5.0)
        serializer = self.get_serializer(at_risk_students, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_semester(self, request):
        """Get students filtered by semester."""
        semester = request.query_params.get('semester')
        if semester:
            students = self.get_queryset().filter(current_semester=semester)
            serializer = self.get_serializer(students, many=True)
            return Response(serializer.data)
        return Response({'error': 'semester parameter required'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def by_status(self, request):
        """Get students filtered by status."""
        student_status = request.query_params.get('status')
        if student_status:
            students = self.get_queryset().filter(status=student_status)
            serializer = self.get_serializer(students, many=True)
            return Response(serializer.data)
        return Response({'error': 'status parameter required'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """Update student status."""
        student = self.get_object()
        new_status = request.data.get('status')
        if new_status not in dict(Student.STATUS_CHOICES):
            return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)
        student.status = new_status
        student.save()
        return Response(self.get_serializer(student).data)
