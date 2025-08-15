"""
Stripe integration utilities for subscription management
"""
import stripe
import logging
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import SubscriptionPlan, StripeEvent, UserSubscription, RefundRequest

User = get_user_model()
logger = logging.getLogger(__name__)

# Configure Stripe
stripe.api_key = getattr(settings, 'STRIPE_SECRET_KEY', '')


class StripeService:
    """Service class for Stripe operations"""
    
    @staticmethod
    def create_customer(user):
        """Create a Stripe customer for the user"""
        try:
            customer = stripe.Customer.create(
                email=user.email,
                name=user.full_name,
                metadata={
                    'user_id': str(user.id),
                    'user_email': user.email
                }
            )
            
            # Save customer ID to user
            user.stripe_customer_id = customer.id
            user.save(update_fields=['stripe_customer_id'])
            
            return customer
        except stripe.error.StripeError as e:
            logger.error(f"Failed to create Stripe customer for user {user.id}: {e}")
            raise e

    @staticmethod
    def get_or_create_customer(user):
        """Get existing customer or create new one"""
        if user.stripe_customer_id:
            try:
                customer = stripe.Customer.retrieve(user.stripe_customer_id)
                return customer
            except stripe.error.StripeError:
                # Customer not found, create new one
                pass
        
        return StripeService.create_customer(user)

    @staticmethod
    def create_checkout_session(user, price_id, mode='subscription', success_url=None, cancel_url=None):
        """Create a Stripe checkout session"""
        customer = StripeService.get_or_create_customer(user)
        
        session_params = {
            'customer': customer.id,
            'payment_method_types': ['card'],
            'line_items': [{
                'price': price_id,
                'quantity': 1,
            }],
            'mode': mode,
            'metadata': {
                'user_id': str(user.id),
                'user_email': user.email
            }
        }
        
        if success_url:
            session_params['success_url'] = success_url
        if cancel_url:
            session_params['cancel_url'] = cancel_url
            
        if mode == 'subscription':
            session_params['subscription_data'] = {
                'metadata': {
                    'user_id': str(user.id),
                    'user_email': user.email
                }
            }
        
        try:
            session = stripe.checkout.Session.create(**session_params)
            return session
        except stripe.error.StripeError as e:
            logger.error(f"Failed to create checkout session for user {user.id}: {e}")
            raise e

    @staticmethod
    def handle_checkout_session_completed(session):
        """Handle completed checkout session"""
        try:
            user_id = session['metadata'].get('user_id')
            if not user_id:
                logger.warning(f"No user_id in session metadata: {session['id']}")
                return
            
            user = User.objects.get(id=user_id)
            
            if session['mode'] == 'subscription':
                # Retrieve the subscription
                subscription = stripe.Subscription.retrieve(session['subscription'])
                user.update_subscription_from_stripe(subscription)
                
                # Create UserSubscription record
                plan = SubscriptionPlan.objects.filter(
                    stripe_price_id=subscription['items']['data'][0]['price']['id']
                ).first()
                
                if plan:
                    UserSubscription.objects.create(
                        user=user,
                        plan=plan,
                        stripe_subscription_id=subscription['id'],
                        stripe_customer_id=subscription['customer'],
                        status=subscription['status'],
                        current_period_start=timezone.datetime.fromtimestamp(
                            subscription['current_period_start'], tz=timezone.utc
                        ),
                        current_period_end=timezone.datetime.fromtimestamp(
                            subscription['current_period_end'], tz=timezone.utc
                        )
                    )
                
                logger.info(f"Subscription activated for user {user.email}")
            
        except User.DoesNotExist:
            logger.error(f"User not found for session: {session['id']}")
        except Exception as e:
            logger.error(f"Error handling checkout session completed: {e}")

    @staticmethod
    def handle_subscription_updated(subscription):
        """Handle subscription update webhook"""
        try:
            customer_id = subscription['customer']
            user = User.objects.get(stripe_customer_id=customer_id)
            user.update_subscription_from_stripe(subscription)
            
            # Update UserSubscription record
            user_subscription = UserSubscription.objects.filter(
                stripe_subscription_id=subscription['id']
            ).first()
            
            if user_subscription:
                user_subscription.status = subscription['status']
                user_subscription.current_period_start = timezone.datetime.fromtimestamp(
                    subscription['current_period_start'], tz=timezone.utc
                )
                user_subscription.current_period_end = timezone.datetime.fromtimestamp(
                    subscription['current_period_end'], tz=timezone.utc
                )
                user_subscription.save()
            
            logger.info(f"Subscription updated for user {user.email}")
            
        except User.DoesNotExist:
            logger.error(f"User not found for customer: {customer_id}")
        except Exception as e:
            logger.error(f"Error handling subscription update: {e}")

    @staticmethod
    def handle_subscription_deleted(subscription):
        """Handle subscription cancellation webhook"""
        try:
            customer_id = subscription['customer']
            user = User.objects.get(stripe_customer_id=customer_id)
            
            # Reset user to free tier
            user.tier = 'free'
            user.daily_page_limit = 50
            user.subscription_status = 'canceled'
            user.stripe_subscription_id = None
            user.save()
            
            # Update UserSubscription record
            user_subscription = UserSubscription.objects.filter(
                stripe_subscription_id=subscription['id']
            ).first()
            
            if user_subscription:
                user_subscription.status = 'canceled'
                user_subscription.cancelled_at = timezone.now()
                user_subscription.save()
            
            logger.info(f"Subscription cancelled for user {user.email}")
            
        except User.DoesNotExist:
            logger.error(f"User not found for customer: {customer_id}")
        except Exception as e:
            logger.error(f"Error handling subscription deletion: {e}")

    @staticmethod
    def update_subscription(user, new_price_id):
        """Update user's subscription to a new plan"""
        if not user.stripe_subscription_id:
            raise ValueError("User has no active subscription")
        
        try:
            # Get current subscription
            subscription = stripe.Subscription.retrieve(user.stripe_subscription_id)
            
            # Update subscription with new price
            updated_subscription = stripe.Subscription.modify(
                user.stripe_subscription_id,
                items=[{
                    'id': subscription['items']['data'][0]['id'],
                    'price': new_price_id,
                }],
                proration_behavior='immediate_with_invoice'
            )
            
            # Update user from the new subscription data
            user.update_subscription_from_stripe(updated_subscription)
            
            return updated_subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"Failed to update subscription for user {user.id}: {e}")
            raise e

    @staticmethod
    def cancel_subscription(user, at_period_end=True):
        """Cancel user's subscription"""
        if not user.stripe_subscription_id:
            raise ValueError("User has no active subscription")
        
        try:
            cancelled_subscription = stripe.Subscription.modify(
                user.stripe_subscription_id,
                cancel_at_period_end=at_period_end
            )
            
            if not at_period_end:
                # Immediate cancellation
                user.tier = 'free'
                user.daily_page_limit = 50
                user.subscription_status = 'cancelled'
                user.save()
            
            return cancelled_subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"Failed to cancel subscription for user {user.id}: {e}")
            raise e

    @staticmethod
    def create_refund(charge_id, amount=None, reason=None):
        """Create a refund for a charge"""
        try:
            refund_params = {
                'charge': charge_id,
            }
            
            if amount:
                refund_params['amount'] = int(amount * 100)  # Convert to cents
            
            if reason:
                refund_params['reason'] = reason
            
            refund = stripe.Refund.create(**refund_params)
            return refund
            
        except stripe.error.StripeError as e:
            logger.error(f"Failed to create refund for charge {charge_id}: {e}")
            raise e

    @staticmethod
    def verify_webhook_signature(payload, sig_header):
        """Verify Stripe webhook signature"""
        endpoint_secret = getattr(settings, 'STRIPE_WEBHOOK_SECRET', '')
        
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, endpoint_secret
            )
            return event
        except ValueError:
            logger.error("Invalid payload in webhook")
            raise ValueError("Invalid payload")
        except stripe.error.SignatureVerificationError:
            logger.error("Invalid signature in webhook")
            raise ValueError("Invalid signature")

    @staticmethod
    def is_event_processed(event_id):
        """Check if webhook event was already processed"""
        return StripeEvent.objects.filter(stripe_event_id=event_id).exists()

    @staticmethod
    def mark_event_processed(event):
        """Mark webhook event as processed"""
        StripeEvent.objects.create(
            stripe_event_id=event['id'],
            event_type=event['type'],
            data=event['data']
        )


# Import timezone for datetime operations
from django.utils import timezone
