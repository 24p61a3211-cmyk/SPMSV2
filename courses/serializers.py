from rest_framework import serializers
from .models import Course, Enrollment


class CourseSerializer(serializers.ModelSerializer):
    instructor_name = serializers.CharField(source='instructor.get_full_name', read_only=True)
    
    class Meta:
        model = Course
        fields = ('id', 'code', 'name', 'description', 'course_type', 'credits', 
                  'semester', 'program', 'instructor', 'instructor_name', 'created_at')
        read_only_fields = ('id', 'created_at')


class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    
    class Meta:
        model = Enrollment
        fields = ('id', 'student', 'student_name', 'course', 'course_name', 'course_code',
                  'semester', 'status', 'enrolled_at')
        read_only_fields = ('id', 'enrolled_at')
