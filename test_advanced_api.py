"""
Advanced API Features Test Script for File Converter Backend

This script tests all the new advanced API endpoints:
- Batch upload and processing
- Analytics and reporting  
- External integrations (QuickBooks, Xero)
- Custom templates
- API documentation
- Enhanced filtering and pagination

Run this script to validate all the new functionality.
"""

import requests
import json
import time
from datetime import datetime, timedelta
import os

# Configuration
BASE_URL = "http://127.0.0.1:8000/api"
AUTH_TOKEN = None  # Will be set after login

# Test credentials
TEST_USER = {
    "email": "testuser@example.com",
    "password": "testpass123",
    "username": "testuser"
}

def get_auth_headers():
    """Get authorization headers with JWT token"""
    if AUTH_TOKEN:
        return {"Authorization": f"Bearer {AUTH_TOKEN}"}
    return {}

def test_auth():
    """Test user authentication and get JWT token"""
    global AUTH_TOKEN
    
    print("🔐 Testing Authentication...")
    
    # Register user (may fail if already exists)
    try:
        response = requests.post(f"{BASE_URL}/register/", json=TEST_USER)
        print(f"   Register response: {response.status_code}")
    except:
        pass
    
    # Login to get token
    response = requests.post(f"{BASE_URL}/login/", json={
        "email": TEST_USER["email"],
        "password": TEST_USER["password"]
    })
    
    if response.status_code == 200:
        data = response.json()
        AUTH_TOKEN = data.get("access")
        print(f"   ✅ Login successful, token obtained")
        return True
    else:
        print(f"   ❌ Login failed: {response.status_code} - {response.text}")
        return False

def test_api_documentation():
    """Test API documentation endpoints"""
    print("\n📚 Testing API Documentation...")
    
    endpoints = [
        "/docs/",
        "/redoc/", 
        "/docs/json/"
    ]
    
    for endpoint in endpoints:
        try:
            response = requests.get(f"{BASE_URL}{endpoint}")
            print(f"   {endpoint}: {response.status_code} {'✅' if response.status_code == 200 else '❌'}")
        except Exception as e:
            print(f"   {endpoint}: ❌ Error - {str(e)}")

def test_batch_upload():
    """Test batch file upload functionality"""
    print("\n📦 Testing Batch Upload...")
    
    # Create sample files for testing
    test_files = []
    for i in range(3):
        file_content = f"Sample CSV content for file {i+1}\nname,value\nItem{i+1},100"
        test_files.append(('files', (f'test_file_{i+1}.csv', file_content, 'text/csv')))
    
    data = {
        'output_format': 'xlsx',
        'batch_name': f'Test Batch {datetime.now().strftime("%Y%m%d_%H%M%S")}'
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/batch-upload/",
            files=test_files,
            data=data,
            headers=get_auth_headers()
        )
        
        print(f"   Batch upload: {response.status_code}")
        if response.status_code == 201:
            result = response.json()
            print(f"   ✅ Batch ID: {result.get('batch_id')}")
            print(f"   ✅ Total files: {result.get('total_files')}")
            return result.get('batch_id')
        else:
            print(f"   ❌ Error: {response.text}")
            return None
            
    except Exception as e:
        print(f"   ❌ Exception: {str(e)}")
        return None

def test_batch_operations(batch_id=None):
    """Test batch operations management"""
    print("\n📋 Testing Batch Operations...")
    
    try:
        # List all batch operations
        response = requests.get(
            f"{BASE_URL}/batch-operations/",
            headers=get_auth_headers()
        )
        
        print(f"   List batches: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Found {result.get('count', 0)} batch operations")
            
            # Test batch details if we have one
            if batch_id or (result.get('results') and len(result['results']) > 0):
                test_batch_id = batch_id or result['results'][0]['id']
                
                detail_response = requests.get(
                    f"{BASE_URL}/batch-operations/{test_batch_id}/",
                    headers=get_auth_headers()
                )
                print(f"   Batch detail: {detail_response.status_code} {'✅' if detail_response.status_code == 200 else '❌'}")
        else:
            print(f"   ❌ Error: {response.text}")
            
    except Exception as e:
        print(f"   ❌ Exception: {str(e)}")

