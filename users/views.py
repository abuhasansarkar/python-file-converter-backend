from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.utils import timezone
import json
import logging

from .serializers import (
    RegisterSerializer, LoginSerializer, UserSerializer,
    SubscriptionPlanSerializer, CreateSessionSerializer,
    TrialActivationSerializer, RefundRequestSerializer,
    UserSubscriptionSerializer, SubscriptionUpdateSerializer
)
from .models import SubscriptionPlan, RefundRequest, UserSubscription
from .stripe_service import StripeService
from rest_framework_simplejwt.tokens import RefreshToken
# from django_ratelimit.decorators import ratelimit  # Temporarily disabled
from django.utils.crypto import get_random_string
from django.core.mail import send_mail
from django.conf import settings
from .models import EmailVerificationToken
# from django.utils.decorators import method_decorator  # Temporarily disabled

User = get_user_model()
logger = logging.getLogger(__name__)

def get_tokens_for_user(user):
	refresh = RefreshToken.for_user(user)
	return {
		'refresh': str(refresh),
		'access': str(refresh.access_token),
	}

# @method_decorator(ratelimit(key='ip', rate='5/m', block=True), name='dispatch')  # Disabled
class RegisterView(generics.CreateAPIView):
	serializer_class = RegisterSerializer
	permission_classes = [permissions.AllowAny]

	def create(self, request, *args, **kwargs):
		response = super().create(request, *args, **kwargs)
		user = User.objects.get(pk=response.data['id']) if 'id' in response.data else None
		token_data = get_tokens_for_user(user) if user else {}
		# create email verification token
		if user:
			token = EmailVerificationToken.objects.create(user=user)
			# In real environment send email; here we include token for debugging
			try:
				send_mail(
					subject='Verify your email',
					message=f'Your verification token: {token.token}',
					from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@example.com'),
					recipient_list=[user.email],
					fail_silently=True,
				)
			except Exception:
				pass
		response.data = {
			'user': UserSerializer(user).data,
			'tokens': token_data,
			'email_verification_token': token.token if user else None
		}
		return response

# @method_decorator(ratelimit(key='ip', rate='10/m', block=True), name='dispatch')  # Disabled
class LoginView(APIView):
	permission_classes = [permissions.AllowAny]

	def post(self, request):
		serializer = LoginSerializer(data=request.data, context={'request': request})
		serializer.is_valid(raise_exception=True)
		user = serializer.validated_data['user']
		tokens = get_tokens_for_user(user)
		return Response({'user': UserSerializer(user).data, 'tokens': tokens})

class VerifyEmailView(APIView):
	permission_classes = [permissions.AllowAny]

	def post(self, request):
		token_value = request.data.get('token')
		if not token_value:
			return Response({'detail': 'Token required'}, status=400)
		try:
			token = EmailVerificationToken.objects.select_related('user').get(token=token_value, used=False)
		except EmailVerificationToken.DoesNotExist:
			return Response({'detail': 'Invalid token'}, status=400)
		token.used = True
		token.save(update_fields=['used'])
		user = token.user
		user.is_active = True
		user.save(update_fields=['is_active'])
		return Response({'detail': 'Email verified', 'user': UserSerializer(user).data})

class UserDetailView(APIView):
	permission_classes = [permissions.IsAuthenticated]

	def get(self, request):
		user = request.user
		user.reset_daily_usage_if_needed()
		return Response(UserSerializer(user).data)

	def put(self, request):
		user = request.user
		serializer = UserSerializer(user, data=request.data, partial=True)
		serializer.is_valid(raise_exception=True)
		serializer.save()
		return Response(serializer.data)


# ================================
# SUBSCRIPTION MANAGEMENT VIEWS
# ================================

class SubscriptionPlansView(generics.ListAPIView):
	"""GET /api/plans/ - Lists available subscription plans"""
	serializer_class = SubscriptionPlanSerializer
	permission_classes = [permissions.AllowAny]
	queryset = SubscriptionPlan.objects.filter(is_active=True)


class CreateCheckoutSessionView(APIView):
	"""POST /api/create-session/ - Creates Stripe checkout session"""
	permission_classes = [permissions.IsAuthenticated]

	def post(self, request):
		serializer = CreateSessionSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		
		try:
			# Get success and cancel URLs from request or use defaults
			success_url = serializer.validated_data.get('success_url', 
				f"{settings.FRONTEND_URL}/subscription/success?session_id={{CHECKOUT_SESSION_ID}}")
			cancel_url = serializer.validated_data.get('cancel_url',
				f"{settings.FRONTEND_URL}/subscription/cancel")
			
			session = StripeService.create_checkout_session(
				user=request.user,
				price_id=serializer.validated_data['price_id'],
				mode=serializer.validated_data['mode'],
				success_url=success_url,
				cancel_url=cancel_url
			)
			
			return Response({
				'session_id': session.id,
				'session_url': session.url
			})
			
		except Exception as e:
			logger.error(f"Error creating checkout session: {e}")
			return Response(
				{'error': 'Failed to create checkout session'}, 
				status=status.HTTP_400_BAD_REQUEST
			)


