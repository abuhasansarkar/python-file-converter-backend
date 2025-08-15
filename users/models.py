from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.utils import timezone
from django.utils.crypto import get_random_string
import uuid


class UserManager(BaseUserManager):
	def create_user(self, email, password=None, **extra_fields):
		if not email:
			raise ValueError("Email is required")
		email = self.normalize_email(email)
		user = self.model(email=email, **extra_fields)
		user.set_password(password)
		user.save(using=self._db)
		return user

	def create_superuser(self, email, password=None, **extra_fields):
		extra_fields.setdefault('is_staff', True)
		extra_fields.setdefault('is_superuser', True)
		extra_fields.setdefault('is_active', True)
		if extra_fields.get('is_staff') is not True:
			raise ValueError('Superuser must have is_staff=True.')
		if extra_fields.get('is_superuser') is not True:
			raise ValueError('Superuser must have is_superuser=True.')
		return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
	email = models.EmailField(unique=True, max_length=255)
	full_name = models.CharField(max_length=255, blank=True)
	is_active = models.BooleanField(default=True)
	is_staff = models.BooleanField(default=False)
	date_joined = models.DateTimeField(default=timezone.now)
	
	# Subscription / usage fields
	TIER_CHOICES = [
		('free', 'Free'),
		('pro', 'Pro'),
		('enterprise', 'Enterprise'),
	]
	tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='free')
	daily_page_limit = models.PositiveIntegerField(default=50)
	pages_used_today = models.PositiveIntegerField(default=0)
	pages_used_date = models.DateField(null=True, blank=True)
	
	# Stripe integration fields
	stripe_customer_id = models.CharField(max_length=100, blank=True, null=True)
	stripe_subscription_id = models.CharField(max_length=255, blank=True, null=True)
	SUBSCRIPTION_STATUS_CHOICES = [
		('active', 'Active'),
		('trialing', 'Trialing'),
		('canceled', 'Canceled'),
		('past_due', 'Past Due'),
		('unpaid', 'Unpaid'),
		('free', 'Free'),
	]
	subscription_status = models.CharField(max_length=20, choices=SUBSCRIPTION_STATUS_CHOICES, default='free')
	subscription_current_period_end = models.DateTimeField(blank=True, null=True)
	subscription_expires = models.DateTimeField(blank=True, null=True)
	
	# Trial fields
	trial_start = models.DateTimeField(blank=True, null=True)
	trial_end = models.DateTimeField(blank=True, null=True)
	trial_used = models.BooleanField(default=False)
	
	# Referral system
	referred_by = models.ForeignKey('self', on_delete=models.SET_NULL, blank=True, null=True, related_name='referrals')
	bonus_pages = models.IntegerField(default=0)

	objects = UserManager()

	USERNAME_FIELD = 'email'
	REQUIRED_FIELDS = []

	def __str__(self):
		return self.email

	def reset_daily_usage_if_needed(self):
		today = timezone.localdate()
		if self.pages_used_date != today:
			self.pages_used_date = today
			self.pages_used_today = 0
			self.save(update_fields=['pages_used_date', 'pages_used_today'])

	@property
	def pages_remaining(self):
		self.reset_daily_usage_if_needed()
		return max(self.daily_page_limit - self.pages_used_today, 0)

	def increment_pages_used(self, pages=1):
		self.reset_daily_usage_if_needed()
		if self.pages_used_today + pages > self.daily_page_limit:
			raise ValueError("Daily page limit exceeded")
		self.pages_used_today += pages
		self.save(update_fields=['pages_used_today'])

	@property
	def is_trial_active(self):
		"""Check if user has an active trial"""
		if not self.trial_start or not self.trial_end:
			return False
		now = timezone.now()
		return self.trial_start <= now <= self.trial_end

	@property
	def is_subscription_active(self):
		"""Check if user has an active subscription"""
		if not self.subscription_status:
			return False
		return self.subscription_status in ['active', 'trialing']

	def activate_trial(self):
		"""Activate 14-day free trial"""
		if self.trial_used:
			raise ValueError("Trial already used")
		
		now = timezone.now()
		self.trial_start = now
		self.trial_end = now + timezone.timedelta(days=14)
		self.trial_used = True
		self.tier = 'pro'  # Give pro benefits during trial
		self.daily_page_limit = 200  # Pro limit during trial
		self.save()

	def update_subscription_from_stripe(self, subscription_data):
		"""Update user subscription from Stripe webhook data"""
		self.stripe_subscription_id = subscription_data.get('id')
		self.subscription_status = subscription_data.get('status')
		
		# Update current period end
		period_end = subscription_data.get('current_period_end')
		if period_end:
			self.subscription_current_period_end = timezone.datetime.fromtimestamp(
				period_end, tz=timezone.utc
			)
		
		# Update tier based on subscription
		price_id = None
		if subscription_data.get('items', {}).get('data'):
			price_id = subscription_data['items']['data'][0]['price']['id']
		
		# Map price_id to tier (you'll configure these in Stripe)
		if price_id:
			tier_mapping = {
				'price_pro_monthly': 'pro',
				'price_pro_yearly': 'pro', 
				'price_enterprise_monthly': 'enterprise',
				'price_enterprise_yearly': 'enterprise',
			}
			new_tier = tier_mapping.get(price_id, 'free')
			
			if new_tier != self.tier:
				self.tier = new_tier
				# Update daily limits based on tier
				if new_tier == 'pro':
					self.daily_page_limit = 200
				elif new_tier == 'enterprise':
					self.daily_page_limit = 1000
				else:
					self.daily_page_limit = 50
		
		self.save()


