"""
Utility functions for support app
"""
import logging
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def get_client_ip(request):
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_user_agent(request):
    """Get user agent from request"""
    return request.META.get('HTTP_USER_AGENT', '')


def send_ticket_notification(ticket):
    """Send email notification when a new ticket is created"""
    try:
        # Get support email from settings
        support_email = getattr(settings, 'SUPPORT_EMAIL', 'support@example.com')
        
        subject = f'New Support Ticket: {ticket.subject}'
        context = {
            'ticket': ticket,
            'user': ticket.user,
            'admin_url': f'{settings.FRONTEND_URL}/admin/tickets/{ticket.id}/'
        }
        
        # Render email templates
        html_message = render_to_string('support/ticket_notification.html', context)
        plain_message = render_to_string('support/ticket_notification.txt', context)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[support_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f'Ticket notification sent for ticket {ticket.id}')
        
    except Exception as e:
        logger.error(f'Failed to send ticket notification for ticket {ticket.id}: {e}')
        raise


def send_ticket_response_notification(response):
    """Send email notification when ticket gets a response"""
    try:
        ticket = response.ticket
        
        # Send to user if response is from support
        if response.response_type == 'support':
            recipient_email = ticket.user.email
            subject = f'Response to your support ticket: {ticket.subject}'
            template_name = 'support/response_to_user'
        else:
            # Send to support if response is from user
            recipient_email = getattr(settings, 'SUPPORT_EMAIL', 'support@example.com')
            subject = f'User response to ticket: {ticket.subject}'
            template_name = 'support/response_to_support'
        
        context = {
            'ticket': ticket,
            'response': response,
            'user': ticket.user,
            'ticket_url': f'{settings.FRONTEND_URL}/tickets/{ticket.id}/'
        }
        
        # Render email templates
        html_message = render_to_string(f'{template_name}.html', context)
        plain_message = render_to_string(f'{template_name}.txt', context)
        
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f'Response notification sent for ticket {ticket.id}')
        
    except Exception as e:
        logger.error(f'Failed to send response notification for ticket {ticket.id}: {e}')
        raise


def format_security_event_message(event_type, description, user=None, metadata=None):
    """Format security event message for logging"""
    message = f"[{event_type.upper()}] {description}"
    
    if user:
        message += f" | User: {user.email} (ID: {user.id})"
    
    if metadata:
        metadata_str = ", ".join([f"{k}: {v}" for k, v in metadata.items()])
        message += f" | Metadata: {metadata_str}"
    
    return message


def clean_old_security_logs(days=90):
    """Clean security logs older than specified days"""
    from django.utils import timezone
    from datetime import timedelta
    from .models import SecurityLog
    
    cutoff_date = timezone.now() - timedelta(days=days)
    deleted_count = SecurityLog.objects.filter(created_at__lt=cutoff_date).delete()[0]
    
    logger.info(f'Cleaned {deleted_count} old security logs')
    return deleted_count


def clean_old_feedback(days=365):
    """Clean feedback older than specified days"""
    from django.utils import timezone
    from datetime import timedelta
    from .models import Feedback
    
    cutoff_date = timezone.now() - timedelta(days=days)
    deleted_count = Feedback.objects.filter(created_at__lt=cutoff_date).delete()[0]
    
    logger.info(f'Cleaned {deleted_count} old feedback records')
    return deleted_count


def clean_old_tickets(days=730):  # 2 years
    """Clean closed tickets older than specified days"""
    from django.utils import timezone
    from datetime import timedelta
    from .models import SupportTicket
    
    cutoff_date = timezone.now() - timedelta(days=days)
    deleted_count = SupportTicket.objects.filter(
        status='closed',
        updated_at__lt=cutoff_date
    ).delete()[0]
    
    logger.info(f'Cleaned {deleted_count} old closed tickets')
    return deleted_count
