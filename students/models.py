from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class Student(models.Model):
    """
    Student model - stores basic student information.
    """
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('probation', 'Academic Probation'),
        ('suspended', 'Suspended'),
        ('graduated', 'Graduated'),
    )
    
    enrollment_id = models.CharField(max_length=50, unique=True, db_index=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    parent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='linked_students',
        blank=True,
        null=True,
        limit_choices_to={'role': 'parent'},
    )
    
    # Academic Info
    program = models.CharField(max_length=100)  # e.g., B.Tech, B.Sc, B.A
    specialization = models.CharField(max_length=100, blank=True, null=True)
    admission_year = models.IntegerField(validators=[MinValueValidator(2000), MaxValueValidator(2100)])
    current_semester = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(8)])
    
    # Academic Standing
    cgpa = models.DecimalField(max_digits=3, decimal_places=2, default=0.0, 
                               validators=[MinValueValidator(0), MaxValueValidator(10)])
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'students'
        verbose_name = 'Student'
        verbose_name_plural = 'Students'
        ordering = ['enrollment_id']
        indexes = [
            models.Index(fields=['enrollment_id']),
            models.Index(fields=['email']),
            models.Index(fields=['parent']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.enrollment_id} - {self.get_full_name()}"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def is_at_risk(self):
        """Check if student is at academic risk based on CGPA."""
        return self.cgpa < 5.0
