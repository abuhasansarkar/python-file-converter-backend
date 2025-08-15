from django.urls import path, include
from rest_framework.routers import DefaultRouter
DRF_YASG_AVAILABLE = False
try:
    from drf_yasg.views import get_schema_view  # type: ignore # noqa
    from drf_yasg import openapi  # type: ignore # noqa
    from rest_framework import permissions
    DRF_YASG_AVAILABLE = True
except Exception:
    DRF_YASG_AVAILABLE = False

from .views import (
    FileUploadView, ConversionDetailView, ConversionStatusView,
    ConversionDownloadView, ConversionListView, UserFilesView,
    UserConversionsView
)
from .advanced_views import (
    BatchUploadView, BatchOperationViewSet, AnalyticsView,
    ConversionTemplateViewSet, QuickBooksIntegrationView,
    XeroIntegrationView, IntegrationListView,
    EnhancedConversionListView, EnhancedFileListView
)

# API Documentation Schema
schema_view = DRF_YASG_AVAILABLE and get_schema_view(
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

# Router for ViewSets
router = DefaultRouter()
router.register(r'batch-operations', BatchOperationViewSet, basename='batch-operations')
router.register(r'templates', ConversionTemplateViewSet, basename='templates')

urlpatterns = []

if DRF_YASG_AVAILABLE:
    urlpatterns += [
        path('docs/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
        path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
        path('docs/json/', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    ]

urlpatterns += [
    # API Endpoints
    # File upload and conversion
    path('upload/', FileUploadView.as_view(), name='file-upload'),
    path('conversions/<int:id>/', ConversionDetailView.as_view(), name='conversion-detail'),
    path('conversions/<int:id>/status/', ConversionStatusView.as_view(), name='conversion-status'),
    path('conversions/<int:id>/download/', ConversionDownloadView.as_view(), name='conversion-download'),
    
    # Enhanced list views with pagination and filtering
    path('conversions/', EnhancedConversionListView.as_view(), name='conversion-list'),
    path('files/', EnhancedFileListView.as_view(), name='file-list'),
    
    # Legacy endpoints (for backward compatibility)
    path('user/files/', UserFilesView.as_view(), name='user-files'),
    path('user/conversions/', UserConversionsView.as_view(), name='user-conversions'),
    
    # Batch operations
    path('batch-upload/', BatchUploadView.as_view(), name='batch-upload'),
    
    # Analytics
    path('analytics/', AnalyticsView.as_view(), name='analytics'),
    
    # External integrations
    path('integrate/quickbooks/', QuickBooksIntegrationView.as_view(), name='quickbooks-integration'),
    path('integrate/xero/', XeroIntegrationView.as_view(), name='xero-integration'),
    path('integrations/', IntegrationListView.as_view(), name='integration-list'),
    
    # ViewSet routes
    path('', include(router.urls)),
]
