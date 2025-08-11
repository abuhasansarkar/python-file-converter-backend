from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import action
from django.contrib.auth import get_user_model
from django.db.models import Q, Avg, Count
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from datetime import timedelta
import logging

from .models import (
    SupportTicket, TicketResponse, FAQ, Feedback, 
    ReferralCode, ReferralUsage, SecurityLog
)
from .serializers import (
    SupportTicketSerializer, CreateTicketSerializer, TicketResponseSerializer,
    TicketResponseCreateSerializer, FAQSerializer, FeedbackSerializer,
    FeedbackCreateSerializer, ReferralCodeSerializer, ReferralUsageSerializer,
    ApplyReferralSerializer, SecurityLogSerializer
)
from .filters import SupportTicketFilter, FeedbackFilter
from .utils import get_client_ip, get_user_agent, send_ticket_notification

User = get_user_model()
logger = logging.getLogger(__name__)


class SupportTicketViewSet(viewsets.ModelViewSet):
    """ViewSet for support tickets"""
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = SupportTicketFilter
    search_fields = ['subject', 'description']
    ordering_fields = ['created_at', 'updated_at', 'priority', 'status']
    ordering = ['-created_at']
    
    def get_queryset(self):
        return SupportTicket.objects.filter(user=self.request.user).prefetch_related('responses')
    
    def get_serializer_class(self):
        if self.action == 'create':
            return CreateTicketSerializer
        return SupportTicketSerializer
    
    def perform_create(self, serializer):
        # Get client information
        ip_address = get_client_ip(self.request)
        user_agent = get_user_agent(self.request)
        
        ticket = serializer.save(
            user=self.request.user,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        # Log security event
        SecurityLog.objects.create(
            user=self.request.user,
            event_type='ticket_created',
            description=f'Support ticket created: {ticket.subject}',
            ip_address=ip_address,
            user_agent=user_agent,
            request_path=self.request.path,
            metadata={'ticket_id': str(ticket.id), 'category': ticket.category}
        )
        
        # Send notification to support team
        try:
            send_ticket_notification(ticket)
        except Exception as e:
            logger.error(f"Failed to send ticket notification: {e}")
    
    @action(detail=True, methods=['post'])
    def add_response(self, request, pk=None):
        """Add a response to a ticket"""
        ticket = self.get_object()
        serializer = TicketResponseCreateSerializer(data=request.data)
        
        if serializer.is_valid():
            response = serializer.save(
                ticket=ticket,
                user=request.user,
                response_type='user'
            )
            
            # Update ticket status if it was resolved
            if ticket.status == 'resolved':
                ticket.status = 'open'
                ticket.save(update_fields=['status'])
            
            return Response(
                TicketResponseSerializer(response).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['patch'])
    def close(self, request, pk=None):
        """Close a ticket"""
        ticket = self.get_object()
        ticket.status = 'closed'
        ticket.save(update_fields=['status'])
        
        return Response({'message': 'Ticket closed successfully'})


class FAQListView(generics.ListAPIView):
    """List all active FAQs"""
    serializer_class = FAQSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'is_featured']
    search_fields = ['question', 'answer']
    ordering_fields = ['view_count', 'created_at']
    ordering = ['-is_featured', '-view_count']
    
    def get_queryset(self):
        return FAQ.objects.filter(is_active=True)


class FAQDetailView(generics.RetrieveAPIView):
    """Get FAQ details and increment view count"""
    serializer_class = FAQSerializer
    permission_classes = [permissions.AllowAny]
    
    def get_queryset(self):
        return FAQ.objects.filter(is_active=True)
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.increment_view_count()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


class FeedbackViewSet(viewsets.ModelViewSet):
    """ViewSet for user feedback"""
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_class = FeedbackFilter
    ordering_fields = ['created_at', 'rating']
    ordering = ['-created_at']
    
    def get_queryset(self):
        return Feedback.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        if self.action == 'create':
            return FeedbackCreateSerializer
        return FeedbackSerializer
    
    def perform_create(self, serializer):
        # Get client information
        ip_address = get_client_ip(self.request)
        user_agent = get_user_agent(self.request)
        
        feedback = serializer.save(
            user=self.request.user,
            user_agent=user_agent
        )
        
        # Log security event
        SecurityLog.objects.create(
            user=self.request.user,
            event_type='feedback_submitted',
            description=f'Feedback submitted: {feedback.feedback_type} - {feedback.rating}/5',
            ip_address=ip_address,
            user_agent=user_agent,
            request_path=self.request.path,
            metadata={
                'feedback_id': str(feedback.id),
                'rating': feedback.rating,
                'type': feedback.feedback_type
            }
        )


