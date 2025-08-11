"""
Simple URL configuration for testing
"""
from django.urls import path
from . import simple_views

urlpatterns = [
    path('status/', simple_views.SystemStatusView.as_view(), name='system-status'),
]

app_name = 'support'
