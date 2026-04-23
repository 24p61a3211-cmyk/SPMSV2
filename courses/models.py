from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from users.models import CustomUser


class Course(models.Model):
    """
    Course model - represents courses in Indian curriculum.
    Based on CBCS (Choice Based Credit System).
    """
    COURSE_TYPE_CHOICES = (
        ('core', 'Core Course'),
        ('elective', 'Elective Course'),
        ('skill_enhancement', 'Skill Enhancement'),
        ('lab', 'Lab/Practical'),
        ('project', 'Project Work'),
    )
    
    code = models.CharField(max_length=20, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    course_type = models.CharField(max_length=30, choices=COURSE_TYPE_CHOICES)
    credits = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(6)])
    semester = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(8)])
    program = models.CharField(max_length=100)  # e.g., B.Tech, B.Sc
    
    # Course Instructor/Teacher
    instructor = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, 
                                   related_name='courses_taught', limit_choices_to={'role': 'teacher'})
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'courses'
        verbose_name = 'Course'
        verbose_name_plural = 'Courses'
        ordering = ['semester', 'code']
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['semester']),
            models.Index(fields=['program']),
        ]
        unique_together = ('code', 'program', 'semester')
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class Enrollment(models.Model):
    """
    Enrollment model - maps students to courses.
    """
    STATUS_CHOICES = (
        ('enrolled', 'Enrolled'),
        ('completed', 'Completed'),
        ('dropped', 'Dropped'),
        ('failed', 'Failed'),
    )
    
    from students.models import Student
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    semester = models.IntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='enrolled')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'course_enrollments'
        verbose_name = 'Enrollment'
        verbose_name_plural = 'Enrollments'
        unique_together = ('student', 'course', 'semester')
        indexes = [
            models.Index(fields=['student', 'semester']),
            models.Index(fields=['course', 'semester']),
        ]
    
    def __str__(self):
        return f"{self.student.enrollment_id} - {self.course.code}"
