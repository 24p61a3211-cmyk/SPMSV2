from django.contrib import admin
from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('enrollment_id', 'get_full_name', 'email', 'parent', 'program', 'current_semester', 'cgpa', 'status')
    list_filter = ('status', 'program', 'current_semester', 'admission_year', 'parent')
    search_fields = ('enrollment_id', 'first_name', 'last_name', 'email', 'parent__username')
    fieldsets = (
        ('Personal Information', {
            'fields': ('enrollment_id', 'first_name', 'last_name', 'email', 'phone', 'date_of_birth', 'parent')
        }),
        ('Academic Information', {
            'fields': ('program', 'specialization', 'admission_year', 'current_semester')
        }),
        ('Academic Standing', {
            'fields': ('cgpa', 'status')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('created_at', 'updated_at', 'cgpa')
    
    def get_full_name(self, obj):
        return obj.get_full_name()
    get_full_name.short_description = 'Full Name'
