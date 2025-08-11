from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    SupportTicket, TicketResponse, FAQ, Feedback, 
    ReferralCode, ReferralUsage, SecurityLog
)

User = get_user_model()


class TicketResponseSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = TicketResponse
        fields = [
            'id', 'message', 'response_type', 'user_email', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'user_email']


class SupportTicketSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source='user.email', read_only=True)
    responses = TicketResponseSerializer(many=True, read_only=True)
    assigned_to_email = serializers.CharField(source='assigned_to.email', read_only=True)
    
    class Meta:
        model = SupportTicket
        fields = [
            'id', 'subject', 'description', 'category', 'priority', 'status',
            'user_email', 'assigned_to_email', 'responses', 'created_at', 
            'updated_at', 'resolved_at'
        ]
        read_only_fields = [
            'id', 'user_email', 'assigned_to_email', 'created_at', 
            'updated_at', 'resolved_at'
        ]


class CreateTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = ['subject', 'description', 'category', 'priority']
    
    def validate_subject(self, value):
        if len(value.strip()) < 5:
            raise serializers.ValidationError("Subject must be at least 5 characters long")
        return value.strip()
    
    def validate_description(self, value):
        if len(value.strip()) < 20:
            raise serializers.ValidationError("Description must be at least 20 characters long")
        return value.strip()


class TicketResponseCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketResponse
        fields = ['message']
    
    def validate_message(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Message must be at least 10 characters long")
        return value.strip()


class FAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQ
        fields = [
            'id', 'question', 'answer', 'category', 'is_featured', 
            'view_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'view_count', 'created_at', 'updated_at']


class FeedbackSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = Feedback
        fields = [
            'id', 'feedback_type', 'rating', 'comments', 'page_url',
            'user_email', 'is_reviewed', 'created_at'
        ]
        read_only_fields = ['id', 'user_email', 'is_reviewed', 'created_at']
    
    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value
    
    def validate_comments(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Comments must be at least 10 characters long")
        return value.strip()


class FeedbackCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feedback
        fields = ['feedback_type', 'rating', 'comments', 'page_url']
    
    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value
    
    def validate_comments(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Comments must be at least 10 characters long")
        return value.strip()


class ReferralCodeSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source='user.email', read_only=True)
    can_be_used = serializers.SerializerMethodField()
    remaining_uses = serializers.SerializerMethodField()
    
    class Meta:
        model = ReferralCode
        fields = [
            'id', 'code', 'user_email', 'discount_percentage', 
            'referrer_bonus_pages', 'referee_bonus_pages', 'usage_count',
            'max_usage', 'can_be_used', 'remaining_uses', 'is_active',
            'expires_at', 'created_at'
        ]
        read_only_fields = [
            'id', 'code', 'user_email', 'usage_count', 'created_at'
        ]
    
    def get_can_be_used(self, obj):
        return obj.can_be_used()
    
    def get_remaining_uses(self, obj):
        return max(0, obj.max_usage - obj.usage_count)


class ReferralUsageSerializer(serializers.ModelSerializer):
    referral_code_text = serializers.CharField(source='referral_code.code', read_only=True)
    used_by_email = serializers.CharField(source='used_by.email', read_only=True)
    referrer_email = serializers.CharField(source='referral_code.user.email', read_only=True)
    
    class Meta:
        model = ReferralUsage
        fields = [
            'id', 'referral_code_text', 'used_by_email', 'referrer_email',
            'discount_applied', 'bonus_pages_awarded', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class ApplyReferralSerializer(serializers.Serializer):
    referral_code = serializers.CharField(max_length=20)
    
    def validate_referral_code(self, value):
        try:
            code = ReferralCode.objects.get(code=value.upper(), is_active=True)
            if not code.can_be_used():
                raise serializers.ValidationError("This referral code has expired or reached its usage limit")
            return value.upper()
        except ReferralCode.DoesNotExist:
            raise serializers.ValidationError("Invalid referral code")


class SecurityLogSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = SecurityLog
        fields = [
            'id', 'user_email', 'event_type', 'description', 'ip_address',
            'user_agent', 'request_path', 'metadata', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


# Analytics serializers
class SupportAnalyticsSerializer(serializers.Serializer):
    """Serializer for support analytics data"""
    total_tickets = serializers.IntegerField()
    open_tickets = serializers.IntegerField()
    resolved_tickets = serializers.IntegerField()
    avg_resolution_time_hours = serializers.FloatField()
    tickets_by_category = serializers.DictField()
    tickets_by_priority = serializers.DictField()
    recent_tickets = SupportTicketSerializer(many=True)


class FeedbackAnalyticsSerializer(serializers.Serializer):
    """Serializer for feedback analytics data"""
    total_feedback = serializers.IntegerField()
    average_rating = serializers.FloatField()
    rating_distribution = serializers.DictField()
    feedback_by_type = serializers.DictField()
    recent_feedback = FeedbackSerializer(many=True)


class ReferralAnalyticsSerializer(serializers.Serializer):
    """Serializer for referral analytics data"""
    total_referral_codes = serializers.IntegerField()
    total_referral_uses = serializers.IntegerField()
    top_referrers = serializers.ListField()
    conversion_rate = serializers.FloatField()
    total_bonus_pages_awarded = serializers.IntegerField()
