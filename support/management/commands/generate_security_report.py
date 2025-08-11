"""
Management command to generate security reports
"""
import logging
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Q
from support.models import SecurityLog, SupportTicket, Feedback
from conversions.models import Conversion
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string

User = get_user_model()
logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Generate and send security reports'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Number of days to include in report (default: 7)'
        )
        parser.add_argument(
            '--email',
            type=str,
            help='Email address to send report to (default: admin email from settings)'
        )
        parser.add_argument(
            '--console-only',
            action='store_true',
            help='Only output to console, do not send email'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Generating security report...'))
        
        days = options['days']
        start_date = timezone.now() - timedelta(days=days)
        
        # Generate report data
        report_data = self.generate_report_data(start_date)
        
        # Format report
        report_text = self.format_report(report_data, days)
        
        # Output to console
        self.stdout.write(report_text)
        
        # Send email if requested
        if not options['console_only']:
            email = options['email'] or getattr(settings, 'ADMIN_EMAIL', None)
            if email:
                self.send_email_report(report_data, email, days)
                self.stdout.write(self.style.SUCCESS(f'Report sent to {email}'))
            else:
                self.stdout.write(self.style.WARNING('No email address specified, skipping email'))
        
        self.stdout.write(self.style.SUCCESS('Security report completed'))
    
    def generate_report_data(self, start_date):
        """Generate report data from database"""
        
        # Security events
        security_events = SecurityLog.objects.filter(created_at__gte=start_date)
        
        # User activity
        new_users = User.objects.filter(date_joined__gte=start_date).count()
        active_users = User.objects.filter(last_login__gte=start_date).count()
        
        # Support activity
        new_tickets = SupportTicket.objects.filter(created_at__gte=start_date).count()
        resolved_tickets = SupportTicket.objects.filter(
            resolved_at__gte=start_date
        ).count()
        
        # Conversion activity
        new_conversions = Conversion.objects.filter(created_at__gte=start_date).count()
        failed_conversions = Conversion.objects.filter(
            created_at__gte=start_date,
            status='failed'
        ).count()
        
        # Feedback
        new_feedback = Feedback.objects.filter(created_at__gte=start_date).count()
        
        # Security event breakdown
        event_types = dict(
            security_events.values('event_type').annotate(
                count=Count('id')
            ).values_list('event_type', 'count')
        )
        
        # Top IPs with suspicious activity
        suspicious_ips = dict(
            security_events.filter(
                event_type__in=['suspicious_request', 'rate_limit_exceeded', 'authentication_failed']
            ).values('ip_address').annotate(
                count=Count('id')
            ).order_by('-count')[:10].values_list('ip_address', 'count')
        )
        
        # Failed authentication attempts
        auth_failures = security_events.filter(
            event_type='authentication_failed'
        ).count()
        
        # Rate limit violations
        rate_limit_violations = security_events.filter(
            event_type='rate_limit_exceeded'
        ).count()
        
        return {
            'total_security_events': security_events.count(),
            'event_types': event_types,
            'suspicious_ips': suspicious_ips,
            'auth_failures': auth_failures,
            'rate_limit_violations': rate_limit_violations,
            'new_users': new_users,
            'active_users': active_users,
            'new_tickets': new_tickets,
            'resolved_tickets': resolved_tickets,
            'new_conversions': new_conversions,
            'failed_conversions': failed_conversions,
            'new_feedback': new_feedback,
        }
    
    def format_report(self, data, days):
        """Format report data as text"""
        
        report = f"""
SECURITY REPORT - Last {days} days
Generated: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}

=== SECURITY EVENTS ===
Total Events: {data['total_security_events']}
Authentication Failures: {data['auth_failures']}
Rate Limit Violations: {data['rate_limit_violations']}

Event Types:
"""
        
        for event_type, count in data['event_types'].items():
            report += f"  {event_type}: {count}\n"
        
        report += f"""
=== SUSPICIOUS ACTIVITY ===
Top Suspicious IPs:
"""
        
        for ip, count in data['suspicious_ips'].items():
            report += f"  {ip}: {count} events\n"
        
        report += f"""
=== USER ACTIVITY ===
New Users: {data['new_users']}
Active Users: {data['active_users']}

=== SUPPORT ACTIVITY ===
New Tickets: {data['new_tickets']}
Resolved Tickets: {data['resolved_tickets']}

=== SYSTEM ACTIVITY ===
New Conversions: {data['new_conversions']}
Failed Conversions: {data['failed_conversions']}
New Feedback: {data['new_feedback']}

=== RECOMMENDATIONS ===
"""
        
        # Add recommendations based on data
        if data['auth_failures'] > 50:
            report += "⚠️  High number of authentication failures detected. Consider implementing additional security measures.\n"
        
        if data['rate_limit_violations'] > 20:
            report += "⚠️  High number of rate limit violations. Monitor for potential abuse.\n"
        
        if data['failed_conversions'] / max(data['new_conversions'], 1) > 0.1:
            report += "⚠️  High conversion failure rate. Check system health.\n"
        
        if not data['suspicious_ips']:
            report += "✅ No suspicious IP activity detected.\n"
        
        return report
    
    def send_email_report(self, data, email, days):
        """Send email report"""
        try:
            subject = f'Security Report - Last {days} days'
            
            context = {
                'data': data,
                'days': days,
                'generated_at': timezone.now(),
            }
            
            # Try to use HTML template if available
            try:
                html_message = render_to_string('support/security_report.html', context)
            except:
                html_message = None
            
            # Plain text version
            plain_message = self.format_report(data, days)
            
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                html_message=html_message,
                fail_silently=False,
            )
            
        except Exception as e:
            logger.error(f'Failed to send security report email: {e}')
            raise
