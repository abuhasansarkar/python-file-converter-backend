from rest_framework import serializers
from .models import (
    UploadedFile, Conversion, BatchOperation, BatchFile, 
    ConversionTemplate, ExternalIntegration, UsageAnalytics
)
from django.contrib.auth import get_user_model

User = get_user_model()


class UploadedFileSerializer(serializers.ModelSerializer):
    file_extension = serializers.CharField(read_only=True)
    
    class Meta:
        model = UploadedFile
        fields = [
            'id', 'original_name', 'size_bytes', 'mime_type', 
            'file_format', 'file_extension', 'page_count', 'created_at'
        ]
        read_only_fields = ['id', 'size_bytes', 'mime_type', 'file_format', 'page_count', 'created_at']


class ConversionSerializer(serializers.ModelSerializer):
    source_file = UploadedFileSerializer(read_only=True)
    download_filename = serializers.CharField(read_only=True)
    owner = serializers.SerializerMethodField()
    
    class Meta:
        model = Conversion
        fields = [
            'id', 'source_file', 'target_format', 'status', 'error_message',
            'pages_processed', 'started_at', 'completed_at', 'processing_time_seconds',
            'download_filename', 'owner'
        ]
        read_only_fields = [
            'id', 'status', 'error_message', 'pages_processed', 'started_at', 
            'completed_at', 'processing_time_seconds'
        ]
    
    def get_owner(self, obj):
        return obj.owner.email


class FileUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    output_format = serializers.ChoiceField(choices=Conversion.OUTPUT_FORMATS)
    
    def validate_file(self, value):
        # Check file size (max 50MB)
        if value.size > 50 * 1024 * 1024:
            raise serializers.ValidationError("File size must be less than 50MB")
        
        # Check file extension
        if hasattr(value, 'name'):
            ext = value.name.split('.')[-1].lower() if '.' in value.name else ''
            if ext not in UploadedFile.ALLOWED_FORMATS:
                raise serializers.ValidationError(
                    f"Unsupported file format. Allowed: {', '.join(UploadedFile.ALLOWED_FORMATS)}"
                )
        
        return value


class ConversionStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Conversion
        fields = ['id', 'status', 'error_message', 'pages_processed', 'completed_at']


class BatchUploadSerializer(serializers.Serializer):
    """Serializer for batch file upload"""
    files = serializers.ListField(
        child=serializers.FileField(),
        min_length=1,
        max_length=10,
        help_text="Upload up to 10 files at once"
    )
    output_format = serializers.ChoiceField(choices=Conversion.OUTPUT_FORMATS)
    batch_name = serializers.CharField(max_length=255, required=False)
    
    def validate_files(self, value):
        total_size = 0
        for file in value:
            # Check individual file size (max 50MB)
            if file.size > 50 * 1024 * 1024:
                raise serializers.ValidationError(f"File '{file.name}' exceeds 50MB limit")
            
            # Check file extension
            if hasattr(file, 'name'):
                ext = file.name.split('.')[-1].lower() if '.' in file.name else ''
                if ext not in UploadedFile.ALLOWED_FORMATS:
                    raise serializers.ValidationError(
                        f"File '{file.name}' has unsupported format. Allowed: {', '.join(UploadedFile.ALLOWED_FORMATS)}"
                    )
            
            total_size += file.size
        
        # Check total batch size (max 200MB)
        if total_size > 200 * 1024 * 1024:
            raise serializers.ValidationError("Total batch size exceeds 200MB limit")
        
        return value


class BatchFileSerializer(serializers.ModelSerializer):
    conversion_status = serializers.CharField(source='conversion.status', read_only=True)
    conversion_id = serializers.CharField(source='conversion.id', read_only=True)
    
    class Meta:
        model = BatchFile
        fields = [
            'id', 'original_name', 'size_bytes', 'mime_type', 
            'conversion_id', 'conversion_status', 'created_at'
        ]


class BatchOperationSerializer(serializers.ModelSerializer):
    files = BatchFileSerializer(many=True, read_only=True)
    progress_percentage = serializers.ReadOnlyField()
    
    class Meta:
        model = BatchOperation
        fields = [
            'id', 'name', 'output_format', 'status', 'total_files',
            'completed_files', 'failed_files', 'progress_percentage',
            'error_messages', 'created_at', 'completed_at', 'files'
        ]
        read_only_fields = [
            'id', 'status', 'total_files', 'completed_files', 'failed_files',
            'error_messages', 'created_at', 'completed_at'
        ]


class ConversionTemplateSerializer(serializers.ModelSerializer):
    owner_email = serializers.CharField(source='owner.email', read_only=True)
    
    class Meta:
        model = ConversionTemplate
        fields = [
            'id', 'name', 'description', 'columns', 'mapping', 'formatting_rules',
            'input_formats', 'output_format', 'is_public', 'usage_count',
            'owner_email', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'usage_count', 'created_at', 'updated_at']
    
    def validate_columns(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Columns must be a list")
        if len(value) == 0:
            raise serializers.ValidationError("At least one column must be defined")
        return value
    
    def validate_mapping(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Mapping must be a dictionary")
        return value


class ExternalIntegrationSerializer(serializers.ModelSerializer):
    conversion_id = serializers.CharField(source='conversion.id', read_only=True)
    
    class Meta:
        model = ExternalIntegration
        fields = [
            'id', 'conversion_id', 'integration_type', 'status',
            'external_id', 'external_url', 'exported_records',
            'error_message', 'metadata', 'created_at', 'completed_at'
        ]
        read_only_fields = [
            'id', 'status', 'external_id', 'external_url', 'exported_records',
            'error_message', 'metadata', 'created_at', 'completed_at'
        ]


class QuickBooksExportSerializer(serializers.Serializer):
    """Serializer for QuickBooks export request"""
    conversion_id = serializers.IntegerField()
    quickbooks_token = serializers.CharField(max_length=1000)
    company_id = serializers.CharField(max_length=100, required=False)
    export_type = serializers.ChoiceField(
        choices=['customers', 'vendors', 'items', 'invoices', 'bills'],
        default='items'
    )


class XeroExportSerializer(serializers.Serializer):
    """Serializer for Xero export request"""
    conversion_id = serializers.IntegerField()
    xero_token = serializers.CharField(max_length=1000)
    tenant_id = serializers.CharField(max_length=100, required=False)
    export_type = serializers.ChoiceField(
        choices=['contacts', 'items', 'invoices', 'bills'],
        default='items'
    )


class UsageAnalyticsSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = UsageAnalytics
        fields = [
            'id', 'user_email', 'date', 'files_uploaded', 'files_converted',
            'pages_processed', 'total_file_size_mb', 'pdf_conversions',
            'excel_conversions', 'csv_conversions', 'json_conversions',
            'qbo_conversions', 'avg_processing_time', 'failed_conversions',
            'external_exports', 'template_usage', 'batch_operations'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AnalyticsRequestSerializer(serializers.Serializer):
    """Serializer for analytics request parameters"""
    date_range = serializers.ChoiceField(
        choices=['7d', '30d', '90d', 'custom'],
        default='30d'
    )
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    metrics = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=['conversions', 'pages', 'files']
    )
    
    def validate(self, data):
        if data.get('date_range') == 'custom':
            if not data.get('start_date') or not data.get('end_date'):
                raise serializers.ValidationError(
                    "start_date and end_date are required for custom date range"
                )
            if data['start_date'] > data['end_date']:
                raise serializers.ValidationError("start_date must be before end_date")
        return data
