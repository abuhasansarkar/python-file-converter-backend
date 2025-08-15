from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid
import secrets
import string


class SupportTicket(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    CATEGORY_CHOICES = [
        ('technical', 'Technical Issue'),
        ('billing', 'Billing Question'),
        ('feature', 'Feature Request'),
        ('bug', 'Bug Report'),
        ('account', 'Account Issue'),
        ('other', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tickets')
    subject = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    
    # Agent assignment
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='assigned_tickets'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    user_agent = models.TextField(blank=True, help_text="Browser/client information")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'priority']),
            models.Index(fields=['user', 'created_at']),
        ]

    def __str__(self):
        return f"Ticket {self.id}: {self.subject} ({self.status})"
    
    def save(self, *args, **kwargs):
        if self.status == 'resolved' and not self.resolved_at:
            self.resolved_at = timezone.now()
        super().save(*args, **kwargs)


class TicketResponse(models.Model):
    RESPONSE_TYPE_CHOICES = [
        ('user', 'User Reply'),
        ('agent', 'Agent Reply'),
        ('system', 'System Message'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='responses')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.TextField()
    response_type = models.CharField(max_length=10, choices=RESPONSE_TYPE_CHOICES, default='user')
    is_internal = models.BooleanField(default=False, help_text="Internal note not visible to customer")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Response to {self.ticket.id} by {self.user.email}"


class FAQ(models.Model):
    CATEGORY_CHOICES = [
        ('general', 'General'),
        ('account', 'Account Management'),
        ('billing', 'Billing & Payments'),
        ('conversion', 'File Conversion'),
        ('technical', 'Technical Support'),
        ('security', 'Security & Privacy'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.CharField(max_length=500)
    answer = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='general')
    is_featured = models.BooleanField(default=False)
    view_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_featured', '-view_count', 'question']
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"

    def __str__(self):
        return self.question
    
    def increment_view_count(self):
        self.view_count += 1
        self.save(update_fields=['view_count'])


class Feedback(models.Model):
    RATING_CHOICES = [
        (1, '1 - Very Poor'),
        (2, '2 - Poor'),
        (3, '3 - Average'),
        (4, '4 - Good'),
        (5, '5 - Excellent'),
    ]
    
    FEEDBACK_TYPE_CHOICES = [
        ('general', 'General Feedback'),
        ('feature', 'Feature Request'),
        ('bug', 'Bug Report'),
        ('ui_ux', 'User Interface/Experience'),
        ('performance', 'Performance'),
        ('support', 'Support Experience'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='feedback')
    feedback_type = models.CharField(max_length=20, choices=FEEDBACK_TYPE_CHOICES, default='general')
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES)
    comments = models.TextField()
    
    # Additional context
    page_url = models.URLField(blank=True, help_text="Page where feedback was submitted")
    user_agent = models.TextField(blank=True)
    
    # Status tracking
    is_reviewed = models.BooleanField(default=False)
    admin_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Feedback from {self.user.email} - {self.rating}/5"


class ReferralCode(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='referral_code')
    code = models.CharField(max_length=20, unique=True, db_index=True)
    
    # Referral benefits
    discount_percentage = models.PositiveSmallIntegerField(default=10)
    referrer_bonus_pages = models.PositiveIntegerField(default=100)
    referee_bonus_pages = models.PositiveIntegerField(default=50)
    
    # Usage tracking
    usage_count = models.PositiveIntegerField(default=0)
    max_usage = models.PositiveIntegerField(default=100, help_text="Maximum number of times this code can be used")
    
    # Status
    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.email}'s referral code: {self.code}"
    
    def save(self, *args, **kwargs):
        if not self.code:
            self.code = self.generate_code()
        super().save(*args, **kwargs)
    
    def generate_code(self):
        """Generate a unique referral code"""
        while True:
            # Create code: USER + random 6 chars
            random_part = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
            code = f"REF{random_part}"
            
            if not ReferralCode.objects.filter(code=code).exists():
                return code
    
    def can_be_used(self):
        """Check if the referral code can still be used"""
        if not self.is_active:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        if self.usage_count >= self.max_usage:
            return False
        return True
    
    def use_code(self):
        """Mark the code as used (increment usage count)"""
        if self.can_be_used():
            self.usage_count += 1
            self.save(update_fields=['usage_count'])
            return True
        return False


class ReferralUsage(models.Model):
    """Track individual uses of referral codes"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    referral_code = models.ForeignKey(ReferralCode, on_delete=models.CASCADE, related_name='usages')
    used_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='referral_usages')
    
    # Benefits applied
    discount_applied = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    bonus_pages_awarded = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['referral_code', 'used_by']  # Prevent duplicate usage by same user

    def __str__(self):
        return f"{self.used_by.email} used {self.referral_code.code}"


class SecurityLog(models.Model):
    """Log security-related events"""
    EVENT_TYPES = [
        ('login_success', 'Successful Login'),
        ('login_failed', 'Failed Login'),
        ('password_change', 'Password Change'),
        ('account_locked', 'Account Locked'),
        ('suspicious_activity', 'Suspicious Activity'),
        ('rate_limit_exceeded', 'Rate Limit Exceeded'),
        ('invalid_token', 'Invalid Token'),
        ('file_upload_blocked', 'File Upload Blocked'),
        # Additional types referenced in middleware/views
        ('suspicious_request', 'Suspicious Request'),
        ('ticket_created', 'Support Ticket Created'),
        ('feedback_submitted', 'Feedback Submitted'),
        ('referral_applied', 'Referral Applied'),
        ('authentication_failed', 'Authentication Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    event_type = models.CharField(max_length=30, choices=EVENT_TYPES)
    description = models.TextField()
    
    # Request metadata
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    request_path = models.CharField(max_length=500, blank=True)
    
    # Additional data
    metadata = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event_type', 'created_at']),
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['ip_address', 'created_at']),
        ]

    def __str__(self):
        user_info = f" by {self.user.email}" if self.user else ""
        return f"{self.event_type}{user_info} at {self.created_at}"
