from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from django.contrib.auth import get_user_model
from django.http import HttpResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from .models import UploadedFile, Conversion
from .serializers import (
    FileUploadSerializer, ConversionSerializer, 
    ConversionStatusSerializer, UploadedFileSerializer
)
from .tasks import process_conversion
import mimetypes  # Use built-in mimetypes instead of magic
import os

User = get_user_model()


class FileUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = FileUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        uploaded_file = serializer.validated_data['file']
        output_format = serializer.validated_data['output_format']
        
        # Check user's daily page limit
        user.reset_daily_usage_if_needed()
        if user.pages_remaining <= 0:
            return Response(
                {'error': 'Daily page limit exceeded. Please upgrade your plan or try tomorrow.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        
        # Detect file type using mimetypes
        try:
            mime_type, _ = mimetypes.guess_type(uploaded_file.name)
            if not mime_type:
                mime_type = 'application/octet-stream'
        except Exception:
            mime_type = 'application/octet-stream'
        
        # Create UploadedFile record
        file_record = UploadedFile.objects.create(
            owner=user,
            original_name=uploaded_file.name,
            file=uploaded_file,
            size_bytes=uploaded_file.size,
            mime_type=mime_type
        )
        
        # Create Conversion record
        conversion = Conversion.objects.create(
            source_file=file_record,
            target_format=output_format
        )
        
        # Queue the conversion task
        try:
            task = process_conversion.delay(str(conversion.id))
            conversion.task_id = task.id
            conversion.save(update_fields=['task_id'])
        except Exception as e:
            conversion.status = 'failed'
            conversion.error_message = f'Failed to queue conversion: {str(e)}'
            conversion.save(update_fields=['status', 'error_message'])
        
        return Response({
            'conversion_id': str(conversion.id),
            'status': conversion.status,
            'message': 'File uploaded and conversion queued successfully'
        }, status=status.HTTP_201_CREATED)


class ConversionDetailView(generics.RetrieveAPIView):
    serializer_class = ConversionSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'id'
    
    def get_queryset(self):
        return Conversion.objects.filter(source_file__owner=self.request.user)


class ConversionStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, id):
        conversion = get_object_or_404(
            Conversion.objects.filter(source_file__owner=request.user),
            id=id
        )
        serializer = ConversionStatusSerializer(conversion)
        return Response(serializer.data)


class ConversionDownloadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, id):
        conversion = get_object_or_404(
            Conversion.objects.filter(source_file__owner=request.user),
            id=id
        )
        
        if conversion.status != 'completed' or not conversion.result_file:
            return Response(
                {'error': 'Conversion not completed or file not available'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            file_path = conversion.result_file.path
            if not os.path.exists(file_path):
                raise Http404("File not found")
            
            with open(file_path, 'rb') as f:
                response = HttpResponse(f.read(), content_type='application/octet-stream')
                response['Content-Disposition'] = f'attachment; filename="{conversion.download_filename}"'
                return response
                
        except Exception as e:
            return Response(
                {'error': f'Error downloading file: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ConversionListView(generics.ListAPIView):
    serializer_class = ConversionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Conversion.objects.filter(source_file__owner=self.request.user)


class UserFilesView(generics.ListAPIView):
    """List all uploaded files for the authenticated user"""
    serializer_class = UploadedFileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return UploadedFile.objects.filter(owner=self.request.user).order_by('-created_at')


class UserConversionsView(generics.ListAPIView):
    """List all conversions for the authenticated user"""
    serializer_class = ConversionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Conversion.objects.filter(source_file__owner=self.request.user).order_by('-started_at')


class LegacyConversionDetailView(generics.RetrieveAPIView):
    """Back-compat detail view that accepts conversion_id in the URL"""
    serializer_class = ConversionSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'id'
    lookup_url_kwarg = 'conversion_id'

    def get_queryset(self):
        return Conversion.objects.filter(source_file__owner=self.request.user)


class LegacyConversionDownloadView(APIView):
    """Back-compat download view that accepts conversion_id in the URL"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, conversion_id):
        conversion = get_object_or_404(
            Conversion.objects.filter(source_file__owner=request.user),
            id=conversion_id
        )

        if conversion.status != 'completed' or not conversion.result_file:
            return Response(
                {'error': 'Conversion not completed or file not available'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            file_path = conversion.result_file.path
            if not os.path.exists(file_path):
                raise Http404("File not found")

            with open(file_path, 'rb') as f:
                response = HttpResponse(f.read(), content_type='application/octet-stream')
                response['Content-Disposition'] = f'attachment; filename="{conversion.download_filename}"'
                return response

        except Exception as e:
            return Response(
                {'error': f'Error downloading file: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
