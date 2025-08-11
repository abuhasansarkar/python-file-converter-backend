from django.contrib.auth import get_user_model
from rest_framework import serializers
from django.utils import timezone
from .models import SubscriptionPlan, UserSubscription, RefundRequest

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    pages_remaining = serializers.IntegerField(read_only=True)
    is_trial_active = serializers.BooleanField(read_only=True)
    is_subscription_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'full_name', 'tier', 'daily_page_limit', 'pages_used_today',
            'pages_remaining', 'date_joined', 'subscription_status', 
            'subscription_current_period_end', 'trial_start', 'trial_end', 
            'trial_used', 'is_trial_active', 'is_subscription_active'
        ]
        read_only_fields = [
            'id', 'date_joined', 'pages_used_today', 'pages_remaining',
            'subscription_status', 'subscription_current_period_end', 
            'trial_start', 'trial_end', 'is_trial_active', 'is_subscription_active'
        ]

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['email', 'full_name', 'password']

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data, password=password)
        return user

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        from django.contrib.auth import authenticate
        user = authenticate(request=self.context.get('request'), email=attrs['email'], password=attrs['password'])
        if not user:
            raise serializers.ValidationError('Invalid credentials')
        if not user.is_active:
            raise serializers.ValidationError('User inactive')
        attrs['user'] = user
        return attrs


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = [
            'id', 'name', 'description', 'tier', 'daily_page_limit',
            'monthly_price', 'yearly_price', 'features', 'stripe_price_id'
        ]


class CreateSessionSerializer(serializers.Serializer):
    price_id = serializers.CharField(max_length=255)
    mode = serializers.ChoiceField(choices=['subscription', 'payment'])
    billing_cycle = serializers.ChoiceField(
        choices=['monthly', 'yearly'], 
        default='monthly', 
        required=False
    )
    success_url = serializers.URLField(required=False)
    cancel_url = serializers.URLField(required=False)


class TrialActivationSerializer(serializers.Serializer):
    def validate(self, attrs):
        user = self.context['request'].user
        if user.trial_used:
            raise serializers.ValidationError("Trial already used")
        if user.is_subscription_active:
            raise serializers.ValidationError("Already have active subscription")
        return attrs


class RefundRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = RefundRequest
        fields = ['id', 'stripe_charge_id', 'amount', 'reason', 'status', 'created_at']
        read_only_fields = ['id', 'status', 'created_at']

    def validate_stripe_charge_id(self, value):
        # Add validation to ensure charge belongs to the user
        user = self.context['request'].user
        # You can add Stripe API call here to validate the charge
        return value


class UserSubscriptionSerializer(serializers.ModelSerializer):
    plan = SubscriptionPlanSerializer(read_only=True)
    
    class Meta:
        model = UserSubscription
        fields = [
            'id', 'plan', 'status', 'current_period_start', 
            'current_period_end', 'created_at', 'cancelled_at'
        ]


class SubscriptionUpdateSerializer(serializers.Serializer):
    new_price_id = serializers.CharField(max_length=255)
    
    def validate_new_price_id(self, value):
        # Validate that the price_id exists in our SubscriptionPlan
        if not SubscriptionPlan.objects.filter(stripe_price_id=value, is_active=True).exists():
            raise serializers.ValidationError("Invalid price ID")
        return value
