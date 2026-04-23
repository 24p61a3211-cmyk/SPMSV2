from rest_framework import serializers
from .models import StudentRisk, StudentIntervention


class StudentRiskSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    enrollment_id = serializers.CharField(source='student.enrollment_id', read_only=True)
    
    class Meta:
        model = StudentRisk
        fields = ('id', 'student', 'student_name', 'enrollment_id', 'risk_type', 'risk_level',
                  'risk_score', 'description', 'trigger_date', 'last_updated', 'intervention_required',
                  'status', 'resolved_date', 'resolution_notes')
        read_only_fields = ('id', 'trigger_date', 'last_updated')


class StudentInterventionSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    enrollment_id = serializers.CharField(source='student.enrollment_id', read_only=True)
    
    class Meta:
        model = StudentIntervention
        fields = ('id', 'student', 'student_name', 'enrollment_id', 'risk', 'intervention_type',
                  'description', 'advisor_name', 'intervention_date', 'follow_up_date', 'outcome',
                  'outcome_notes', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')
