from rest_framework import serializers
from .models import Notification, EmailLog


class NotificationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True, allow_null=True)
    
    class Meta:
        model = Notification
        fields = ('id', 'notification_type', 'title', 'message', 'student', 'student_name',
                  'risk', 'is_read', 'created_at', 'read_at')
        read_only_fields = ('id', 'created_at', 'read_at')


class EmailLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailLog
        fields = ('id', 'recipient_email', 'notification_type', 'student_name', 'student_enrollment_id',
                  'subject', 'sent_at', 'status', 'error_message')
        read_only_fields = ('id', 'sent_at')
