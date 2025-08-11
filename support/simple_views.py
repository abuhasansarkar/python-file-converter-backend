from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from django.utils import timezone


class SystemStatusView(APIView):
    """Get system status and health information"""
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        data = {
            'status': 'healthy',
            'timestamp': timezone.now(),
            'message': 'Support system is operational',
            'version': '1.0.0'
        }
        return Response(data)
