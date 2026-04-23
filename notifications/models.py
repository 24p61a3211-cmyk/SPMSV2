from django.db import models
from django.contrib.auth import get_user_model
from students.models import Student
from risks.models import StudentRisk


User = get_user_model()


class Notification(models.Model):
    """
    Notification model - stores in-app notifications.
    """
    NOTIFICATION_TYPE_CHOICES = (
        ('attendance_risk', 'Attendance Risk Alert'),
        ('academic_risk', 'Academic Risk Alert'),
        ('attendance_critical', 'Critical Attendance Alert'),
        ('academic_critical', 'Critical Academic Alert'),
        ('grade_alert', 'Grade Alert'),
        ('intervention', 'Intervention Update'),
        ('system', 'System Message'),
    )
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPE_CHOICES)
    title = models.CharField(max_length=255)
    message = models.TextField()
    
    # Optional links
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True)
    risk = models.ForeignKey(StudentRisk, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Status
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.recipient.username} - {self.title}"
    
    def mark_as_read(self):
        if not self.is_read:
            from django.utils import timezone
            self.is_read = True
            self.read_at = timezone.now()
            self.save()


class EmailLog(models.Model):
    """
    Email Log model - tracks email notifications sent.
    """
    recipient_email = models.EmailField()
    notification_type = models.CharField(max_length=50)
    student_name = models.CharField(max_length=255, blank=True)
    student_enrollment_id = models.CharField(max_length=50, blank=True)
    subject = models.CharField(max_length=255)
    sent_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=(
            ('sent', 'Sent'),
            ('failed', 'Failed'),
            ('bounced', 'Bounced'),
        ),
        default='sent'
    )
    error_message = models.TextField(blank=True, null=True)
    
    class Meta:
        db_table = 'email_logs'
        ordering = ['-sent_at']
    
    def __str__(self):
        return f"{self.recipient_email} - {self.notification_type} - {self.sent_at}"
