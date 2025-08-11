from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser
from django.contrib.auth import get_user_model
from django.http import HttpResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q, Sum, Avg, Count
from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
import uuid
import json
from datetime import datetime, timedelta

from .models import (
    UploadedFile, Conversion, BatchOperation, BatchFile, 
    ConversionTemplate, ExternalIntegration, UsageAnalytics
)
from .serializers import (
    FileUploadSerializer, ConversionSerializer, ConversionStatusSerializer, 
    UploadedFileSerializer, BatchUploadSerializer, BatchOperationSerializer,
    ConversionTemplateSerializer, ExternalIntegrationSerializer,
    QuickBooksExportSerializer, XeroExportSerializer, UsageAnalyticsSerializer,
    AnalyticsRequestSerializer
)
from .tasks import process_conversion, process_batch_conversion
from .filters import ConversionFilter, BatchOperationFilter, TemplateFilter
from .integrations import QuickBooksService, XeroService

User = get_user_model()


class BatchUploadView(APIView):
    """Upload multiple files for batch conversion"""
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = BatchUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        files = serializer.validated_data['files']
        output_format = serializer.validated_data['output_format']
        batch_name = serializer.validated_data.get('batch_name', f"Batch {timezone.now().strftime('%Y%m%d_%H%M%S')}")
        
        # Check user's daily page limit (estimate 10 pages per file)
        user.reset_daily_usage_if_needed()
        estimated_pages = len(files) * 10
        if user.pages_remaining < estimated_pages:
            return Response(
                {'error': f'Insufficient page quota. Estimated {estimated_pages} pages, {user.pages_remaining} remaining.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        
        try:
            with transaction.atomic():
                # Create batch operation
                batch = BatchOperation.objects.create(
                    owner=user,
                    name=batch_name,
                    output_format=output_format,
                    total_files=len(files)
                )
                
                # Create batch files and conversions
                batch_files = []
                conversions = []
                
                for file in files:
                    # Create UploadedFile
                    uploaded_file = UploadedFile.objects.create(
                        owner=user,
                        original_name=file.name,
                        file=file,
                        size_bytes=file.size,
                        mime_type=getattr(file, 'content_type', 'application/octet-stream')
                    )
                    
                    # Create Conversion
                    conversion = Conversion.objects.create(
                        source_file=uploaded_file,
                        target_format=output_format
                    )
                    
                    # Create BatchFile
                    batch_file = BatchFile.objects.create(
                        batch=batch,
                        original_name=file.name,
                        file=file,
                        size_bytes=file.size,
                        mime_type=getattr(file, 'content_type', 'application/octet-stream'),
                        conversion=conversion
                    )
                    
                    batch_files.append(batch_file)
                    conversions.append(conversion)
                
                # Queue batch processing task
                try:
                    task = process_batch_conversion.delay(str(batch.id))
                    batch.task_id = task.id
                    batch.save(update_fields=['task_id'])
                except Exception as e:
                    batch.status = 'failed'
                    batch.error_messages = [f'Failed to queue batch processing: {str(e)}']
                    batch.save(update_fields=['status', 'error_messages'])
                
                return Response({
                    'batch_id': str(batch.id),
                    'status': batch.status,
                    'total_files': batch.total_files,
                    'message': 'Batch upload successful, processing started'
                }, status=status.HTTP_201_CREATED)
                
        except Exception as e:
            return Response(
                {'error': f'Failed to create batch operation: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BatchOperationViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for batch operations"""
    serializer_class = BatchOperationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = BatchOperationFilter
    search_fields = ['name', 'output_format']
    ordering_fields = ['created_at', 'status', 'total_files']
    ordering = ['-created_at']
    
    def get_queryset(self):
        return BatchOperation.objects.filter(owner=self.request.user)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a pending or processing batch operation"""
        batch = self.get_object()
        if batch.status in ['pending', 'processing']:
            batch.status = 'failed'
            batch.error_messages.append('Cancelled by user')
            batch.save(update_fields=['status', 'error_messages'])
            return Response({'message': 'Batch operation cancelled'})
        else:
            return Response(
                {'error': 'Cannot cancel completed or failed batch operation'},
                status=status.HTTP_400_BAD_REQUEST
            )


class AnalyticsView(APIView):
    """Get usage analytics and statistics"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        serializer = AnalyticsRequestSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        date_range = serializer.validated_data['date_range']
        metrics = serializer.validated_data.get('metrics', ['conversions', 'pages', 'files'])
        
        # Calculate date range
        end_date = timezone.now().date()
        if date_range == '7d':
            start_date = end_date - timedelta(days=7)
        elif date_range == '30d':
            start_date = end_date - timedelta(days=30)
        elif date_range == '90d':
            start_date = end_date - timedelta(days=90)
        elif date_range == 'custom':
            start_date = serializer.validated_data['start_date']
            end_date = serializer.validated_data['end_date']
        else:
            start_date = end_date - timedelta(days=30)
        
        # Get analytics data
        analytics_qs = UsageAnalytics.objects.filter(
            user=user,
            date__gte=start_date,
            date__lte=end_date
        )
        
        # Get conversion data
        conversions_qs = Conversion.objects.filter(
            source_file__owner=user,
            started_at__date__gte=start_date,
            started_at__date__lte=end_date
        )
        
        # Calculate metrics
        stats = {
            'date_range': {
                'start_date': start_date,
                'end_date': end_date,
                'total_days': (end_date - start_date).days + 1
            }
        }
        
        if 'conversions' in metrics:
            conversion_stats = conversions_qs.aggregate(
                total_conversions=Count('id'),
                completed_conversions=Count('id', filter=Q(status='completed')),
                failed_conversions=Count('id', filter=Q(status='failed')),
                avg_processing_time=Avg('processing_time_seconds')
            )
            
            format_breakdown = conversions_qs.values('target_format').annotate(
                count=Count('id')
            ).order_by('-count')
            
            stats['conversions'] = {
                **conversion_stats,
                'format_breakdown': list(format_breakdown)
            }
        
        if 'pages' in metrics:
            page_stats = analytics_qs.aggregate(
                total_pages=Sum('pages_processed'),
                avg_pages_per_day=Avg('pages_processed')
            )
            stats['pages'] = page_stats
        
        if 'files' in metrics:
            file_stats = analytics_qs.aggregate(
                total_files_uploaded=Sum('files_uploaded'),
                total_files_converted=Sum('files_converted'),
                total_size_mb=Sum('total_file_size_mb'),
                avg_files_per_day=Avg('files_uploaded')
            )
            stats['files'] = file_stats
        
        if 'integrations' in metrics:
            integration_stats = analytics_qs.aggregate(
                total_exports=Sum('external_exports'),
                template_usage=Sum('template_usage'),
                batch_operations=Sum('batch_operations')
            )
            stats['integrations'] = integration_stats
        
        # Get daily breakdown for charts
        daily_analytics = analytics_qs.values('date').annotate(
            files=Sum('files_uploaded'),
            conversions=Sum('files_converted'),
            pages=Sum('pages_processed')
        ).order_by('date')
        
        stats['daily_breakdown'] = list(daily_analytics)
        
        return Response(stats)


class ConversionTemplateViewSet(viewsets.ModelViewSet):
    """ViewSet for conversion templates"""
    serializer_class = ConversionTemplateSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = TemplateFilter
    search_fields = ['name', 'description', 'output_format']
    ordering_fields = ['created_at', 'name', 'usage_count']
    ordering = ['-created_at']
    
    def get_queryset(self):
        # Show user's own templates and public templates
        return ConversionTemplate.objects.filter(
            Q(owner=self.request.user) | Q(is_public=True)
        )
    
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
    
    def perform_update(self, serializer):
        # Only allow updates to user's own templates
        if serializer.instance.owner != self.request.user:
            raise permissions.PermissionDenied("Cannot modify other user's templates")
        serializer.save()
    
    def perform_destroy(self, instance):
        # Only allow deletion of user's own templates
        if instance.owner != self.request.user:
            raise permissions.PermissionDenied("Cannot delete other user's templates")
        instance.delete()
    
    @action(detail=True, methods=['post'])
    def use_template(self, request, pk=None):
        """Apply template to a conversion"""
        template = self.get_object()
        conversion_id = request.data.get('conversion_id')
        
        if not conversion_id:
            return Response(
                {'error': 'conversion_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            conversion = Conversion.objects.get(
                id=conversion_id,
                source_file__owner=request.user
            )
            
            # Update template usage count
            template.usage_count += 1
            template.save(update_fields=['usage_count'])
            
            # Apply template logic here (to be implemented in task)
            # For now, just return success
            
            return Response({
                'message': 'Template applied successfully',
                'template_id': str(template.id),
                'conversion_id': str(conversion.id)
            })
            
        except Conversion.DoesNotExist:
            return Response(
                {'error': 'Conversion not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class QuickBooksIntegrationView(APIView):
    """Export conversion data to QuickBooks"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = QuickBooksExportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        conversion_id = serializer.validated_data['conversion_id']
        access_token = serializer.validated_data['quickbooks_token']
        company_id = serializer.validated_data.get('company_id')
        export_type = serializer.validated_data['export_type']
        
        try:
            conversion = Conversion.objects.get(
                id=conversion_id,
                source_file__owner=user,
                status='completed'
            )
        except Conversion.DoesNotExist:
            return Response(
                {'error': 'Conversion not found or not completed'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create integration record
        integration = ExternalIntegration.objects.create(
            owner=user,
            conversion=conversion,
            integration_type='quickbooks',
            access_token=access_token  # Should be encrypted in production
        )
        
        try:
            # Initialize QuickBooks service
            qb_service = QuickBooksService(access_token, company_id)
            
            # Export data based on type
            result = qb_service.export_data(conversion, export_type)
            
            # Update integration record
            integration.status = 'completed'
            integration.external_id = result.get('id')
            integration.external_url = result.get('url')
            integration.exported_records = result.get('records_count', 0)
            integration.metadata = result
            integration.completed_at = timezone.now()
            integration.save()
            
            return Response({
                'export_status': 'completed',
                'integration_id': str(integration.id),
                'external_id': integration.external_id,
                'exported_records': integration.exported_records,
                'quickbooks_url': integration.external_url
            })
            
        except Exception as e:
            integration.status = 'failed'
            integration.error_message = str(e)
            integration.save()
            
            return Response(
                {'error': f'QuickBooks export failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class XeroIntegrationView(APIView):
    """Export conversion data to Xero"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = XeroExportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        conversion_id = serializer.validated_data['conversion_id']
        access_token = serializer.validated_data['xero_token']
        tenant_id = serializer.validated_data.get('tenant_id')
        export_type = serializer.validated_data['export_type']
        
        try:
            conversion = Conversion.objects.get(
                id=conversion_id,
                source_file__owner=user,
                status='completed'
            )
        except Conversion.DoesNotExist:
            return Response(
                {'error': 'Conversion not found or not completed'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create integration record
        integration = ExternalIntegration.objects.create(
            owner=user,
            conversion=conversion,
            integration_type='xero',
            access_token=access_token  # Should be encrypted in production
        )
        
        try:
            # Initialize Xero service
            xero_service = XeroService(access_token, tenant_id)
            
            # Export data based on type
            result = xero_service.export_data(conversion, export_type)
            
            # Update integration record
            integration.status = 'completed'
            integration.external_id = result.get('id')
            integration.external_url = result.get('url')
            integration.exported_records = result.get('records_count', 0)
            integration.metadata = result
            integration.completed_at = timezone.now()
            integration.save()
            
            return Response({
                'export_status': 'completed',
                'integration_id': str(integration.id),
                'external_id': integration.external_id,
                'exported_records': integration.exported_records,
                'xero_url': integration.external_url
            })
            
        except Exception as e:
            integration.status = 'failed'
            integration.error_message = str(e)
            integration.save()
            
            return Response(
                {'error': f'Xero export failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class IntegrationListView(generics.ListAPIView):
    """List all external integrations for the user"""
    serializer_class = ExternalIntegrationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['integration_type', 'status']
    ordering_fields = ['created_at', 'completed_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        return ExternalIntegration.objects.filter(owner=self.request.user)


# Enhanced existing views with pagination and filtering
class EnhancedConversionListView(generics.ListAPIView):
    """Enhanced conversion list with filtering and pagination"""
    serializer_class = ConversionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ConversionFilter
    search_fields = ['source_file__original_name', 'target_format']
    ordering_fields = ['started_at', 'completed_at', 'status']
    ordering = ['-started_at']
    
    def get_queryset(self):
        return Conversion.objects.filter(source_file__owner=self.request.user)


class EnhancedFileListView(generics.ListAPIView):
    """Enhanced file list with filtering and pagination"""
    serializer_class = UploadedFileSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['file_format', 'mime_type']
    search_fields = ['original_name']
    ordering_fields = ['created_at', 'size_bytes']
    ordering = ['-created_at']
    
    def get_queryset(self):
        return UploadedFile.objects.filter(owner=self.request.user)