class ReferralCodeView(APIView):
    """Get or create user's referral code"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        try:
            referral_code = ReferralCode.objects.get(user=request.user)
        except ReferralCode.DoesNotExist:
            referral_code = ReferralCode.objects.create(user=request.user)
        
        serializer = ReferralCodeSerializer(referral_code)
        return Response(serializer.data)
    
    def post(self, request):
        """Generate a new referral code (deactivate old one)"""
        try:
            old_code = ReferralCode.objects.get(user=request.user)
            old_code.is_active = False
            old_code.save()
        except ReferralCode.DoesNotExist:
            pass
        
        new_code = ReferralCode.objects.create(user=request.user)
        serializer = ReferralCodeSerializer(new_code)
        
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ApplyReferralView(APIView):
    """Apply a referral code for benefits"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = ApplyReferralSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        code_text = serializer.validated_data['referral_code']
        user = request.user
        
        try:
            referral_code = ReferralCode.objects.get(code=code_text, is_active=True)
        except ReferralCode.DoesNotExist:
            return Response(
                {'error': 'Invalid referral code'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if user already used this code
        if ReferralUsage.objects.filter(referral_code=referral_code, used_by=user).exists():
            return Response(
                {'error': 'You have already used this referral code'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if user is trying to use their own code
        if referral_code.user == user:
            return Response(
                {'error': 'You cannot use your own referral code'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if code can be used
        if not referral_code.can_be_used():
            return Response(
                {'error': 'This referral code has expired or reached its usage limit'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Apply the referral benefits
        try:
            # Award bonus pages to the new user
            user.daily_page_limit += referral_code.referee_bonus_pages
            user.save(update_fields=['daily_page_limit'])
            
            # Award bonus pages to the referrer
            referrer = referral_code.user
            referrer.daily_page_limit += referral_code.referrer_bonus_pages
            referrer.save(update_fields=['daily_page_limit'])
            
            # Create usage record
            usage = ReferralUsage.objects.create(
                referral_code=referral_code,
                used_by=user,
                discount_applied=referral_code.discount_percentage,
                bonus_pages_awarded=referral_code.referee_bonus_pages
            )
            
            # Mark code as used
            referral_code.use_code()
            
            # Log security event
            SecurityLog.objects.create(
                user=user,
                event_type='referral_applied',
                description=f'Referral code {code_text} applied successfully',
                ip_address=get_client_ip(request),
                user_agent=get_user_agent(request),
                request_path=request.path,
                metadata={
                    'referral_code': code_text,
                    'bonus_pages': referral_code.referee_bonus_pages,
                    'referrer_id': str(referrer.id)
                }
            )
            
            return Response({
                'message': 'Referral code applied successfully!',
                'bonus_pages_awarded': referral_code.referee_bonus_pages,
                'discount_percentage': referral_code.discount_percentage,
                'usage_id': str(usage.id)
            })
            
        except Exception as e:
            logger.error(f"Error applying referral code: {e}")
            return Response(
                {'error': 'Failed to apply referral code'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReferralUsageListView(generics.ListAPIView):
    """List user's referral code usages"""
    serializer_class = ReferralUsageSerializer
    permission_classes = [permissions.IsAuthenticated]
    ordering = ['-created_at']
    
    def get_queryset(self):
        # Show usages where user is either the referrer or referee
        return ReferralUsage.objects.filter(
            Q(referral_code__user=self.request.user) | Q(used_by=self.request.user)
        )


class SupportAnalyticsView(APIView):
    """Get support analytics for admin users"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        # Basic permission check (in production, use proper admin permissions)
        if not request.user.is_staff:
            return Response(
                {'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Calculate analytics
        total_tickets = SupportTicket.objects.count()
        open_tickets = SupportTicket.objects.filter(status='open').count()
        resolved_tickets = SupportTicket.objects.filter(status='resolved').count()
        
        # Average resolution time
        resolved_with_time = SupportTicket.objects.filter(
            status='resolved',
            resolved_at__isnull=False
        )
        
        avg_resolution_time = 0
        if resolved_with_time.exists():
            total_time = sum([
                (ticket.resolved_at - ticket.created_at).total_seconds() / 3600
                for ticket in resolved_with_time
            ])
            avg_resolution_time = total_time / resolved_with_time.count()
        
        # Tickets by category and priority
        tickets_by_category = dict(
            SupportTicket.objects.values('category').annotate(count=Count('id')).values_list('category', 'count')
        )
        tickets_by_priority = dict(
            SupportTicket.objects.values('priority').annotate(count=Count('id')).values_list('priority', 'count')
        )
        
        # Recent tickets
        recent_tickets = SupportTicket.objects.order_by('-created_at')[:10]
        
        data = {
            'total_tickets': total_tickets,
            'open_tickets': open_tickets,
            'resolved_tickets': resolved_tickets,
            'avg_resolution_time_hours': round(avg_resolution_time, 2),
            'tickets_by_category': tickets_by_category,
            'tickets_by_priority': tickets_by_priority,
            'recent_tickets': SupportTicketSerializer(recent_tickets, many=True).data
        }
        
        return Response(data)


class FeedbackAnalyticsView(APIView):
    """Get feedback analytics for admin users"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        if not request.user.is_staff:
            return Response(
                {'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Calculate analytics
        total_feedback = Feedback.objects.count()
        avg_rating = Feedback.objects.aggregate(avg=Avg('rating'))['avg'] or 0
        
        # Rating distribution
        rating_distribution = dict(
            Feedback.objects.values('rating').annotate(count=Count('id')).values_list('rating', 'count')
        )
        
        # Feedback by type
        feedback_by_type = dict(
            Feedback.objects.values('feedback_type').annotate(count=Count('id')).values_list('feedback_type', 'count')
        )
        
        # Recent feedback
        recent_feedback = Feedback.objects.order_by('-created_at')[:10]
        
        data = {
            'total_feedback': total_feedback,
            'average_rating': round(avg_rating, 2),
            'rating_distribution': rating_distribution,
            'feedback_by_type': feedback_by_type,
            'recent_feedback': FeedbackSerializer(recent_feedback, many=True).data
        }
        
        return Response(data)


class SecurityLogView(generics.ListAPIView):
    """View security logs (admin only)"""
    serializer_class = SecurityLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['event_type', 'user']
    ordering_fields = ['created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        if not self.request.user.is_staff:
            # Non-admin users can only see their own security logs
            return SecurityLog.objects.filter(user=self.request.user)
        return SecurityLog.objects.all()


# Utility views for system status
class SystemStatusView(APIView):
    """Get system status and health information"""
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        data = {
            'status': 'healthy',
            'timestamp': timezone.now(),
            'services': {
                'api': 'operational',
                'database': 'operational',
                'file_conversion': 'operational',
                'support_system': 'operational'
            },
            'version': '1.0.0'
        }
        return Response(data)
