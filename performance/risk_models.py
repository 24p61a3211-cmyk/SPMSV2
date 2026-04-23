from django.db import models
from students.models import Student
from courses.models import Course


class StudentRisk(models.Model):
    """
    Student Risk model - tracks attendance and academic risks.
    Core to the SPMS functionality.
    """
    RISK_TYPE_CHOICES = (
        ('attendance', 'Attendance Risk'),
        ('academic', 'Academic Risk'),
        ('conduct', 'Conduct Risk'),
    )
    
    RISK_LEVEL_CHOICES = (
        ('critical', 'CRITICAL (<60% or CGPA <5.0)'),
        ('high', 'HIGH (60-74% or CGPA 5.0-5.9)'),
        ('medium', 'MEDIUM (75-79% attendance)'),
        ('low', 'LOW (Normal)'),
    )
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='risks')
    risk_type = models.CharField(max_length=30, choices=RISK_TYPE_CHOICES)
    risk_level = models.CharField(max_length=20, choices=RISK_LEVEL_CHOICES)
    risk_score = models.IntegerField(default=0, help_text="Risk score 0-100")
    
    # Details
    description = models.TextField()
    trigger_date = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    
    # Resolution
    intervention_required = models.BooleanField(default=True)
    status = models.CharField(
        max_length=20,
        choices=(
            ('new', 'New'),
            ('acknowledged', 'Acknowledged'),
            ('in_progress', 'In Progress'),
            ('resolved', 'Resolved'),
        ),
        default='new'
    )
    resolved_date = models.DateTimeField(blank=True, null=True)
    resolution_notes = models.TextField(blank=True, null=True)
    
    class Meta:
        db_table = 'student_risks'
        verbose_name = 'Student Risk'
        verbose_name_plural = 'Student Risks'
        unique_together = ('student', 'risk_type')
        indexes = [
            models.Index(fields=['student', 'risk_type']),
            models.Index(fields=['risk_level']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.student.enrollment_id} - {self.get_risk_type_display()} ({self.get_risk_level_display()})"


class StudentIntervention(models.Model):
    """
    Student Intervention model - tracks interventions for at-risk students.
    """
    INTERVENTION_TYPE_CHOICES = (
        ('academic_counseling', 'Academic Counseling'),
        ('mentoring', 'Mentoring'),
        ('attendance_warning', 'Attendance Warning'),
        ('probation', 'Academic Probation'),
        ('workshop', 'Workshop/Training'),
        ('parent_meeting', 'Parent Meeting'),
        ('other', 'Other'),
    )
    
    OUTCOME_CHOICES = (
        ('ongoing', 'Ongoing'),
        ('improved', 'Improved'),
        ('no_change', 'No Change'),
        ('worsened', 'Worsened'),
        ('inconclusive', 'Inconclusive'),
    )
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='interventions')
    risk = models.ForeignKey(StudentRisk, on_delete=models.SET_NULL, null=True, blank=True)
    
    intervention_type = models.CharField(max_length=50, choices=INTERVENTION_TYPE_CHOICES)
    description = models.TextField()
    advisor_name = models.CharField(max_length=255, blank=True, null=True)
    
    intervention_date = models.DateField()
    follow_up_date = models.DateField(blank=True, null=True)
    
    outcome = models.CharField(max_length=20, choices=OUTCOME_CHOICES, default='ongoing', blank=True)
    outcome_notes = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'student_interventions'
        verbose_name = 'Student Intervention'
        verbose_name_plural = 'Student Interventions'
        ordering = ['-intervention_date']
    
    def __str__(self):
        return f"{self.student.enrollment_id} - {self.get_intervention_type_display()} - {self.intervention_date}"
