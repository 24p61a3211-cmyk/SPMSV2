from django.contrib import admin
from .models import Notification, EmailLog


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'notification_type', 'title', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('recipient__username', 'title', 'message')
    readonly_fields = ('created_at', 'read_at')
    fieldsets = (
        ('Notification', {
            'fields': ('recipient', 'notification_type', 'title', 'message')
        }),
        ('Links', {
            'fields': ('student', 'risk'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_read', 'created_at', 'read_at')
        }),
    )


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ('recipient_email', 'notification_type', 'student_enrollment_id', 'status', 'sent_at')
    list_filter = ('status', 'notification_type', 'sent_at')
    search_fields = ('recipient_email', 'student_enrollment_id', 'student_name')
    readonly_fields = ('sent_at',)
