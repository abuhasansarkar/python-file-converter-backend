"""
Filter classes for support app
"""
from django_filters import rest_framework as filters
from .models import SupportTicket, Feedback


class SupportTicketFilter(filters.FilterSet):
    """Filter for support tickets"""
    status = filters.ChoiceFilter(choices=SupportTicket.STATUS_CHOICES)
    priority = filters.ChoiceFilter(choices=SupportTicket.PRIORITY_CHOICES)
    category = filters.ChoiceFilter(choices=SupportTicket.CATEGORY_CHOICES)
    created_at = filters.DateFromToRangeFilter()
    
    # Date range filters
    created_after = filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    
    # Has responses filter
    has_responses = filters.BooleanFilter(method='filter_has_responses')
    
    class Meta:
        model = SupportTicket
        fields = ['status', 'priority', 'category', 'created_at']
    
    def filter_has_responses(self, queryset, name, value):
        """Filter tickets that have responses"""
        if value:
            return queryset.filter(responses__isnull=False).distinct()
        else:
            return queryset.filter(responses__isnull=True)


class FeedbackFilter(filters.FilterSet):
    """Filter for feedback"""
    rating = filters.NumberFilter()
    rating_gte = filters.NumberFilter(field_name='rating', lookup_expr='gte')
    rating_lte = filters.NumberFilter(field_name='rating', lookup_expr='lte')
    feedback_type = filters.ChoiceFilter(choices=Feedback.FEEDBACK_TYPE_CHOICES)
    created_at = filters.DateFromToRangeFilter()
    
    # Date range filters
    created_after = filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    
    class Meta:
        model = Feedback
        fields = ['rating', 'feedback_type', 'created_at']
