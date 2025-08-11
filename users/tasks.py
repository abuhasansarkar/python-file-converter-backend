"""
Celery tasks for subscription management and maintenance
"""
from celery import shared_task
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db.models import Q
import logging

User = get_user_model()
logger = logging.getLogger(__name__)


@shared_task
def expire_trials():
    """
    Celery task to expire trials that have ended
    Run this daily via cron job or periodic task
    """
    now = timezone.now()
    
    # Find users with expired trials
    expired_trial_users = User.objects.filter(
        trial_end__lt=now,
        tier__in=['pro', 'enterprise'],
        subscription_status__isnull=True  # No active subscription
    )
    
    expired_count = 0
    for user in expired_trial_users:
        if not user.is_subscription_active:
            # Reset to free tier
            user.tier = 'free'
            user.daily_page_limit = 50
            user.save(update_fields=['tier', 'daily_page_limit'])
            expired_count += 1
            logger.info(f"Expired trial for user {user.email}")
    
    logger.info(f"Expired {expired_count} trials")
    return f"Expired {expired_count} trials"


@shared_task
def check_subscription_status():
    """
    Check and update subscription statuses
    This can be used as a backup to webhook processing
    """
    from .stripe_service import StripeService
    import stripe
    
    users_with_subscriptions = User.objects.filter(
        stripe_subscription_id__isnull=False,
        subscription_status__in=['active', 'trialing']
    )
    
    updated_count = 0
    for user in users_with_subscriptions:
        try:
            # Retrieve subscription from Stripe
            subscription = stripe.Subscription.retrieve(user.stripe_subscription_id)
            
            # Update user subscription data
            old_status = user.subscription_status
            user.update_subscription_from_stripe(subscription)
            
            if old_status != user.subscription_status:
                updated_count += 1
                logger.info(f"Updated subscription for user {user.email}: {old_status} -> {user.subscription_status}")
                
        except stripe.error.StripeError as e:
            logger.error(f"Error checking subscription for user {user.email}: {e}")
    
    logger.info(f"Updated {updated_count} subscription statuses")
    return f"Updated {updated_count} subscription statuses"


@shared_task
def send_trial_expiration_warnings():
    """
    Send warnings to users whose trials are expiring soon
    """
    from django.core.mail import send_mail
    from django.conf import settings
    
    # Find trials expiring in 3 days
    warning_date = timezone.now() + timezone.timedelta(days=3)
    
    users_to_warn = User.objects.filter(
        trial_end__date=warning_date.date(),
        trial_end__gte=timezone.now(),
        subscription_status__isnull=True  # No active subscription
    )
    
    warned_count = 0
    for user in users_to_warn:
        try:
            send_mail(
                subject='Your Free Trial Expires Soon!',
                message=f'''
Hi {user.full_name or user.email},

Your free trial of our Pro features expires in 3 days on {user.trial_end.strftime('%B %d, %Y')}.

To continue enjoying unlimited file conversions, upgrade to a paid plan:
- Pro Plan: $9.99/month or $95.88/year (save 20%)
- Enterprise Plan: $29.99/month or $269.88/year (save 25%)

Visit your account dashboard to upgrade and continue your productivity.

Best regards,
The File Converter Team
                ''',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            warned_count += 1
            logger.info(f"Sent trial warning to {user.email}")
            
        except Exception as e:
            logger.error(f"Failed to send trial warning to {user.email}: {e}")
    
    logger.info(f"Sent trial warnings to {warned_count} users")
    return f"Sent trial warnings to {warned_count} users"


@shared_task
def reset_daily_usage():
    """
    Reset daily usage counters for all users
    Run this daily at midnight
    """
    from django.db import transaction
    
    today = timezone.localdate()
    
    with transaction.atomic():
        updated_count = User.objects.filter(
            pages_used_date__lt=today
        ).update(
            pages_used_today=0,
            pages_used_date=today
        )
    
    logger.info(f"Reset daily usage for {updated_count} users")
    return f"Reset daily usage for {updated_count} users"


@shared_task
def cleanup_old_stripe_events():
    """
    Clean up old Stripe webhook events (older than 30 days)
    """
    from .models import StripeEvent
    
    cutoff_date = timezone.now() - timezone.timedelta(days=30)
    deleted_count, _ = StripeEvent.objects.filter(
        processed_at__lt=cutoff_date
    ).delete()
    
    logger.info(f"Cleaned up {deleted_count} old Stripe events")
    return f"Cleaned up {deleted_count} old Stripe events"


@shared_task
def generate_subscription_report():
    """
    Generate daily subscription metrics report
    """
    from .models import UserSubscription
    
    today = timezone.now().date()
    
    # Count active subscriptions by tier
    active_free = User.objects.filter(tier='free').count()
    active_pro = User.objects.filter(tier='pro', subscription_status='active').count()
    active_enterprise = User.objects.filter(tier='enterprise', subscription_status='active').count()
    active_trials = User.objects.filter(
        trial_end__gte=timezone.now(),
        subscription_status__isnull=True
    ).count()
    
    # New subscriptions today
    new_subscriptions_today = UserSubscription.objects.filter(
        created_at__date=today
    ).count()
    
    # Cancelled subscriptions today  
    cancelled_today = UserSubscription.objects.filter(
        cancelled_at__date=today
    ).count()
    
    report = {
        'date': today.isoformat(),
        'active_free_users': active_free,
        'active_pro_subscribers': active_pro,
        'active_enterprise_subscribers': active_enterprise,
        'active_trials': active_trials,
        'new_subscriptions_today': new_subscriptions_today,
        'cancelled_subscriptions_today': cancelled_today,
        'total_paying_subscribers': active_pro + active_enterprise
    }
    
    logger.info(f"Subscription report: {report}")
    return report
