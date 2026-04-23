from django.contrib import admin
from .models import StudentRisk, StudentIntervention


@admin.register(StudentRisk)
class StudentRiskAdmin(admin.ModelAdmin):
    list_display = ('student', 'risk_type', 'risk_level', 'status', 'trigger_date')
    list_filter = ('risk_type', 'risk_level', 'status', 'trigger_date')
    search_fields = ('student__enrollment_id',)
    readonly_fields = ('trigger_date', 'last_updated')
    fieldsets = (
        ('Risk Information', {
            'fields': ('student', 'risk_type', 'risk_level', 'risk_score', 'description')
        }),
        ('Status', {
            'fields': ('status', 'intervention_required', 'resolved_date', 'resolution_notes')
        }),
        ('Metadata', {
            'fields': ('trigger_date', 'last_updated'),
            'classes': ('collapse',)
        }),
    )


@admin.register(StudentIntervention)
class StudentInterventionAdmin(admin.ModelAdmin):
    list_display = ('student', 'intervention_type', 'intervention_date', 'follow_up_date', 'outcome')
    list_filter = ('intervention_type', 'outcome', 'intervention_date')
    search_fields = ('student__enrollment_id', 'advisor_name')
    fieldsets = (
        ('Intervention Information', {
            'fields': ('student', 'risk', 'intervention_type', 'description', 'advisor_name')
        }),
        ('Timeline', {
            'fields': ('intervention_date', 'follow_up_date')
        }),
        ('Outcome', {
            'fields': ('outcome', 'outcome_notes')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('created_at', 'updated_at')
