from django.contrib import admin
from .models import Course, Enrollment


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'course_type', 'credits', 'semester', 'program', 'instructor')
    list_filter = ('course_type', 'semester', 'program')
    search_fields = ('code', 'name')
    fieldsets = (
        ('Course Information', {
            'fields': ('code', 'name', 'description', 'course_type')
        }),
        ('Academic Details', {
            'fields': ('credits', 'semester', 'program', 'instructor')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'semester', 'status', 'enrolled_at')
    list_filter = ('status', 'semester')
    search_fields = ('student__enrollment_id', 'course__code')
    fieldsets = (
        ('Enrollment Information', {
            'fields': ('student', 'course', 'semester', 'status')
        }),
        ('Metadata', {
            'fields': ('enrolled_at',),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('enrolled_at',)
