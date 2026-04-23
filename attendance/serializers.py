from rest_framework import serializers
from .models import AttendanceRecord, CourseAttendanceStats, StudentAttendanceSummary


class AttendanceRecordSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    
    class Meta:
        model = AttendanceRecord
        fields = ('id', 'student', 'student_name', 'course', 'course_name', 'course_code',
                  'date', 'status', 'semester', 'notes', 'recorded_at')
        read_only_fields = ('id', 'recorded_at')


class CourseAttendanceStatsSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    
    class Meta:
        model = CourseAttendanceStats
        fields = ('id', 'student', 'student_name', 'course', 'course_name', 'course_code',
                  'semester', 'total_classes', 'classes_present', 'classes_absent', 'classes_leave',
                  'attendance_percentage', 'last_updated')
        read_only_fields = ('id', 'last_updated')


class StudentAttendanceSummarySerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    enrollment_id = serializers.CharField(source='student.enrollment_id', read_only=True)
    
    class Meta:
        model = StudentAttendanceSummary
        fields = ('id', 'student', 'student_name', 'enrollment_id', 'semester',
                  'total_classes', 'classes_present', 'classes_absent', 'classes_leave',
                  'overall_attendance_percentage', 'attendance_risk_level', 'last_updated')
        read_only_fields = ('id', 'last_updated')
