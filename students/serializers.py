from rest_framework import serializers
from .models import Student


class StudentSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    parent_username = serializers.CharField(source='parent.username', read_only=True)
    
    class Meta:
        model = Student
        fields = ('id', 'enrollment_id', 'first_name', 'last_name', 'full_name', 'email', 
                  'phone', 'parent', 'parent_username', 'program', 'specialization', 'admission_year', 'current_semester',
                  'cgpa', 'status', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at', 'cgpa')
    
    def get_full_name(self, obj):
        return obj.get_full_name()


class StudentDetailSerializer(StudentSerializer):
    """Detailed student serializer with additional computed fields."""
    is_at_risk = serializers.SerializerMethodField()
    
    class Meta(StudentSerializer.Meta):
        fields = StudentSerializer.Meta.fields + ('is_at_risk',)
    
    def get_is_at_risk(self, obj):
        return obj.is_at_risk()
