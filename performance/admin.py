from django.contrib import admin
from .models import CoursePerformance, SemesterGPA, CGPA


@admin.register(CoursePerformance)
class CoursePerformanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'semester', 'total_marks', 'grade', 'gpa', 'course_status')
    list_filter = ('grade', 'course_status', 'semester')
    search_fields = ('student__enrollment_id', 'course__code')
    readonly_fields = ('total_marks', 'grade', 'gpa', 'course_status', 'created_at', 'updated_at')
    fieldsets = (
        ('Course Information', {
            'fields': ('student', 'course', 'semester')
        }),
        ('Marks', {
            'fields': ('internal_marks', 'exam_marks', 'total_marks')
        }),
        ('Grade and GPA', {
            'fields': ('grade', 'gpa', 'course_status')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(SemesterGPA)
class SemesterGPAAdmin(admin.ModelAdmin):
    list_display = ('student', 'semester', 'semester_gpa', 'total_credits', 'earned_credits')
    list_filter = ('semester',)
    search_fields = ('student__enrollment_id',)
    readonly_fields = ('semester_gpa', 'last_updated')


@admin.register(CGPA)
class CGPAAdmin(admin.ModelAdmin):
    list_display = ('student', 'cgpa', 'total_credits_earned', 'total_credits_attempted', 'semesters_completed')
    list_filter = ('cgpa',)
    search_fields = ('student__enrollment_id',)
    readonly_fields = ('cgpa', 'last_updated')
