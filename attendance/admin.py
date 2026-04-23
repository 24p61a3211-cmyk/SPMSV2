from django.contrib import admin
from .models import AttendanceRecord, CourseAttendanceStats, StudentAttendanceSummary


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'date', 'status', 'semester')
    list_filter = ('status', 'date', 'semester')
    search_fields = ('student__enrollment_id', 'course__code')
    fieldsets = (
        ('Attendance Information', {
            'fields': ('student', 'course', 'date', 'status', 'semester')
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('recorded_at',),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('recorded_at',)
    date_hierarchy = 'date'


@admin.register(CourseAttendanceStats)
class CourseAttendanceStatsAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'semester', 'attendance_percentage', 'total_classes')
    list_filter = ('semester', 'attendance_percentage')
    search_fields = ('student__enrollment_id', 'course__code')
    readonly_fields = ('last_updated',)


@admin.register(StudentAttendanceSummary)
class StudentAttendanceSummaryAdmin(admin.ModelAdmin):
    list_display = ('student', 'semester', 'overall_attendance_percentage', 'attendance_risk_level')
    list_filter = ('semester', 'attendance_risk_level')
    search_fields = ('student__enrollment_id',)
    readonly_fields = ('last_updated',)
