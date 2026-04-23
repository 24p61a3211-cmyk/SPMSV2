from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from students.models import Student
from courses.models import Course


class AttendanceRecord(models.Model):
    """
    Attendance Record model - tracks daily attendance for students.
    """
    STATUS_CHOICES = (
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('leave', 'Leave'),
    )
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendance_records')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField(db_index=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    semester = models.IntegerField()
    notes = models.TextField(blank=True, null=True)
    recorded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'attendance_records'
        verbose_name = 'Attendance Record'
        verbose_name_plural = 'Attendance Records'
        unique_together = ('student', 'course', 'date', 'semester')
        indexes = [
            models.Index(fields=['student', 'course', 'semester']),
            models.Index(fields=['date']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.student.enrollment_id} - {self.course.code} - {self.date} ({self.status})"


class CourseAttendanceStats(models.Model):
    """
    Course Attendance Stats - cached statistics for attendance per student per course.
    This helps with efficient querying for attendance percentages.
    """
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    semester = models.IntegerField()
    
    total_classes = models.IntegerField(default=0)
    classes_present = models.IntegerField(default=0)
    classes_absent = models.IntegerField(default=0)
    classes_leave = models.IntegerField(default=0)
    attendance_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.0,
                                               validators=[MinValueValidator(0), MaxValueValidator(100)])
    
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'course_attendance_stats'
        unique_together = ('student', 'course', 'semester')
        indexes = [
            models.Index(fields=['student', 'semester']),
            models.Index(fields=['attendance_percentage']),
        ]
    
    def __str__(self):
        return f"{self.student.enrollment_id} - {self.course.code} - {self.attendance_percentage}%"
    
    def calculate_percentage(self):
        """Calculate attendance percentage (eligible classes only: present + leave)."""
        if self.total_classes == 0:
            return 0
        eligible_classes = self.classes_present + self.classes_leave
        return round((eligible_classes / self.total_classes) * 100, 2)


class StudentAttendanceSummary(models.Model):
    """
    Student Attendance Summary - overall attendance across all courses for a semester.
    """
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendance_summaries')
    semester = models.IntegerField()
    
    total_classes = models.IntegerField(default=0)
    classes_present = models.IntegerField(default=0)
    classes_absent = models.IntegerField(default=0)
    classes_leave = models.IntegerField(default=0)
    overall_attendance_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.0,
                                                        validators=[MinValueValidator(0), MaxValueValidator(100)])
    
    attendance_risk_level = models.CharField(
        max_length=20,
        choices=(
            ('good', 'Good (80%+)'),
            ('medium', 'Medium (75-79%)'),
            ('high', 'High (60-74%)'),
            ('critical', 'Critical (<60%)'),
        ),
        default='good'
    )
    
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'student_attendance_summary'
        unique_together = ('student', 'semester')
        indexes = [
            models.Index(fields=['student', 'semester']),
            models.Index(fields=['attendance_risk_level']),
        ]
    
    def __str__(self):
        return f"{self.student.enrollment_id} - Sem {self.semester} - {self.overall_attendance_percentage}%"
    
    def calculate_percentage(self):
        """Calculate overall attendance percentage."""
        if self.total_classes == 0:
            return 0
        eligible_classes = self.classes_present + self.classes_leave
        return round((eligible_classes / self.total_classes) * 100, 2)
    
    def update_risk_level(self):
        """Update risk level based on attendance percentage."""
        if self.overall_attendance_percentage >= 80:
            self.attendance_risk_level = 'good'
        elif self.overall_attendance_percentage >= 75:
            self.attendance_risk_level = 'medium'
        elif self.overall_attendance_percentage >= 60:
            self.attendance_risk_level = 'high'
        else:
            self.attendance_risk_level = 'critical'
