from django.core.mail import send_mail
from django.conf import settings
from .models import Notification, EmailLog
from students.models import Student
from risks.models import StudentRisk


def send_risk_alert_email(student: Student, risk_level: str, risk_type: str, parent_email: str):
    """
    Send email alert to parent when student enters risk zone.
    """
    subject = f"Alert: Your child {student.get_full_name()} is at {risk_level} risk"
    
    if risk_level == 'critical':
        message = f"""
Dear Parent,

This is a CRITICAL alert regarding your child's academic progress.

Student: {student.get_full_name()}
Enrollment ID: {student.enrollment_id}
Program: {student.program}

Risk Type: {risk_type}
Risk Level: {risk_level}

Your child requires immediate intervention. Please contact the college immediately.

Best regards,
SPMS - Student Progress Monitoring System
        """
    elif risk_level == 'high':
        message = f"""
Dear Parent,

This is an alert regarding your child's academic progress.

Student: {student.get_full_name()}
Enrollment ID: {student.enrollment_id}

Risk Type: {risk_type}
Risk Level: {risk_level}

We recommend that you monitor your child's progress closely and consider scheduling a meeting with the academic advisor.

Best regards,
SPMS - Student Progress Monitoring System
        """
    else:
        message = f"""
Dear Parent,

We are sending this notification to keep you informed about your child's academic progress.

Student: {student.get_full_name()}
Enrollment ID: {student.enrollment_id}

Risk Type: {risk_type}
Risk Level: {risk_level}

Please keep monitoring your child's progress. If you have any concerns, please reach out to the college.

Best regards,
SPMS - Student Progress Monitoring System
        """
    
    try:
        send_mail(
            subject,
            message,
            settings.EMAIL_HOST_USER or 'noreply@spms.edu',
            [parent_email],
            fail_silently=False,
        )
        
        # Log the email
        EmailLog.objects.create(
            recipient_email=parent_email,
            notification_type=risk_type,
            student_name=student.get_full_name(),
            student_enrollment_id=student.enrollment_id,
            subject=subject,
            status='sent'
        )
        
        return True
    except Exception as e:
        EmailLog.objects.create(
            recipient_email=parent_email,
            notification_type=risk_type,
            student_name=student.get_full_name(),
            student_enrollment_id=student.enrollment_id,
            subject=subject,
            status='failed',
            error_message=str(e)
        )
        return False


def create_risk_notification(user, student: Student, risk: StudentRisk):
    """
    Create in-app notification for risk alert.
    """
    title = f"Risk Alert: {risk.get_risk_type_display()}"
    message = f"{student.get_full_name()} has entered {risk.get_risk_level_display()} status.\n\n{risk.description}"
    
    notification_type_map = {
        'attendance': 'attendance_risk',
        'academic': 'academic_risk',
    }
    
    notification_type = notification_type_map.get(risk.risk_type, 'system')
    if risk.risk_level == 'critical':
        notification_type = f"{risk.risk_type}_critical"
    
    Notification.objects.update_or_create(
        recipient=user,
        risk=risk,
        defaults={
            'notification_type': notification_type,
            'title': title,
            'message': message,
            'student': student,
            'is_read': False,
            'read_at': None,
        },
    )