def generate_token():
    return get_random_string(48)


class EmailVerificationToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_tokens')
    token = models.CharField(max_length=64, unique=True, default=generate_token)
    created_at = models.DateTimeField(auto_now_add=True)
    used = models.BooleanField(default=False)

    def __str__(self):
        return f"EmailToken(user={self.user_id}, used={self.used})"


class SubscriptionPlan(models.Model):
    """Subscription plans configuration"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    description = models.TextField()
    tier = models.CharField(max_length=20, choices=User.TIER_CHOICES)
    
    # Stripe configuration
    stripe_price_id = models.CharField(max_length=255, unique=True)
    stripe_product_id = models.CharField(max_length=255)
    
    # Plan features
    daily_page_limit = models.PositiveIntegerField()
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2)
    yearly_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Plan characteristics
    is_active = models.BooleanField(default=True)
    features = models.JSONField(default=list)  # List of features
    sort_order = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', 'monthly_price']

    def __str__(self):
        return f"{self.name} - ${self.monthly_price}/month"


class StripeEvent(models.Model):
    """Track processed Stripe webhooks to prevent duplicate processing"""
    stripe_event_id = models.CharField(max_length=255, unique=True)
    event_type = models.CharField(max_length=100)
    processed_at = models.DateTimeField(auto_now_add=True)
    data = models.JSONField()

    def __str__(self):
        return f"{self.event_type} - {self.stripe_event_id}"


class UserSubscription(models.Model):
    """Track user subscription history and changes"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscription_history')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE)
    
    # Stripe data
    stripe_subscription_id = models.CharField(max_length=255)
    stripe_customer_id = models.CharField(max_length=255)
    
    # Subscription lifecycle
    status = models.CharField(max_length=50)
    current_period_start = models.DateTimeField()
    current_period_end = models.DateTimeField()
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.email} - {self.plan.name} ({self.status})"


class RefundRequest(models.Model):
    """Track refund requests and their status"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='refund_requests')
    
    # Stripe data
    stripe_charge_id = models.CharField(max_length=255)
    stripe_refund_id = models.CharField(max_length=255, blank=True, null=True)
    
    # Request details
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.TextField()
    
    # Status tracking
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('processed', 'Processed'),
        ('rejected', 'Rejected'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Refund {self.user.email} - ${self.amount} ({self.status})"