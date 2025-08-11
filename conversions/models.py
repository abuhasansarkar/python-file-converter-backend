from django.db import models
from django.conf import settings
import uuid
import os
import json


def upload_file_path(instance, filename):
    """Generate upload path: uploads/user_id/original/uuid_filename"""
    ext = filename.split('.')[-1] if '.' in filename else ''
    unique_filename = f"{uuid.uuid4().hex}.{ext}" if ext else str(uuid.uuid4().hex)
    return f"uploads/{instance.owner.id}/original/{unique_filename}"


def converted_file_path(instance, filename):
    """Generate converted file path: uploads/user_id/converted/uuid_filename"""
    ext = filename.split('.')[-1] if '.' in filename else ''
    unique_filename = f"{uuid.uuid4().hex}.{ext}" if ext else str(uuid.uuid4().hex)
    return f"uploads/{instance.source_file.owner.id}/converted/{unique_filename}"


def batch_file_path(instance, filename):
    """Generate batch file path: uploads/user_id/batch/uuid_filename"""
    ext = filename.split('.')[-1] if '.' in filename else ''
    unique_filename = f"{uuid.uuid4().hex}.{ext}" if ext else str(uuid.uuid4().hex)
    return f"uploads/{instance.owner.id}/batch/{unique_filename}"


class UploadedFile(models.Model):
    ALLOWED_FORMATS = ['pdf', 'xlsx', 'xls', 'csv']
    
    # Use default AutoField for existing models to avoid migration issues
    # id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='files')
    original_name = models.CharField(max_length=255)
    file = models.FileField(upload_to=upload_file_path)
    size_bytes = models.BigIntegerField()
    mime_type = models.CharField(max_length=120, blank=True)
    file_format = models.CharField(max_length=10, blank=True)  # pdf, xlsx, csv, etc.
    page_count = models.PositiveIntegerField(null=True, blank=True)  # For PDFs
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.original_name} ({self.owner.email})"

    @property
    def file_extension(self):
        return os.path.splitext(self.original_name)[1].lower().lstrip('.')

    def save(self, *args, **kwargs):
        if not self.file_format:
            self.file_format = self.file_extension
        super().save(*args, **kwargs)


class Conversion(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    OUTPUT_FORMATS = [
        ('xlsx', 'Excel (XLSX)'),
        ('csv', 'CSV'),
        ('json', 'JSON'),
        ('qbo', 'QuickBooks (QBO)'),
    ]
    
    # Use default AutoField for existing models to avoid migration issues
    # id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_file = models.ForeignKey(UploadedFile, on_delete=models.CASCADE, related_name='conversions')
    target_format = models.CharField(max_length=10, choices=OUTPUT_FORMATS)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    result_file = models.FileField(upload_to=converted_file_path, null=True, blank=True)
    error_message = models.TextField(blank=True)
    pages_processed = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Processing metadata
    task_id = models.CharField(max_length=100, blank=True)  # Celery task ID
    processing_time_seconds = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"Conversion {self.id} to {self.target_format} ({self.status})"

    @property
    def owner(self):
        return self.source_file.owner

    @property
    def download_filename(self):
        base_name = os.path.splitext(self.source_file.original_name)[0]
        return f"{base_name}.{self.target_format}"


class BatchOperation(models.Model):
    """Model for handling batch file conversions"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('partial', 'Partially Completed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='batch_operations')
    name = models.CharField(max_length=255, help_text="User-friendly name for the batch operation")
    output_format = models.CharField(max_length=10, choices=Conversion.OUTPUT_FORMATS)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_files = models.PositiveIntegerField(default=0)
    completed_files = models.PositiveIntegerField(default=0)
    failed_files = models.PositiveIntegerField(default=0)
    error_messages = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Processing metadata
    task_id = models.CharField(max_length=100, blank=True)  # Celery task ID
    processing_time_seconds = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Batch {self.name} ({self.status})"

    @property
    def progress_percentage(self):
        if self.total_files == 0:
            return 0
        return round((self.completed_files / self.total_files) * 100, 2)


class BatchFile(models.Model):
    """Individual files within a batch operation"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    batch = models.ForeignKey(BatchOperation, on_delete=models.CASCADE, related_name='files')
    original_name = models.CharField(max_length=255)
    file = models.FileField(upload_to=batch_file_path)
    size_bytes = models.BigIntegerField()
    mime_type = models.CharField(max_length=120, blank=True)
    conversion = models.OneToOneField(Conversion, on_delete=models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.original_name} in {self.batch.name}"


class ConversionTemplate(models.Model):
    """Custom templates for data conversion and formatting"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='templates')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Template configuration
    columns = models.JSONField(default=list, help_text="List of column definitions")
    mapping = models.JSONField(default=dict, help_text="Field mapping configuration")
    formatting_rules = models.JSONField(default=dict, help_text="Formatting and transformation rules")
    
    # Template metadata
    input_formats = models.JSONField(default=list, help_text="Supported input formats")
    output_format = models.CharField(max_length=10, choices=Conversion.OUTPUT_FORMATS)
    is_public = models.BooleanField(default=False)
    usage_count = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ['owner', 'name']

    def __str__(self):
        return f"Template: {self.name} by {self.owner.email}"


class ExternalIntegration(models.Model):
    """Track external service integrations"""
    INTEGRATION_TYPES = [
        ('quickbooks', 'QuickBooks'),
        ('xero', 'Xero'),
        ('excel_online', 'Excel Online'),
        ('google_sheets', 'Google Sheets'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    conversion = models.ForeignKey(Conversion, on_delete=models.CASCADE, related_name='integrations')
    integration_type = models.CharField(max_length=20, choices=INTEGRATION_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Integration metadata
    external_id = models.CharField(max_length=255, blank=True, help_text="ID in external system")
    external_url = models.URLField(blank=True, help_text="URL to view in external system")
    access_token = models.TextField(blank=True, help_text="Encrypted access token")
    refresh_token = models.TextField(blank=True, help_text="Encrypted refresh token")
    
    # Result tracking
    exported_records = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.integration_type} export for {self.conversion.id}"


class UsageAnalytics(models.Model):
    """Track usage analytics for reporting"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='analytics')
    
    # Usage metrics
    date = models.DateField()
    files_uploaded = models.PositiveIntegerField(default=0)
    files_converted = models.PositiveIntegerField(default=0)
    pages_processed = models.PositiveIntegerField(default=0)
    total_file_size_mb = models.FloatField(default=0.0)
    
    # Conversion metrics
    pdf_conversions = models.PositiveIntegerField(default=0)
    excel_conversions = models.PositiveIntegerField(default=0)
    csv_conversions = models.PositiveIntegerField(default=0)
    json_conversions = models.PositiveIntegerField(default=0)
    qbo_conversions = models.PositiveIntegerField(default=0)
    
    # Performance metrics
    avg_processing_time = models.FloatField(default=0.0)
    failed_conversions = models.PositiveIntegerField(default=0)
    
    # Integration usage
    external_exports = models.PositiveIntegerField(default=0)
    template_usage = models.PositiveIntegerField(default=0)
    batch_operations = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        unique_together = ['user', 'date']

    def __str__(self):
        return f"Analytics for {self.user.email} on {self.date}"