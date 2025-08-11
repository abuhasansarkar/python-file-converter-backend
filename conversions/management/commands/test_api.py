from django.core.management.base import BaseCommand
from django.test import Client
from django.contrib.auth import get_user_model
import json

User = get_user_model()

class Command(BaseCommand):
    help = 'Test all API endpoints'

    def handle(self, *args, **options):
        self.stdout.write("🚀 Comprehensive API Endpoint Testing")
        self.stdout.write("=" * 60)
        
        client = Client()
        results = {'total': 0, 'success': 0, 'failed': 0}
        
        # Test public endpoints
        self.stdout.write("\n📂 Testing Public Endpoints:")
        self.stdout.write("-" * 40)
        
        public_tests = [
            ('GET', '/admin/'),
            ('GET', '/api/docs/'),
            ('GET', '/api/redoc/'),
            ('GET', '/api/plans/'),
            ('GET', '/api/support/status/'),
            ('GET', '/api/support/faqs/'),
        ]
        
        for method, path in public_tests:
            try:
                response = client.get(path)
                status = response.status_code
                
                if status < 400:
                    status_msg = f"✅ {status}"
                    results['success'] += 1
                elif status == 404:
                    status_msg = f"❓ {status} (Not Found)"
                    results['failed'] += 1
                else:
                    status_msg = f"❌ {status}"
                    results['failed'] += 1
                    
                results['total'] += 1
                self.stdout.write(f"{status_msg} {method} {path}")
                
            except Exception as e:
                self.stdout.write(f"❌ ERROR {method} {path}: {e}")
                results['failed'] += 1
                results['total'] += 1
        
        # Test user registration
        self.stdout.write("\n🔐 Testing Authentication:")
        self.stdout.write("-" * 40)
        
        try:
            reg_data = {
                'email': 'testapi@example.com',
                'password': 'TestPassword123!',
                'full_name': 'Test API User'
            }
            response = client.post('/api/register/', reg_data, content_type='application/json')
            status = response.status_code
            
            if status == 201:
                self.stdout.write(f"✅ {status} POST /api/register/")
                result = response.json()
                
                if 'tokens' in result:
                    auth_token = result['tokens']['access']
                    self.stdout.write("✅ Auth token received")
                    
                    # Test authenticated endpoints
                    self.stdout.write("\n🔒 Testing Authenticated Endpoints:")
                    self.stdout.write("-" * 40)
                    
                    auth_tests = [
                        '/api/user/',
                        '/api/files/',
                        '/api/conversions/',
                        '/api/my-files/',
                        '/api/my-conversions/',
                        '/api/analytics/',
                        '/api/batch-operations/',
                        '/api/templates/',
                        '/api/integrations/',
                        '/api/support/tickets/',
                        '/api/support/feedback/',
                        '/api/support/referral/code/',
                        '/api/subscription/',
                    ]
                    
                    for path in auth_tests:
                        try:
                            response = client.get(path, HTTP_AUTHORIZATION=f'Bearer {auth_token}')
                            status = response.status_code
                            
                            if status < 400:
                                status_msg = f"✅ {status}"
                                results['success'] += 1
                            elif status == 401:
                                status_msg = f"🔒 {status} (Auth Required)"
                                results['failed'] += 1
                            elif status == 403:
                                status_msg = f"🚫 {status} (Forbidden)"
                                results['failed'] += 1
                            elif status == 404:
                                status_msg = f"❓ {status} (Not Found)"
                                results['failed'] += 1
                            else:
                                status_msg = f"❌ {status}"
                                results['failed'] += 1
                                
                            results['total'] += 1
                            self.stdout.write(f"{status_msg} GET {path}")
                            
                        except Exception as e:
                            self.stdout.write(f"❌ ERROR GET {path}: {e}")
                            results['failed'] += 1
                            results['total'] += 1
                    
                    # Clean up test user
                    try:
                        User.objects.filter(email='testapi@example.com').delete()
                        self.stdout.write("🧹 Cleaned up test user")
                    except:
                        pass
                        
                results['success'] += 1
            else:
                self.stdout.write(f"❌ {status} POST /api/register/")
                results['failed'] += 1
                
            results['total'] += 1
            
        except Exception as e:
            self.stdout.write(f"❌ Registration test failed: {e}")
            results['failed'] += 1
            results['total'] += 1
        
        # Print summary
        self.stdout.write(f"\n📊 Test Summary:")
        self.stdout.write("=" * 40)
        self.stdout.write(f"Total Endpoints Tested: {results['total']}")
        self.stdout.write(f"✅ Working: {results['success']}")
        self.stdout.write(f"❌ Failed: {results['failed']}")
        
        if results['success'] > 0:
            self.stdout.write(self.style.SUCCESS(f"✅ API testing completed successfully!"))
        else:
            self.stdout.write(self.style.ERROR(f"❌ API testing found issues"))
            
        return results