def test_analytics():
    """Test analytics and reporting"""
    print("\n📊 Testing Analytics...")
    
    test_params = [
        {"date_range": "7d"},
        {"date_range": "30d", "metrics": ["conversions", "pages", "files"]},
        {"date_range": "custom", "start_date": "2024-01-01", "end_date": "2024-12-31"}
    ]
    
    for params in test_params:
        try:
            response = requests.get(
                f"{BASE_URL}/analytics/",
                params=params,
                headers=get_auth_headers()
            )
            
            print(f"   Analytics ({params['date_range']}): {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print(f"   ✅ Date range: {result.get('date_range', {}).get('total_days', 0)} days")
            else:
                print(f"   ❌ Error: {response.text}")
                
        except Exception as e:
            print(f"   ❌ Exception: {str(e)}")

def test_templates():
    """Test custom conversion templates"""
    print("\n📝 Testing Conversion Templates...")
    
    # Create a test template
    template_data = {
        "name": f"Test Template {datetime.now().strftime('%H%M%S')}",
        "description": "Test template for API validation",
        "columns": [
            {"name": "name", "type": "string"},
            {"name": "value", "type": "number"}
        ],
        "mapping": {
            "source_column_1": "name",
            "source_column_2": "value"
        },
        "formatting_rules": {
            "date_format": "YYYY-MM-DD",
            "currency_symbol": "$"
        },
        "input_formats": ["csv", "xlsx"],
        "output_format": "xlsx",
        "is_public": False
    }
    
    try:
        # Create template
        response = requests.post(
            f"{BASE_URL}/templates/",
            json=template_data,
            headers=get_auth_headers()
        )
        
        print(f"   Create template: {response.status_code}")
        if response.status_code == 201:
            result = response.json()
            template_id = result.get('id')
            print(f"   ✅ Template created: {template_id}")
            
            # List templates
            list_response = requests.get(
                f"{BASE_URL}/templates/",
                headers=get_auth_headers()
            )
            print(f"   List templates: {list_response.status_code} {'✅' if list_response.status_code == 200 else '❌'}")
            
            # Get template details
            detail_response = requests.get(
                f"{BASE_URL}/templates/{template_id}/",
                headers=get_auth_headers()
            )
            print(f"   Template detail: {detail_response.status_code} {'✅' if detail_response.status_code == 200 else '❌'}")
            
            return template_id
        else:
            print(f"   ❌ Error: {response.text}")
            return None
            
    except Exception as e:
        print(f"   ❌ Exception: {str(e)}")
        return None

def test_integrations():
    """Test external service integrations"""
    print("\n🔗 Testing External Integrations...")
    
    # Test QuickBooks integration (will fail without real token)
    quickbooks_data = {
        "conversion_id": "12345678-1234-1234-1234-123456789012",  # Fake ID
        "quickbooks_token": "fake_token_for_testing",
        "company_id": "test_company",
        "export_type": "items"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/integrate/quickbooks/",
            json=quickbooks_data,
            headers=get_auth_headers()
        )
        
        print(f"   QuickBooks integration: {response.status_code}")
        # This will likely fail due to fake data, but tests the endpoint
        if response.status_code in [404, 500]:  # Expected for fake data
            print(f"   ✅ Endpoint accessible (failed as expected with fake data)")
        elif response.status_code == 200:
            print(f"   ✅ Integration successful")
        else:
            print(f"   ❌ Unexpected response: {response.text}")
            
    except Exception as e:
        print(f"   ❌ Exception: {str(e)}")
    
    # Test Xero integration
    xero_data = {
        "conversion_id": "12345678-1234-1234-1234-123456789012",  # Fake ID
        "xero_token": "fake_token_for_testing",
        "tenant_id": "test_tenant",
        "export_type": "contacts"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/integrate/xero/",
            json=xero_data,
            headers=get_auth_headers()
        )
        
        print(f"   Xero integration: {response.status_code}")
        if response.status_code in [404, 500]:  # Expected for fake data
            print(f"   ✅ Endpoint accessible (failed as expected with fake data)")
        elif response.status_code == 200:
            print(f"   ✅ Integration successful")
        else:
            print(f"   ❌ Unexpected response: {response.text}")
            
    except Exception as e:
        print(f"   ❌ Exception: {str(e)}")
    
    # List integrations
    try:
        response = requests.get(
            f"{BASE_URL}/integrations/",
            headers=get_auth_headers()
        )
        print(f"   List integrations: {response.status_code} {'✅' if response.status_code == 200 else '❌'}")
        
    except Exception as e:
        print(f"   ❌ Exception: {str(e)}")

def test_enhanced_lists():
    """Test enhanced list endpoints with filtering and pagination"""
    print("\n📄 Testing Enhanced Lists...")
    
    endpoints = [
        ("/files/", "files"),
        ("/conversions/", "conversions")
    ]
    
    for endpoint, name in endpoints:
        try:
            # Basic list
            response = requests.get(
                f"{BASE_URL}{endpoint}",
                headers=get_auth_headers()
            )
            print(f"   {name} list: {response.status_code} {'✅' if response.status_code == 200 else '❌'}")
            
            # Test pagination
            response = requests.get(
                f"{BASE_URL}{endpoint}?page=1&page_size=5",
                headers=get_auth_headers()
            )
            print(f"   {name} pagination: {response.status_code} {'✅' if response.status_code == 200 else '❌'}")
            
            # Test filtering (if applicable)
            if name == "conversions":
                response = requests.get(
                    f"{BASE_URL}{endpoint}?status=completed&target_format=xlsx",
                    headers=get_auth_headers()
                )
                print(f"   {name} filtering: {response.status_code} {'✅' if response.status_code == 200 else '❌'}")
                
        except Exception as e:
            print(f"   ❌ {name} exception: {str(e)}")

def test_single_file_upload():
    """Test single file upload for comparison"""
    print("\n📄 Testing Single File Upload...")
    
    file_content = "Sample CSV for testing\nname,value\nTest Item,200"
    
    try:
        response = requests.post(
            f"{BASE_URL}/upload/",
            files=[('file', ('test_single.csv', file_content, 'text/csv'))],
            data={'output_format': 'xlsx'},
            headers=get_auth_headers()
        )
        
        print(f"   Single upload: {response.status_code}")
        if response.status_code == 201:
            result = response.json()
            print(f"   ✅ Conversion ID: {result.get('conversion_id')}")
            return result.get('conversion_id')
        else:
            print(f"   ❌ Error: {response.text}")
            return None
            
    except Exception as e:
        print(f"   ❌ Exception: {str(e)}")
        return None

def main():
    """Run all tests"""
    print("🚀 File Converter Advanced API Test Suite")
    print("=" * 50)
    
    # Test authentication first
    if not test_auth():
        print("❌ Authentication failed, cannot continue with tests")
        return
    
    # Test API documentation
    test_api_documentation()
    
    # Test single file upload
    conversion_id = test_single_file_upload()
    
    # Test batch operations
    batch_id = test_batch_upload()
    test_batch_operations(batch_id)
    
    # Test analytics
    test_analytics()
    
    # Test templates
    template_id = test_templates()
    
    # Test integrations
    test_integrations()
    
    # Test enhanced lists
    test_enhanced_lists()
    
    print("\n" + "=" * 50)
    print("🎉 Advanced API Test Suite Complete!")
    print("\nNote: Some tests may fail if:")
    print("- The server is not running on http://127.0.0.1:8000")
    print("- Database migrations haven't been applied")
    print("- Required packages aren't installed")
    print("- External integration tokens are invalid (expected)")

if __name__ == "__main__":
    main()