@method_decorator(csrf_exempt, name='dispatch')
class StripeWebhookView(APIView):
	"""POST /api/webhook/ - Handles Stripe webhooks"""
	permission_classes = [permissions.AllowAny]

	def post(self, request):
		payload = request.body
		sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
		
		try:
			event = StripeService.verify_webhook_signature(payload, sig_header)
		except ValueError:
			return Response({'error': 'Invalid payload'}, status=400)
		
		# Check if event was already processed
		if StripeService.is_event_processed(event['id']):
			return Response({'status': 'already_processed'})
		
		# Handle different event types
		try:
			event_type = event['type']
			
			if event_type == 'checkout.session.completed':
				StripeService.handle_checkout_session_completed(event['data']['object'])
			
			elif event_type == 'customer.subscription.updated':
				StripeService.handle_subscription_updated(event['data']['object'])
			
			elif event_type == 'customer.subscription.deleted':
				StripeService.handle_subscription_deleted(event['data']['object'])
			
			elif event_type == 'invoice.payment_succeeded':
				# Handle successful payment
				logger.info(f"Payment succeeded: {event['id']}")
			
			elif event_type == 'invoice.payment_failed':
				# Handle failed payment
				logger.warning(f"Payment failed: {event['id']}")
			
			else:
				logger.info(f"Unhandled event type: {event_type}")
			
			# Mark event as processed
			StripeService.mark_event_processed(event)
			
			return Response({'status': 'success'})
			
		except Exception as e:
			logger.error(f"Error processing webhook {event['id']}: {e}")
			return Response({'error': 'Webhook processing failed'}, status=500)


class ActivateTrialView(APIView):
	"""POST /api/subscribe/trial/ - Activates free trial"""
	permission_classes = [permissions.IsAuthenticated]

	def post(self, request):
		serializer = TrialActivationSerializer(data=request.data, context={'request': request})
		serializer.is_valid(raise_exception=True)
		
		try:
			request.user.activate_trial()
			return Response({
				'message': 'Trial activated successfully',
				'trial_end': request.user.trial_end,
				'new_tier': request.user.tier,
				'daily_page_limit': request.user.daily_page_limit
			})
		except ValueError as e:
			return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class RefundRequestView(APIView):
	"""POST /api/refund/ - Requests money-back refund"""
	permission_classes = [permissions.IsAuthenticated]

	def post(self, request):
		serializer = RefundRequestSerializer(data=request.data, context={'request': request})
		serializer.is_valid(raise_exception=True)
		
		try:
			# Create refund request record
			refund_request = RefundRequest.objects.create(
				user=request.user,
				stripe_charge_id=serializer.validated_data['stripe_charge_id'],
				amount=serializer.validated_data['amount'],
				reason=serializer.validated_data['reason']
			)
			
			# Process refund via Stripe
			refund = StripeService.create_refund(
				charge_id=refund_request.stripe_charge_id,
				amount=refund_request.amount,
				reason='requested_by_customer'
			)
			
			# Update refund request with Stripe refund ID
			refund_request.stripe_refund_id = refund.id
			refund_request.status = 'processed'
			refund_request.processed_at = timezone.now()
			refund_request.save()
			
			return Response({
				'refund_id': refund_request.id,
				'stripe_refund_id': refund.id,
				'status': 'processed',
				'amount': refund_request.amount
			})
			
		except Exception as e:
			logger.error(f"Error processing refund: {e}")
			return Response(
				{'error': 'Failed to process refund'}, 
				status=status.HTTP_400_BAD_REQUEST
			)


class CurrentSubscriptionView(APIView):
	"""GET /api/subscription/ - Gets current subscription details"""
	permission_classes = [permissions.IsAuthenticated]

	def get(self, request):
		user = request.user
		
		# Get current subscription
		current_subscription = UserSubscription.objects.filter(
			user=user, 
			status__in=['active', 'trialing']
		).first()
		
		subscription_data = {
			'tier': user.tier,
			'subscription_status': user.subscription_status,
			'daily_page_limit': user.daily_page_limit,
			'pages_used_today': user.pages_used_today,
			'pages_remaining': user.pages_remaining,
			'trial_active': user.is_trial_active,
			'trial_end': user.trial_end,
			'subscription_active': user.is_subscription_active,
			'current_period_end': user.subscription_current_period_end,
			'current_subscription': UserSubscriptionSerializer(current_subscription).data if current_subscription else None
		}
		
		return Response(subscription_data)


class UpdateSubscriptionView(APIView):
	"""PUT /api/subscription/ - Upgrades/downgrades subscription"""
	permission_classes = [permissions.IsAuthenticated]

	def put(self, request):
		serializer = SubscriptionUpdateSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		
		user = request.user
		
		if not user.is_subscription_active:
			return Response(
				{'error': 'No active subscription to update'}, 
				status=status.HTTP_400_BAD_REQUEST
			)
		
		try:
			updated_subscription = StripeService.update_subscription(
				user=user,
				new_price_id=serializer.validated_data['new_price_id']
			)
			
			return Response({
				'message': 'Subscription updated successfully',
				'new_tier': user.tier,
				'daily_page_limit': user.daily_page_limit,
				'subscription_id': updated_subscription.id
			})
			
		except Exception as e:
			logger.error(f"Error updating subscription: {e}")
			return Response(
				{'error': 'Failed to update subscription'}, 
				status=status.HTTP_400_BAD_REQUEST
			)


class CancelSubscriptionView(APIView):
	"""DELETE /api/subscription/ - Cancels subscription"""
	permission_classes = [permissions.IsAuthenticated]

	def delete(self, request):
		user = request.user
		
		if not user.is_subscription_active:
			return Response(
				{'error': 'No active subscription to cancel'}, 
				status=status.HTTP_400_BAD_REQUEST
			)
		
		# Get cancel_at_period_end from request (default True)
		at_period_end = request.data.get('at_period_end', True)
		
		try:
			cancelled_subscription = StripeService.cancel_subscription(
				user=user,
				at_period_end=at_period_end
			)
			
			return Response({
				'message': 'Subscription cancelled successfully',
				'cancel_at_period_end': at_period_end,
				'current_period_end': user.subscription_current_period_end
			})
			
		except Exception as e:
			logger.error(f"Error cancelling subscription: {e}")
			return Response(
				{'error': 'Failed to cancel subscription'}, 
				status=status.HTTP_400_BAD_REQUEST
			)
