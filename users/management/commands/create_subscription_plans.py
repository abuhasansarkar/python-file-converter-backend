"""
Management command to create subscription plans
Usage: python manage.py create_subscription_plans
"""
from django.core.management.base import BaseCommand
from users.models import SubscriptionPlan


class Command(BaseCommand):
    help = 'Create default subscription plans'

    def handle(self, *args, **options):
        # Create Free Plan
        free_plan, created = SubscriptionPlan.objects.get_or_create(
            tier='free',
            defaults={
                'name': 'Free Plan',
                'description': 'Basic file conversion with limited usage',
                'stripe_price_id': 'price_free',  # Placeholder - Free doesn't need Stripe
                'stripe_product_id': 'prod_free',
                'daily_page_limit': 50,
                'monthly_price': 0.00,
                'yearly_price': 0.00,
                'features': [
                    '50 pages per day',
                    'Basic file formats (PDF, CSV, Excel)',
                    'Standard conversion speed',
                    'Email support'
                ],
                'sort_order': 1
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created Free Plan'))

        # Create Pro Plan - Monthly
        pro_monthly, created = SubscriptionPlan.objects.get_or_create(
            stripe_price_id='price_pro_monthly',
            defaults={
                'name': 'Pro Plan (Monthly)',
                'description': 'Enhanced file conversion for professionals',
                'tier': 'pro',
                'stripe_product_id': 'prod_pro',
                'daily_page_limit': 200,
                'monthly_price': 9.99,
                'yearly_price': None,
                'features': [
                    '200 pages per day',
                    'All file formats (PDF, CSV, Excel, QBO)',
                    'Priority conversion speed',
                    'API access',
                    'Priority email support',
                    '14-day free trial'
                ],
                'sort_order': 2
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created Pro Plan (Monthly)'))

        # Create Pro Plan - Yearly
        pro_yearly, created = SubscriptionPlan.objects.get_or_create(
            stripe_price_id='price_pro_yearly',
            defaults={
                'name': 'Pro Plan (Yearly)',
                'description': 'Enhanced file conversion for professionals - Save 20%',
                'tier': 'pro',
                'stripe_product_id': 'prod_pro',
                'daily_page_limit': 200,
                'monthly_price': 7.99,  # Equivalent monthly price
                'yearly_price': 95.88,  # 20% discount
                'features': [
                    '200 pages per day',
                    'All file formats (PDF, CSV, Excel, QBO)',
                    'Priority conversion speed',
                    'API access',
                    'Priority email support',
                    '14-day free trial',
                    '20% savings vs monthly'
                ],
                'sort_order': 3
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created Pro Plan (Yearly)'))

        # Create Enterprise Plan - Monthly
        enterprise_monthly, created = SubscriptionPlan.objects.get_or_create(
            stripe_price_id='price_enterprise_monthly',
            defaults={
                'name': 'Enterprise Plan (Monthly)',
                'description': 'Unlimited file conversion for businesses',
                'tier': 'enterprise',
                'stripe_product_id': 'prod_enterprise',
                'daily_page_limit': 1000,
                'monthly_price': 29.99,
                'yearly_price': None,
                'features': [
                    '1000 pages per day',
                    'All file formats plus custom formats',
                    'Fastest conversion speed',
                    'Full API access with higher limits',
                    'Dedicated customer success manager',
                    'Custom integrations',
                    'SLA guarantee',
                    '30-day free trial'
                ],
                'sort_order': 4
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created Enterprise Plan (Monthly)'))

        # Create Enterprise Plan - Yearly
        enterprise_yearly, created = SubscriptionPlan.objects.get_or_create(
            stripe_price_id='price_enterprise_yearly',
            defaults={
                'name': 'Enterprise Plan (Yearly)',
                'description': 'Unlimited file conversion for businesses - Save 25%',
                'tier': 'enterprise',
                'stripe_product_id': 'prod_enterprise',
                'daily_page_limit': 1000,
                'monthly_price': 22.49,  # Equivalent monthly price
                'yearly_price': 269.88,  # 25% discount
                'features': [
                    '1000 pages per day',
                    'All file formats plus custom formats',
                    'Fastest conversion speed',
                    'Full API access with higher limits',
                    'Dedicated customer success manager',
                    'Custom integrations',
                    'SLA guarantee',
                    '30-day free trial',
                    '25% savings vs monthly'
                ],
                'sort_order': 5
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created Enterprise Plan (Yearly)'))

        self.stdout.write(
            self.style.SUCCESS(
                '\nSubscription plans created successfully!\n'
                'Remember to:\n'
                '1. Create corresponding products and prices in your Stripe Dashboard\n'
                '2. Update the stripe_price_id fields with actual Stripe price IDs\n'
                '3. Set your Stripe API keys in environment variables\n'
                '4. Configure webhook endpoints in Stripe Dashboard'
            )
        )
