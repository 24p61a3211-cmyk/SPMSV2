from rest_framework import serializers
from .models import CoursePerformance, SemesterGPA, CGPA


class CoursePerformanceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    
    class Meta:
        model = CoursePerformance
        fields = ('id', 'student', 'student_name', 'course', 'course_name', 'course_code',
                  'semester', 'internal_marks', 'exam_marks', 'total_marks', 'grade', 'gpa',
                  'course_status', 'created_at', 'updated_at')
        read_only_fields = ('id', 'total_marks', 'grade', 'gpa', 'course_status', 'created_at', 'updated_at')


class SemesterGPASerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    enrollment_id = serializers.CharField(source='student.enrollment_id', read_only=True)
    
    class Meta:
        model = SemesterGPA
        fields = ('id', 'student', 'student_name', 'enrollment_id', 'semester',
                  'total_credits', 'earned_credits', 'total_gpa_points', 'semester_gpa', 'last_updated')
        read_only_fields = ('id', 'semester_gpa', 'last_updated')


class CGPASerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    enrollment_id = serializers.CharField(source='student.enrollment_id', read_only=True)
    
    class Meta:
        model = CGPA
        fields = ('id', 'student', 'student_name', 'enrollment_id', 'cgpa',
                  'total_credits_earned', 'total_credits_attempted', 'semesters_completed', 'last_updated')
        read_only_fields = ('id', 'cgpa', 'last_updated')
