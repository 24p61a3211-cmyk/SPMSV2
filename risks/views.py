from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import StudentRisk, StudentIntervention
from .serializers import StudentRiskSerializer, StudentInterventionSerializer
from spms.access import get_accessible_students, is_staff_role
from spms.permissions import IsStaffOrReadOnly


class StudentRiskViewSet(viewsets.ModelViewSet):
    """
    API endpoints for student risk management.
    """
    queryset = StudentRisk.objects.all()
    serializer_class = StudentRiskSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [filters.OrderingFilter]
    ordering = ['-last_updated']

    def get_queryset(self):
        queryset = StudentRisk.objects.all().select_related('student')
        if is_staff_role(self.request.user):
            return queryset
        students = get_accessible_students(self.request.user)
        return queryset.filter(student__in=students)
    
    @action(detail=False, methods=['get'])
    def by_student(self, request):
        """Get all risks for a student."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        risks = self.get_queryset().filter(student_id=student_id)
        serializer = self.get_serializer(risks, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def critical_risks(self, request):
        """Get all CRITICAL risk students."""
        risks = self.get_queryset().filter(risk_level='critical')
        serializer = self.get_serializer(risks, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def high_risks(self, request):
        """Get all HIGH risk students."""
        risks = self.get_queryset().filter(risk_level='high')
        serializer = self.get_serializer(risks, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def unresolved(self, request):
        """Get unresolved risks."""
        risks = self.get_queryset().filter(status__in=['new', 'acknowledged', 'in_progress'])
        serializer = self.get_serializer(risks, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['patch'])
    def mark_resolved(self, request, pk=None):
        """Mark a risk as resolved."""
        risk = self.get_object()
        risk.status = 'resolved'
        risk.resolution_notes = request.data.get('resolution_notes', '')
        from django.utils import timezone
        risk.resolved_date = timezone.now()
        risk.save()
        return Response(self.get_serializer(risk).data)


class StudentInterventionViewSet(viewsets.ModelViewSet):
    """
    API endpoints for student interventions.
    """
    queryset = StudentIntervention.objects.all()
    serializer_class = StudentInterventionSerializer
    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [filters.OrderingFilter]
    ordering = ['-intervention_date']

    def get_queryset(self):
        queryset = StudentIntervention.objects.all().select_related('student', 'risk')
        if is_staff_role(self.request.user):
            return queryset
        students = get_accessible_students(self.request.user)
        return queryset.filter(student__in=students)
    
    @action(detail=False, methods=['get'])
    def by_student(self, request):
        """Get interventions for a student."""
        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({'error': 'student_id parameter required'},
                          status=status.HTTP_400_BAD_REQUEST)
        
        interventions = self.get_queryset().filter(student_id=student_id)
        serializer = self.get_serializer(interventions, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def pending_follow_up(self, request):
        """Get interventions with pending follow-up."""
        from django.utils import timezone
        from datetime import timedelta
        today = timezone.now().date()
        interventions = self.get_queryset().filter(
            follow_up_date__lte=today,
            outcome='ongoing'
        )
        serializer = self.get_serializer(interventions, many=True)
        return Response(serializer.data)
