from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from students.models import Student
from courses.models import Course


class CoursePerformance(models.Model):
    """
    Course Performance model - stores grades and marks for each student-course enrollment.
    Based on 10-point CGPA scale used in Indian universities.
    """
    GRADE_CHOICES = (
        ('A1', 'A1 (Outstanding: 90-100%)'),
        ('A2', 'A2 (Excellent: 80-89%)'),
        ('B1', 'B1 (Very Good: 70-79%)'),
        ('B2', 'B2 (Good: 60-69%)'),
        ('C1', 'C1 (Satisfactory: 50-59%)'),
        ('C2', 'C2 (Pass: 40-49%)'),
        ('F', 'F (Fail: <40%)'),
    )
    
    GPAPOINT_MAPPING = {
        'A1': 10.0, 'A2': 9.0, 'B1': 8.0, 'B2': 7.0,
        'C1': 6.0, 'C2': 5.0, 'F': 0.0
    }
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='course_performances')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='performances')
    semester = models.IntegerField()
    
    # Marks
    internal_marks = models.DecimalField(max_digits=4, decimal_places=2, 
                                         validators=[MinValueValidator(0), MaxValueValidator(40)],
                                         blank=True, null=True)
    exam_marks = models.DecimalField(max_digits=4, decimal_places=2,
                                     validators=[MinValueValidator(0), MaxValueValidator(60)],
                                     blank=True, null=True)
    total_marks = models.DecimalField(max_digits=4, decimal_places=2, default=0.0,
                                      validators=[MinValueValidator(0), MaxValueValidator(100)])
    
    # Grade and GPA
    grade = models.CharField(max_length=2, choices=GRADE_CHOICES, blank=True, null=True)
    gpa = models.DecimalField(max_digits=3, decimal_places=1, 
                              validators=[MinValueValidator(0), MaxValueValidator(10)],
                              blank=True, null=True)
    
    # Status
    course_status = models.CharField(
        max_length=20,
        choices=(
            ('in_progress', 'In Progress'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
            ('incomplete', 'Incomplete'),
        ),
        default='in_progress'
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'course_performance'
        verbose_name = 'Course Performance'
        verbose_name_plural = 'Course Performances'
        unique_together = ('student', 'course', 'semester')
        indexes = [
            models.Index(fields=['student', 'semester']),
            models.Index(fields=['grade']),
            models.Index(fields=['gpa']),
        ]
    
    def __str__(self):
        return f"{self.student.enrollment_id} - {self.course.code} - Grade: {self.grade}"
    
    def calculate_total_marks(self):
        """Calculate total marks from internal and exam marks."""
        if self.internal_marks is None or self.exam_marks is None:
            return None
        return self.internal_marks + self.exam_marks
    
    def calculate_grade(self):
        """Calculate grade based on total marks."""
        if self.total_marks is None:
            return None
        
        marks = float(self.total_marks)
        if marks >= 90:
            return 'A1'
        elif marks >= 80:
            return 'A2'
        elif marks >= 70:
            return 'B1'
        elif marks >= 60:
            return 'B2'
        elif marks >= 50:
            return 'C1'
        elif marks >= 40:
            return 'C2'
        else:
            return 'F'
    
    def calculate_gpa(self):
        """Calculate GPA based on grade."""
        if self.grade:
            return self.GPAPOINT_MAPPING.get(self.grade, 0)
        return None
    
    def save(self, *args, **kwargs):
        """Auto-calculate total marks, grade, and GPA on save."""
        if self.internal_marks is not None and self.exam_marks is not None:
            self.total_marks = self.calculate_total_marks()
            self.grade = self.calculate_grade()
            self.gpa = self.calculate_gpa()
        
        if self.total_marks >= 40:
            self.course_status = 'completed'
        elif self.total_marks is not None and self.total_marks < 40:
            self.course_status = 'failed'
        
        super().save(*args, **kwargs)


class SemesterGPA(models.Model):
    """
    Semester GPA model - calculates semester GPA from all courses in that semester.
    """
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='semester_gpas')
    semester = models.IntegerField()
    
    # Semester Stats
    total_credits = models.IntegerField(default=0)
    earned_credits = models.IntegerField(default=0)
    total_gpa_points = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    semester_gpa = models.DecimalField(max_digits=3, decimal_places=2, default=0.0,
                                       validators=[MinValueValidator(0), MaxValueValidator(10)])
    
    # Metadata
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'semester_gpa'
        unique_together = ('student', 'semester')
        indexes = [
            models.Index(fields=['student', 'semester']),
            models.Index(fields=['semester_gpa']),
        ]
    
    def __str__(self):
        return f"{self.student.enrollment_id} - Sem {self.semester} - SGPA: {self.semester_gpa}"
    
    def calculate_semester_gpa(self):
        """Calculate SGPA based on course GPAs and credits."""
        from courses.models import Course
        
        performances = CoursePerformance.objects.filter(
            student=self.student,
            semester=self.semester,
            gpa__isnull=False
        )
        
        if not performances.exists():
            return 0.0
        
        total_gpa_points = 0
        total_credits = 0
        
        for perf in performances:
            if perf.gpa is not None:
                credits = perf.course.credits
                total_gpa_points += perf.gpa * credits
                total_credits += credits
        
        if total_credits == 0:
            return 0.0
        
        return round(total_gpa_points / total_credits, 2)


class CGPA(models.Model):
    """
    CGPA model - cumulative GPA across all semesters.
    """
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name='cgpa_record')
    cgpa = models.DecimalField(max_digits=3, decimal_places=2, default=0.0,
                               validators=[MinValueValidator(0), MaxValueValidator(10)])
    total_credits_earned = models.IntegerField(default=0)
    total_credits_attempted = models.IntegerField(default=0)
    semesters_completed = models.IntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'cgpa'
        verbose_name = 'CGPA'
        verbose_name_plural = 'CGPAs'
    
    def __str__(self):
        return f"{self.student.enrollment_id} - CGPA: {self.cgpa}"
    
    def calculate_cgpa(self):
        """Calculate CGPA from all semester GPAs."""
        semester_gpas = SemesterGPA.objects.filter(student=self.student)
        
        if not semester_gpas.exists():
            return 0.0
        
        total_gpa_points = 0
        total_credits = 0
        
        for sg in semester_gpas:
            total_gpa_points += sg.semester_gpa * sg.total_credits
            total_credits += sg.total_credits
        
        if total_credits == 0:
            return 0.0
        
        cgpa = round(total_gpa_points / total_credits, 2)
        self.cgpa = cgpa
        self.semesters_completed = semester_gpas.count()
        self.save()
        
        return cgpa
