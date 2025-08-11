from django.urls import path
from . import views

urlpatterns = [
    # Authentication endpoints
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('verify-email/', views.VerifyEmailView.as_view(), name='verify-email'),
    path('user/', views.UserDetailView.as_view(), name='user-detail'),
    
    # Subscription management endpoints
    path('plans/', views.SubscriptionPlansView.as_view(), name='subscription-plans'),
    path('create-session/', views.CreateCheckoutSessionView.as_view(), name='create-checkout-session'),
    path('webhook/', views.StripeWebhookView.as_view(), name='stripe-webhook'),
    path('subscribe/trial/', views.ActivateTrialView.as_view(), name='activate-trial'),
    path('refund/', views.RefundRequestView.as_view(), name='refund-request'),
    path('subscription/', views.CurrentSubscriptionView.as_view(), name='current-subscription'),
    path('subscription/update/', views.UpdateSubscriptionView.as_view(), name='update-subscription'),
    path('subscription/cancel/', views.CancelSubscriptionView.as_view(), name='cancel-subscription'),
]
