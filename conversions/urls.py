from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from . import advanced_views

# Import schema view only if drf_yasg is available
try:
    from drf_yasg.views import get_schema_view
    from drf_yasg import openapi
    from rest_framework import permissions
    
    # API Documentation Schema
    schema_view = get_schema_view(
        openapi.Info(
            title="File Converter API",
            default_version='v1',
            description="""
            Advanced File Converter API with batch processing, analytics, and external integrations.
            
            ## Features
            - File upload and conversion (PDF, Excel, CSV)
            - Batch processing for multiple files
            - Usage analytics and reporting
            - External integrations (QuickBooks, Xero)
            - Custom conversion templates
            - Real-time conversion status tracking
            
            ## Authentication
            This API uses JWT Bearer token authentication. Include the token in the Authorization header:
            ```
            Authorization: Bearer <your-token>
            ```
            
            ## Rate Limits
            API requests are subject to rate limiting based on your subscription plan.
            """,
            terms_of_service="https://www.example.com/policies/terms/",
            contact=openapi.Contact(email="support@fileconverter.com"),
            license=openapi.License(name="MIT License"),
        ),
        public=True,
        permission_classes=[permissions.AllowAny],
        authentication_classes=[],
    )
    DRF_YASG_AVAILABLE = True
except ImportError:
    DRF_YASG_AVAILABLE = False

app_name = 'conversions'

# Router for ViewSets
router = DefaultRouter()
router.register(r'batch-operations', advanced_views.BatchOperationViewSet, basename='batch-operations')
router.register(r'templates', advanced_views.ConversionTemplateViewSet, basename='templates')

urlpatterns = [
    # File upload and conversion
    path('upload/', views.FileUploadView.as_view(), name='file-upload'),
    path('conversions/<int:id>/', views.ConversionDetailView.as_view(), name='conversion-detail'),
    path('conversions/<int:id>/status/', views.ConversionStatusView.as_view(), name='conversion-status'),
    path('conversions/<int:id>/download/', views.ConversionDownloadView.as_view(), name='conversion-download'),
    
    # Enhanced list views with pagination and filtering
    path('conversions/', advanced_views.EnhancedConversionListView.as_view(), name='conversion-list'),
    path('files/', advanced_views.EnhancedFileListView.as_view(), name='file-list'),
    
    # Legacy endpoints (for backward compatibility)
    path('my-files/', views.UserFilesView.as_view(), name='user-files'),
    path('my-conversions/', views.UserConversionsView.as_view(), name='user-conversions'),
    path('conversion/<int:conversion_id>/', views.LegacyConversionDetailView.as_view(), name='conversion-detail-legacy'),
    path('conversion/<int:conversion_id>/download/', views.LegacyConversionDownloadView.as_view(), name='download-converted-legacy'),
    
    # Batch operations
    path('batch-upload/', advanced_views.BatchUploadView.as_view(), name='batch-upload'),
    
    # Analytics
    path('analytics/', advanced_views.AnalyticsView.as_view(), name='analytics'),
    
    # External integrations
    path('integrate/quickbooks/', advanced_views.QuickBooksIntegrationView.as_view(), name='quickbooks-integration'),
    path('integrate/xero/', advanced_views.XeroIntegrationView.as_view(), name='xero-integration'),
    path('integrations/', advanced_views.IntegrationListView.as_view(), name='integration-list'),
    
    # ViewSet routes
    path('', include(router.urls)),
]

# Add API documentation if drf_yasg is available
if DRF_YASG_AVAILABLE:
    urlpatterns.extend([
        path('docs/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
        path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
        path('docs/json/', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    ])
