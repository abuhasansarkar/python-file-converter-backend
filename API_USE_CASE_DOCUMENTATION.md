# API Use Case Documentation

## File Converter API - Comprehensive Endpoint Guide

**Base URL**: `http://127.0.0.1:8000`
**API Version**: 1.0
**Authentication**: JWT Bearer Token
**Content-Type**: `application/json`

---

## 📋 Table of Contents

1. [Authentication Endpoints](#authentication-endpoints)
2. [User Management](#user-management)  
3. [File Conversion](#file-conversion)
4. [Subscription Management](#subscription-management)
5. [Support System](#support-system)
6. [Analytics & Reporting](#analytics--reporting)
7. [External Integrations](#external-integrations)
8. [Admin Features](#admin-features)

---

## 🔐 Authentication Endpoints

### User Registration
- **Endpoint**: `POST /api/register/`
- **Use Case**: Register a new user account
- **Authentication**: None required
- **Request Body**:
```json
{
    "email": "user@example.com",
    "password": "SecurePassword123!",
    "full_name": "John Doe",
    "phone_number": "+1234567890"  // Optional
}
```
- **Success Response** (201):
```json
{
    "message": "User registered successfully",
    "user": {
        "id": 1,
        "email": "user@example.com",
        "full_name": "John Doe",
        "is_verified": false
    },
    "tokens": {
        "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
        "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
    }
}
```
- **Use Cases**:
  - New user sign-up
  - Account creation with immediate JWT token
  - Stripe customer creation

### User Login
- **Endpoint**: `POST /api/login/`
- **Use Case**: Authenticate existing user
- **Authentication**: None required
- **Request Body**:
```json
{
    "email": "user@example.com", 
    "password": "SecurePassword123!"
}
```
- **Success Response** (200):
```json
{
    "message": "Login successful",
    "user": {
        "id": 1,
        "email": "user@example.com",
        "full_name": "John Doe",
        "subscription_status": "active"
    },
    "tokens": {
        "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
        "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
    }
}
```
- **Use Cases**:
  - User authentication
  - JWT token refresh
  - Session management

### Email Verification
- **Endpoint**: `POST /api/verify-email/`
- **Use Case**: Verify user email address
- **Authentication**: Bearer Token
- **Request Body**:
```json
{
    "token": "email_verification_token_here"
}
```
- **Success Response** (200):
```json
{
    "message": "Email verified successfully",
    "user": {
        "is_verified": true
    }
}
```
- **Use Cases**:
  - Email confirmation
  - Account activation
  - Security verification

---

## 👤 User Management

### Get User Profile
- **Endpoint**: `GET /api/user/`
- **Use Case**: Retrieve current user's profile information
- **Authentication**: Bearer Token required
- **Success Response** (200):
```json
{
    "id": 1,
    "email": "user@example.com",
    "full_name": "John Doe",
    "phone_number": "+1234567890",
    "is_verified": true,
    "subscription_status": "active",
    "stripe_customer_id": "cus_1234567890",
    "created_at": "2024-01-01T00:00:00Z"
}
```
- **Use Cases**:
  - Profile display
  - Account settings
  - Subscription status check

### Update User Profile
- **Endpoint**: `PUT /api/user/`
- **Use Case**: Update user profile information
- **Authentication**: Bearer Token required
- **Request Body**:
```json
{
    "full_name": "John Smith",
    "phone_number": "+1987654321"
}
```
- **Success Response** (200):
```json
{
    "message": "Profile updated successfully",
    "user": {
        "id": 1,
        "full_name": "John Smith",
        "phone_number": "+1987654321"
    }
}
```
- **Use Cases**:
  - Profile editing
  - Contact information updates
  - Account maintenance

---

## 📁 File Conversion

### File Upload & Conversion
- **Endpoint**: `POST /api/upload/`
- **Use Case**: Upload and convert a single file
- **Authentication**: Bearer Token required
- **Request**: Multipart form-data
```
file: [binary file data]
target_format: "pdf"
```
- **Success Response** (201):
```json
{
    "id": 1,
    "original_filename": "document.docx",
    "file_size": 1024576,
    "original_format": "docx",
    "target_format": "pdf",
    "status": "pending",
    "created_at": "2024-01-01T00:00:00Z"
}
```
- **Use Cases**:
  - Document conversion (DOCX to PDF, etc.)
  - Image format conversion
  - File processing queue

### Get User Files
- **Endpoint**: `GET /api/files/`
- **Use Case**: List all user's uploaded files with pagination
- **Authentication**: Bearer Token required
- **Query Parameters**:
  - `page`: Page number (default: 1)
  - `page_size`: Items per page (default: 10)
  - `format`: Filter by file format
  - `status`: Filter by conversion status
- **Success Response** (200):
```json
{
    "count": 100,
    "next": "http://127.0.0.1:8000/api/files/?page=2",
    "previous": null,
    "results": [
        {
            "id": 1,
            "original_filename": "document.docx",
            "target_format": "pdf", 
            "status": "completed",
            "download_url": "/api/download/1/"
        }
    ]
}
```
- **Use Cases**:
  - File management dashboard
  - Conversion history
  - Download management

### My Files (User-specific)
- **Endpoint**: `GET /api/my-files/`
- **Use Case**: Get current user's files only
- **Authentication**: Bearer Token required
- **Use Cases**:
  - Personal file list
  - User dashboard
  - File organization

### Get Conversions
- **Endpoint**: `GET /api/conversions/`
- **Use Case**: List all conversion jobs with detailed status
- **Authentication**: Bearer Token required
- **Success Response** (200):
```json
{
    "results": [
        {
            "id": 1,
            "file": {
                "original_filename": "document.docx",
                "file_size": 1024576
            },
            "status": "completed",
            "progress": 100,
            "error_message": null,
            "converted_file_url": "/media/converted/document.pdf",
            "created_at": "2024-01-01T00:00:00Z",
            "completed_at": "2024-01-01T00:01:30Z"
        }
    ]
}
```
- **Use Cases**:
  - Conversion monitoring
  - Progress tracking
  - Error handling

### Download Converted File
- **Endpoint**: `GET /api/download/{conversion_id}/`
- **Use Case**: Download the converted file
- **Authentication**: Bearer Token required
- **Success Response**: File download (binary)
- **Use Cases**:
  - File retrieval
  - Completed conversion access
  - User downloads

### Batch Upload
- **Endpoint**: `POST /api/batch-upload/`
- **Use Case**: Upload multiple files for batch conversion
- **Authentication**: Bearer Token required
- **Request**: Multipart form-data with multiple files
- **Success Response** (201):
```json
{
    "batch_id": "batch_123456",
    "files": [
        {
            "id": 1,
            "filename": "file1.docx",
            "status": "queued"
        },
        {
            "id": 2, 
            "filename": "file2.xlsx",
            "status": "queued"
        }
    ],
    "total_files": 2
}
```
- **Use Cases**:
  - Bulk file processing
  - Enterprise file conversion
  - Batch operations

### Batch Operations Management
- **Endpoint**: `GET /api/batch-operations/`
- **Use Case**: List and manage batch conversion operations
- **Authentication**: Bearer Token required
- **Success Response** (200):
```json
{
    "results": [
        {
            "id": "batch_123456",
            "total_files": 10,
            "completed_files": 8,
            "failed_files": 1,
            "in_progress": 1,
            "status": "processing",
            "created_at": "2024-01-01T00:00:00Z"
        }
    ]
}
```
- **Use Cases**:
  - Batch monitoring
  - Progress tracking
  - Bulk operation management

---

## 💳 Subscription Management

### Get Subscription Plans
- **Endpoint**: `GET /api/plans/`
- **Use Case**: List available subscription plans
- **Authentication**: None required
- **Success Response** (200):
```json
{
    "plans": [
        {
            "id": "basic",
            "name": "Basic Plan",
            "price": 9.99,
            "currency": "USD",
            "interval": "month",
            "features": [
                "100 conversions/month",
                "Basic file formats",
                "Email support"
            ]
        },
        {
            "id": "premium", 
            "name": "Premium Plan",
            "price": 19.99,
            "currency": "USD",
            "interval": "month",
            "features": [
                "Unlimited conversions",
                "All file formats",
                "Priority support",
                "Batch processing"
            ]
        }
    ]
}
```
- **Use Cases**:
  - Plan comparison
  - Pricing display
  - Subscription selection

### Create Stripe Checkout Session
- **Endpoint**: `POST /api/create-session/`
- **Use Case**: Create Stripe checkout session for subscription
- **Authentication**: Bearer Token required
- **Request Body**:
```json
{
    "price_id": "price_1234567890",
    "mode": "subscription"
}
```
- **Success Response** (200):
```json
{
    "session_id": "cs_1234567890",
    "checkout_url": "https://checkout.stripe.com/pay/cs_1234567890"
}
```
- **Use Cases**:
  - Payment processing
  - Subscription upgrades
  - Checkout flow

### Get Current Subscription
- **Endpoint**: `GET /api/subscription/`
- **Use Case**: Get user's current subscription details
- **Authentication**: Bearer Token required
- **Success Response** (200):
```json
{
    "id": "sub_1234567890",
    "status": "active",
    "plan": {
        "name": "Premium Plan",
        "price": 19.99,
        "interval": "month"
    },
    "current_period_start": "2024-01-01T00:00:00Z",
    "current_period_end": "2024-02-01T00:00:00Z",
    "cancel_at_period_end": false
}
```
- **Use Cases**:
  - Subscription status
  - Billing information
  - Account management

### Start Free Trial
- **Endpoint**: `POST /api/subscribe/trial/`
- **Use Case**: Start a free trial subscription
- **Authentication**: Bearer Token required
- **Success Response** (200):
```json
{
    "message": "Free trial started successfully",
    "trial_end": "2024-01-15T00:00:00Z",
    "subscription": {
        "status": "trialing",
        "plan": "premium"
    }
}
```
- **Use Cases**:
  - Trial activation
  - User onboarding
  - Feature testing

### Stripe Webhook
- **Endpoint**: `POST /api/webhook/stripe/`
- **Use Case**: Handle Stripe webhook events
- **Authentication**: Stripe signature verification
- **Use Cases**:
  - Payment processing
  - Subscription updates
  - Billing events

---

## 🎧 Support System

### Support Tickets
- **Endpoint**: `GET /api/support/tickets/`
- **Use Case**: List user's support tickets
- **Authentication**: Bearer Token required
- **Success Response** (200):
```json
{
    "results": [
        {
            "id": 1,
            "subject": "Conversion Issue",
            "description": "PDF conversion is failing",
            "status": "open",
            "priority": "medium",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:30:00Z"
        }
    ]
}
```

### Create Support Ticket
- **Endpoint**: `POST /api/support/tickets/`
- **Use Case**: Create a new support ticket
- **Authentication**: Bearer Token required
- **Request Body**:
```json
{
    "subject": "Conversion Issue",
    "description": "I'm having trouble converting my PDF file",
    "priority": "medium",
    "category": "technical"
}
```
- **Use Cases**:
  - Customer support
  - Issue reporting
  - Help requests

### Get Support Status
- **Endpoint**: `GET /api/support/status/`
- **Use Case**: Get system status and support availability
- **Authentication**: None required
- **Success Response** (200):
```json
{
    "system_status": "operational",
    "support_available": true,
    "estimated_response_time": "2 hours",
    "known_issues": []
}
```
- **Use Cases**:
  - Status page
  - System monitoring
  - Support availability

### FAQ Management
- **Endpoint**: `GET /api/support/faqs/`
- **Use Case**: Get frequently asked questions
- **Authentication**: None required
- **Success Response** (200):
```json
{
    "categories": [
        {
            "name": "General",
            "faqs": [
                {
                    "question": "How do I convert a file?",
                    "answer": "Upload your file and select the target format..."
                }
            ]
        }
    ]
}
```
- **Use Cases**:
  - Self-service support
  - Help documentation
  - User guidance

### Feedback System
- **Endpoint**: `GET /api/support/feedback/`
- **Use Case**: List user feedback submissions
- **Authentication**: Bearer Token required

### Submit Feedback
- **Endpoint**: `POST /api/support/feedback/`
- **Use Case**: Submit user feedback
- **Authentication**: Bearer Token required
- **Request Body**:
```json
{
    "rating": 5,
    "comment": "Great service! Very fast conversions.",
    "category": "general"
}
```
- **Use Cases**:
  - User feedback collection
  - Service improvement
  - Customer satisfaction

### Referral Code Generation
- **Endpoint**: `GET /api/support/referral/code/`
- **Use Case**: Get user's referral code
- **Authentication**: Bearer Token required
- **Success Response** (200):
```json
{
    "referral_code": "REF123456",
    "referral_url": "https://app.example.com/signup?ref=REF123456",
    "total_referrals": 5,
    "rewards_earned": 25.00
}
```
- **Use Cases**:
  - Referral program
  - User rewards
  - Growth marketing

### Referral Usage Tracking
- **Endpoint**: `GET /api/support/referral/usages/`
- **Use Case**: Track referral code usage
- **Authentication**: Bearer Token required
- **Success Response** (200):
```json
{
    "total_uses": 5,
    "successful_referrals": 3,
    "pending_rewards": 15.00,
    "referrals": [
        {
            "referred_user": "john@example.com",
            "signup_date": "2024-01-01T00:00:00Z",
            "status": "active",
            "reward_amount": 5.00
        }
    ]
}
```
- **Use Cases**:
  - Referral tracking
  - Reward calculation
  - Performance metrics

---

## 📊 Analytics & Reporting

### User Analytics
- **Endpoint**: `GET /api/analytics/`
- **Use Case**: Get user's conversion analytics
- **Authentication**: Bearer Token required
- **Query Parameters**:
  - `period`: time, week, month, year
  - `format`: Filter by file format
- **Success Response** (200):
```json
{
    "period": "month",
    "total_conversions": 150,
    "successful_conversions": 148,
    "failed_conversions": 2,
    "most_used_formats": [
        {"format": "pdf", "count": 80},
        {"format": "docx", "count": 45}
    ],
    "conversion_trends": [
        {"date": "2024-01-01", "count": 5},
        {"date": "2024-01-02", "count": 8}
    ]
}
```
- **Use Cases**:
  - Usage statistics
  - Performance monitoring
  - User insights

### Support Analytics (Admin)
- **Endpoint**: `GET /api/support/analytics/support/`
- **Use Case**: Get support system analytics (Admin only)
- **Authentication**: Bearer Token (Admin)
- **Success Response** (200):
```json
{
    "total_tickets": 250,
    "open_tickets": 45,
    "resolved_tickets": 200,
    "average_resolution_time": "4.5 hours",
    "ticket_trends": [
        {"date": "2024-01-01", "count": 10},
        {"date": "2024-01-02", "count": 15}
    ]
}
```
- **Use Cases**:
  - Support performance
  - Team metrics
  - System optimization

### Feedback Analytics (Admin)
- **Endpoint**: `GET /api/support/analytics/feedback/`
- **Use Case**: Get feedback analytics (Admin only)
- **Authentication**: Bearer Token (Admin)
- **Use Cases**:
  - Customer satisfaction
  - Service quality metrics
  - Improvement insights

### Referral Analytics (Admin)
- **Endpoint**: `GET /api/support/analytics/referral/`
- **Use Case**: Get referral program analytics (Admin only)
- **Authentication**: Bearer Token (Admin)
- **Use Cases**:
  - Growth metrics
  - Referral effectiveness
  - Reward tracking

---

## 🔗 External Integrations

### Integration List
- **Endpoint**: `GET /api/integrations/`
- **Use Case**: List available external integrations
- **Authentication**: Bearer Token required
- **Success Response** (200):
```json
{
    "integrations": [
        {
            "name": "QuickBooks",
            "status": "available",
            "description": "Export converted files to QuickBooks",
            "oauth_url": "/api/integrations/quickbooks/connect/"
        },
        {
            "name": "Xero",
            "status": "connected",
            "description": "Export files to Xero accounting",
            "last_sync": "2024-01-01T00:00:00Z"
        }
    ]
}
```
- **Use Cases**:
  - Third-party connections
  - Workflow automation
  - Data export

### QuickBooks Integration
- **Endpoint**: `GET /api/integrations/quickbooks/connect/`
- **Use Case**: Initiate QuickBooks OAuth connection
- **Authentication**: Bearer Token required
- **Use Cases**:
  - Accounting integration
  - Financial data export
  - Business workflow

### Xero Integration
- **Endpoint**: `GET /api/integrations/xero/connect/`
- **Use Case**: Initiate Xero OAuth connection
- **Authentication**: Bearer Token required
- **Use Cases**:
  - Accounting integration
  - Invoice processing
  - Financial reporting

---

## 📝 Template System

### Template List
- **Endpoint**: `GET /api/templates/`
- **Use Case**: List available conversion templates
- **Authentication**: Bearer Token required
- **Success Response** (200):
```json
{
    "templates": [
        {
            "id": 1,
            "name": "Invoice Template",
            "description": "Standard invoice conversion template",
            "input_formats": ["docx", "xlsx"],
            "output_format": "pdf",
            "settings": {
                "page_size": "A4",
                "orientation": "portrait"
            }
        }
    ]
}
```
- **Use Cases**:
  - Standardized conversions
  - Business templates
  - Consistent formatting

### Use Template
- **Endpoint**: `POST /api/templates/{template_id}/convert/`
- **Use Case**: Convert file using specific template
- **Authentication**: Bearer Token required
- **Use Cases**:
  - Template-based conversion
  - Consistent output
  - Business documents

---

## 🛡️ Security & Admin Features

### Security Logs (Admin)
- **Endpoint**: `GET /api/support/security-logs/`
- **Use Case**: View security-related logs (Admin only)
- **Authentication**: Bearer Token (Admin)
- **Success Response** (200):
```json
{
    "logs": [
        {
            "id": 1,
            "event_type": "login_attempt",
            "user_email": "user@example.com",
            "ip_address": "192.168.1.1",
            "success": true,
            "timestamp": "2024-01-01T00:00:00Z",
            "details": "Successful login"
        }
    ]
}
```
- **Use Cases**:
  - Security monitoring
  - Audit trails
  - Threat detection

---

## 📖 API Documentation

### Swagger/OpenAPI Documentation
- **Endpoint**: `GET /api/docs/`
- **Use Case**: Interactive API documentation
- **Authentication**: None required
- **Use Cases**:
  - API exploration
  - Development reference
  - Testing interface

### ReDoc Documentation
- **Endpoint**: `GET /api/redoc/`
- **Use Case**: Alternative API documentation format
- **Authentication**: None required
- **Use Cases**:
  - Clean documentation view
  - API reference
  - Integration guide

### JSON Schema
- **Endpoint**: `GET /api/docs/json/`
- **Use Case**: OpenAPI schema in JSON format
- **Authentication**: None required
- **Use Cases**:
  - API client generation
  - Schema validation
  - Development tools

---

## 🚨 Error Handling

### Common Error Responses

#### 400 Bad Request
```json
{
    "error": "Bad Request",
    "message": "Invalid input data",
    "details": {
        "email": ["This field is required."]
    }
}
```

#### 401 Unauthorized
```json
{
    "error": "Unauthorized",
    "message": "Authentication credentials were not provided."
}
```

#### 403 Forbidden
```json
{
    "error": "Forbidden", 
    "message": "You do not have permission to perform this action."
}
```

#### 404 Not Found
```json
{
    "error": "Not Found",
    "message": "The requested resource was not found."
}
```

#### 429 Rate Limited
```json
{
    "error": "Too Many Requests",
    "message": "Rate limit exceeded. Try again later.",
    "retry_after": 60
}
```

#### 500 Internal Server Error
```json
{
    "error": "Internal Server Error",
    "message": "An unexpected error occurred."
}
```

---

## 📌 Rate Limiting

- **Default Rate Limit**: 100 requests per minute per user
- **File Upload Limit**: 10 uploads per minute
- **Batch Operations**: 5 batch operations per hour
- **API Documentation Access**: Unlimited

---

## 🔑 Authentication Headers

For all authenticated endpoints, include:
```
Authorization: Bearer {your_jwt_token}
Content-Type: application/json
```

---

## 📱 Usage Examples

### Complete User Registration & File Conversion Flow

1. **Register User**:
```bash
curl -X POST http://127.0.0.1:8000/api/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePassword123!",
    "full_name": "John Doe"
  }'
```

2. **Upload & Convert File**:
```bash
curl -X POST http://127.0.0.1:8000/api/upload/ \
  -H "Authorization: Bearer {token}" \
  -F "file=@document.docx" \
  -F "target_format=pdf"
```

3. **Check Conversion Status**:
```bash
curl -X GET http://127.0.0.1:8000/api/conversions/ \
  -H "Authorization: Bearer {token}"
```

4. **Download Converted File**:
```bash
curl -X GET http://127.0.0.1:8000/api/download/1/ \
  -H "Authorization: Bearer {token}" \
  -o converted_file.pdf
```

---

This comprehensive API documentation covers all available endpoints in the File Converter system. Each endpoint is designed to provide specific functionality for file conversion, user management, subscription handling, and customer support.
