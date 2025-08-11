import django_filters
from django_filters import rest_framework as filters
from django.db.models import Q
from .models import Conversion, BatchOperation, ConversionTemplate, UploadedFile


class ConversionFilter(filters.FilterSet):
    """Filter for conversions"""
    status = filters.ChoiceFilter(choices=Conversion.STATUS_CHOICES)
    target_format = filters.ChoiceFilter(choices=Conversion.OUTPUT_FORMATS)
    date_from = filters.DateFilter(field_name='started_at', lookup_expr='gte')
    date_to = filters.DateFilter(field_name='started_at', lookup_expr='lte')
    completed_from = filters.DateFilter(field_name='completed_at', lookup_expr='gte')
    completed_to = filters.DateFilter(field_name='completed_at', lookup_expr='lte')
    min_pages = filters.NumberFilter(field_name='pages_processed', lookup_expr='gte')
    max_pages = filters.NumberFilter(field_name='pages_processed', lookup_expr='lte')
    
    class Meta:
        model = Conversion
        fields = {
            'status': ['exact'],
            'target_format': ['exact'],
            'started_at': ['gte', 'lte'],
            'completed_at': ['gte', 'lte'],
            'pages_processed': ['gte', 'lte'],
        }


class BatchOperationFilter(filters.FilterSet):
    """Filter for batch operations"""
    status = filters.ChoiceFilter(choices=BatchOperation.STATUS_CHOICES)
    output_format = filters.ChoiceFilter(choices=Conversion.OUTPUT_FORMATS)
    date_from = filters.DateFilter(field_name='created_at', lookup_expr='gte')
    date_to = filters.DateFilter(field_name='created_at', lookup_expr='lte')
    min_files = filters.NumberFilter(field_name='total_files', lookup_expr='gte')
    max_files = filters.NumberFilter(field_name='total_files', lookup_expr='lte')
    
    class Meta:
        model = BatchOperation
        fields = {
            'status': ['exact'],
            'output_format': ['exact'],
            'created_at': ['gte', 'lte'],
            'total_files': ['gte', 'lte'],
        }


class TemplateFilter(filters.FilterSet):
    """Filter for conversion templates"""
    output_format = filters.ChoiceFilter(choices=Conversion.OUTPUT_FORMATS)
    is_public = filters.BooleanFilter()
    input_format = filters.CharFilter(method='filter_input_format')
    owner = filters.CharFilter(method='filter_owner')
    
    def filter_input_format(self, queryset, name, value):
        """Filter by supported input format"""
        return queryset.filter(input_formats__contains=[value])
    
    def filter_owner(self, queryset, name, value):
        """Filter by owner email or username"""
        return queryset.filter(
            Q(owner__email__icontains=value) | 
            Q(owner__username__icontains=value)
        )
    
    class Meta:
        model = ConversionTemplate
        fields = {
            'output_format': ['exact'],
            'is_public': ['exact'],
            'created_at': ['gte', 'lte'],
            'usage_count': ['gte', 'lte'],
        }


class FileFilter(filters.FilterSet):
    """Filter for uploaded files"""
    file_format = filters.ChoiceFilter(choices=[(fmt, fmt) for fmt in UploadedFile.ALLOWED_FORMATS])
    date_from = filters.DateFilter(field_name='created_at', lookup_expr='gte')
    date_to = filters.DateFilter(field_name='created_at', lookup_expr='lte')
    min_size = filters.NumberFilter(field_name='size_bytes', lookup_expr='gte')
    max_size = filters.NumberFilter(field_name='size_bytes', lookup_expr='lte')
    min_pages = filters.NumberFilter(field_name='page_count', lookup_expr='gte')
    max_pages = filters.NumberFilter(field_name='page_count', lookup_expr='lte')
    
    class Meta:
        model = UploadedFile
        fields = {
            'file_format': ['exact'],
            'mime_type': ['exact', 'icontains'],
            'created_at': ['gte', 'lte'],
            'size_bytes': ['gte', 'lte'],
            'page_count': ['gte', 'lte'],
        }
