from django.contrib import admin
from .models import (
    UserProfile, Event, Purchase, 
    FormSubmission, EventFormSubmission, AdminAssignment, AdminCredential, Subhead
)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'created_at']
    list_filter = ['role', 'created_at']
    search_fields = ['user__username', 'user__email']


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['event_name', 'event_type', 'sub_superadmin', 'estimated_crowd', 'threshold', 'event_date', 'is_active']
    list_filter = ['event_type', 'is_active', 'event_date']
    search_fields = ['event_name', 'location']
    fieldsets = (
        ('Event Information', {
            'fields': ('sub_superadmin', 'event_name', 'event_type', 'description', 'location', 'event_date')
        }),
        ('Crowd Management', {
            'fields': ('estimated_crowd', 'threshold', 'number_of_admins'),
            'description': 'Threshold is the maximum crowd count before alerts are triggered. This affects heatmap coloring and alert generation.'
        }),
        ('SMS Alerts (Twilio)', {
            'fields': ('enable_sms_alerts', 'twilio_sid', 'twilio_auth_token', 'twilio_from_number', 'twilio_to_number'),
            'description': 'Configure Twilio SMS alerts. Get credentials from https://www.twilio.com/console. Phone numbers must include country code (e.g., +1234567890).'
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
    )


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount', 'payment_status', 'purchase_date']
    list_filter = ['payment_status', 'purchase_date']
    search_fields = ['user__username', 'transaction_id']


@admin.register(FormSubmission)
class FormSubmissionAdmin(admin.ModelAdmin):
    list_display = ['purchase', 'submitted_at']
    search_fields = ['purchase__user__username']


@admin.register(EventFormSubmission)
class EventFormSubmissionAdmin(admin.ModelAdmin):
    list_display = ['form_submission', 'event_type', 'estimated_crowd', 'number_of_admins', 'submitted_at']
    list_filter = ['event_type']


@admin.register(AdminCredential)
class AdminCredentialAdmin(admin.ModelAdmin):
    list_display = ['admin_id', 'sub_superadmin', 'event', 'is_used', 'created_at']
    list_filter = ['is_used', 'created_at']
    search_fields = ['admin_id', 'admin_code', 'sub_superadmin__user__username']
    readonly_fields = ['admin_id', 'admin_code', 'created_at']


@admin.register(AdminAssignment)
class AdminAssignmentAdmin(admin.ModelAdmin):
    list_display = ['sub_superadmin', 'admin_user', 'event', 'assigned_at', 'is_active']
    list_filter = ['is_active', 'assigned_at']
    search_fields = ['sub_superadmin__user__username', 'admin_user__user__username']


@admin.register(Subhead)
class SubheadAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'area', 'sub_superadmin', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'email', 'area', 'sub_superadmin__user__username']

