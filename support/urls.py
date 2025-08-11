"""
URL configuration for support app
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'tickets', views.SupportTicketViewSet, basename='tickets')
router.register(r'feedback', views.FeedbackViewSet, basename='feedback')

urlpatterns = [
    # Include router URLs
    path('', include(router.urls)),
    
    # FAQ endpoints
    path('faqs/', views.FAQListView.as_view(), name='faq-list'),
    path('faqs/<uuid:pk>/', views.FAQDetailView.as_view(), name='faq-detail'),
    
    # Referral endpoints
    path('referral/code/', views.ReferralCodeView.as_view(), name='referral-code'),
    path('referral/apply/', views.ApplyReferralView.as_view(), name='referral-apply'),
    path('referral/usages/', views.ReferralUsageListView.as_view(), name='referral-usages'),
    
    # Analytics endpoints (admin only)
    path('analytics/support/', views.SupportAnalyticsView.as_view(), name='support-analytics'),
    path('analytics/feedback/', views.FeedbackAnalyticsView.as_view(), name='feedback-analytics'),
    
    # Security logs
    path('security-logs/', views.SecurityLogView.as_view(), name='security-logs'),
    
    # System status
    path('status/', views.SystemStatusView.as_view(), name='system-status'),
]

app_name = 'support'
