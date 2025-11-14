from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator


class UserProfile(models.Model):
    """
    Extended user profile with role information
    """
    ROLE_CHOICES = [
        ('superadmin', 'Super Admin'),
        ('sub_superadmin', 'Sub Super Admin'),
        ('admin', 'Admin'),
        ('regular', 'Regular User'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='regular')
    superadmin_id = models.CharField(max_length=50, unique=True, null=True, blank=True, help_text="Unique ID for sub_superadmin (generated after payment)")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"
    
    @property
    def is_superadmin(self):
        return self.role == 'superadmin'
    
    @property
    def is_sub_superadmin(self):
        return self.role == 'sub_superadmin'
    
    @property
    def is_admin(self):
        return self.role == 'admin'
    
    @property
    def is_regular(self):
        return self.role == 'regular'


class Event(models.Model):
    """
    Events organized by Sub Superadmins
    """
    EVENT_TYPE_CHOICES = [
        ('festival', 'Festival'),
        ('concert', 'Concert'),
        ('sports', 'Sports Event'),
        ('religious', 'Religious Gathering'),
        ('conference', 'Conference'),
        ('exhibition', 'Exhibition'),
        ('other', 'Other'),
    ]
    
    sub_superadmin = models.ForeignKey(
        UserProfile, 
        on_delete=models.CASCADE, 
        related_name='organized_events',
        limit_choices_to={'role': 'sub_superadmin'}
    )
    event_type = models.CharField(max_length=20, choices=EVENT_TYPE_CHOICES)
    event_name = models.CharField(max_length=200)
    estimated_crowd = models.IntegerField(validators=[MinValueValidator(1)])
    number_of_admins = models.IntegerField(validators=[MinValueValidator(1)])
    threshold = models.IntegerField(default=150, help_text="Alert threshold for crowd count")
    description = models.TextField(blank=True)
    event_date = models.DateTimeField(null=True, blank=True)
    location = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    # Twilio SMS Alert Settings
    enable_sms_alerts = models.BooleanField(default=False, help_text="Enable SMS alerts via Twilio")
    twilio_sid = models.CharField(max_length=100, blank=True, help_text="Twilio Account SID")
    twilio_auth_token = models.CharField(max_length=100, blank=True, help_text="Twilio Auth Token")
    twilio_from_number = models.CharField(max_length=20, blank=True, help_text="Twilio phone number (e.g., +1234567890)")
    twilio_to_number = models.CharField(max_length=20, blank=True, help_text="Recipient phone number for alerts (e.g., +1234567890)")
    
    def __str__(self):
        return f"{self.event_name} - {self.get_event_type_display()}"


class Purchase(models.Model):
    """
    Purchase records for users who buy services
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='purchases')
    purchase_date = models.DateTimeField(auto_now_add=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
        ],
        default='pending'
    )
    transaction_id = models.CharField(max_length=200, blank=True)
    
    def __str__(self):
        return f"Purchase by {self.user.username} - {self.payment_status}"


class FormSubmission(models.Model):
    """
    First form submission after purchase - stores event registration form data
    """
    purchase = models.OneToOneField(Purchase, on_delete=models.CASCADE, related_name='form_submission')
    submitted_at = models.DateTimeField(auto_now_add=True)
    
    # Form fields from event registration
    event_name = models.CharField(max_length=200)
    event_date = models.DateField()
    population = models.IntegerField(validators=[MinValueValidator(1)], help_text="Expected population")
    location = models.CharField(max_length=500)
    organizer_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    additional_info = models.TextField(blank=True)
    
    def __str__(self):
        return f"Form submission for {self.purchase.user.username} - {self.event_name}"


class EventFormSubmission(models.Model):
    """
    Second form submission with event details
    """
    form_submission = models.OneToOneField(
        FormSubmission, 
        on_delete=models.CASCADE, 
        related_name='event_form'
    )
    event_type = models.CharField(max_length=20, choices=Event.EVENT_TYPE_CHOICES)
    estimated_crowd = models.IntegerField(validators=[MinValueValidator(1)])
    number_of_admins = models.IntegerField(validators=[MinValueValidator(1)])
    submitted_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Event form for {self.form_submission.purchase.user.username}"


class AdminCredential(models.Model):
    """
    Admin login credentials (Code + ID system)
    """
    admin_id = models.CharField(max_length=50, unique=True, help_text="Unique ID for admin login")
    admin_code = models.CharField(max_length=100, help_text="Code for admin login")
    sub_superadmin = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='generated_admin_credentials',
        limit_choices_to={'role': 'sub_superadmin'}
    )
    admin_user = models.OneToOneField(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='admin_credential',
        limit_choices_to={'role': 'admin'},
        null=True,
        blank=True
    )
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='admin_credentials', null=True, blank=True)
    is_used = models.BooleanField(default=False, help_text="Whether this credential has been used to create an admin account")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Admin ID: {self.admin_id} (Code: {self.admin_code[:8]}...)"
    
    class Meta:
        unique_together = ['admin_id', 'admin_code']


class AdminAssignment(models.Model):
    """
    Admins appointed by Sub Superadmins
    """
    sub_superadmin = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='appointed_admins',
        limit_choices_to={'role': 'sub_superadmin'}
    )
    admin_user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='assigned_by',
        limit_choices_to={'role': 'admin'}
    )
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='assigned_admins', null=True, blank=True)
    credential = models.OneToOneField(AdminCredential, on_delete=models.SET_NULL, null=True, blank=True)
    assigned_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['sub_superadmin', 'admin_user', 'event']
    
    def __str__(self):
        return f"{self.admin_user.user.username} assigned by {self.sub_superadmin.user.username}"


class Subhead(models.Model):
    """
    Subhead/Sub-admin management - stores subhead information for area management
    """
    sub_superadmin = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='subheads',
        limit_choices_to={'role': 'sub_superadmin'}
    )
    name = models.CharField(max_length=200)
    email = models.EmailField()
    area = models.CharField(max_length=500, help_text="Area assigned to this subhead")
    password = models.CharField(max_length=255, blank=True, null=True, help_text="Hashed password for subhead login")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['sub_superadmin', 'email']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.area}"


class SubheadLogin(models.Model):
    """
    Custom login credentials for subheads
    """
    subhead = models.OneToOneField(Subhead, on_delete=models.CASCADE, related_name='login_credentials')
    login_id = models.CharField(max_length=100, unique=True, help_text="Unique login ID for subhead")
    password_hash = models.CharField(max_length=255, help_text="Hashed password")
    last_login = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"Login: {self.subhead.name} ({self.login_id})"


class CrowdAnalytics(models.Model):
    """
    Store crowd density analytics data for events
    """
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='analytics')
    timestamp = models.DateTimeField(auto_now_add=True)
    crowd_count = models.IntegerField(help_text="Current crowd count")
    density_map_data = models.TextField(blank=True, help_text="JSON string of density map data")
    model_used = models.CharField(max_length=20, choices=[('YOLO', 'YOLOv8'), ('CSRNet', 'CSRNet')], default='YOLO')
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['event', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.event.event_name} - {self.crowd_count} people at {self.timestamp}"
