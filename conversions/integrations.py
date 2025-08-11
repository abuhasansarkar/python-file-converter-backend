import requests
import json
from typing import Dict, Any, Optional
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


class QuickBooksService:
    """Service for QuickBooks Online integration"""
    
    def __init__(self, access_token: str, company_id: Optional[str] = None):
        self.access_token = access_token
        self.company_id = company_id
        self.base_url = "https://sandbox-quickbooks.api.intuit.com"  # Use sandbox for development
        self.headers = {
            'Authorization': f'Bearer {access_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
    
    def export_data(self, conversion, export_type: str) -> Dict[str, Any]:
        """Export conversion data to QuickBooks"""
        if not conversion.result_file:
            raise ValueError("Conversion has no result file")
        
        # Read conversion data (implement based on file format)
        data = self._read_conversion_data(conversion)
        
        if export_type == 'customers':
            return self._create_customers(data)
        elif export_type == 'vendors':
            return self._create_vendors(data)
        elif export_type == 'items':
            return self._create_items(data)
        elif export_type == 'invoices':
            return self._create_invoices(data)
        elif export_type == 'bills':
            return self._create_bills(data)
        else:
            raise ValueError(f"Unsupported export type: {export_type}")
    
    def _read_conversion_data(self, conversion) -> list:
        """Read and parse conversion result data"""
        # This is a simplified implementation
        # In production, you would parse the actual file content
        # based on the conversion format (CSV, JSON, Excel, etc.)
        
        # For demonstration, return sample data
        return [
            {
                'name': 'Sample Item 1',
                'description': 'Sample description',
                'price': 100.00,
                'quantity': 1
            },
            {
                'name': 'Sample Item 2', 
                'description': 'Another description',
                'price': 200.00,
                'quantity': 2
            }
        ]
    
    def _create_customers(self, data: list) -> Dict[str, Any]:
        """Create customers in QuickBooks"""
        created_count = 0
        errors = []
        
        for record in data:
            try:
                customer_data = {
                    "Name": record.get('name', 'Unknown Customer'),
                    "CompanyName": record.get('company', ''),
                    "BillAddr": {
                        "Line1": record.get('address', ''),
                        "City": record.get('city', ''),
                        "Country": record.get('country', ''),
                        "PostalCode": record.get('zip', '')
                    }
                }
                
                response = self._make_request('POST', f'/v3/company/{self.company_id}/customer', customer_data)
                if response.get('QueryResponse'):
                    created_count += 1
                    
            except Exception as e:
                errors.append(f"Failed to create customer {record.get('name', 'Unknown')}: {str(e)}")
        
        return {
            'id': f'customers_export_{created_count}',
            'url': f'{self.base_url}/app/customers',
            'records_count': created_count,
            'errors': errors
        }
    
    def _create_vendors(self, data: list) -> Dict[str, Any]:
        """Create vendors in QuickBooks"""
        created_count = 0
        errors = []
        
        for record in data:
            try:
                vendor_data = {
                    "Name": record.get('name', 'Unknown Vendor'),
                    "CompanyName": record.get('company', ''),
                    "BillAddr": {
                        "Line1": record.get('address', ''),
                        "City": record.get('city', ''),
                        "Country": record.get('country', ''),
                        "PostalCode": record.get('zip', '')
                    }
                }
                
                response = self._make_request('POST', f'/v3/company/{self.company_id}/vendor', vendor_data)
                if response.get('QueryResponse'):
                    created_count += 1
                    
            except Exception as e:
                errors.append(f"Failed to create vendor {record.get('name', 'Unknown')}: {str(e)}")
        
        return {
            'id': f'vendors_export_{created_count}',
            'url': f'{self.base_url}/app/vendors',
            'records_count': created_count,
            'errors': errors
        }
    
    def _create_items(self, data: list) -> Dict[str, Any]:
        """Create items in QuickBooks"""
        created_count = 0
        errors = []
        
        for record in data:
            try:
                item_data = {
                    "Name": record.get('name', 'Unknown Item'),
                    "Description": record.get('description', ''),
                    "Type": "Inventory",
                    "UnitPrice": float(record.get('price', 0)),
                    "QtyOnHand": int(record.get('quantity', 0)),
                    "InvStartDate": "2024-01-01"
                }
                
                response = self._make_request('POST', f'/v3/company/{self.company_id}/item', item_data)
                if response.get('QueryResponse'):
                    created_count += 1
                    
            except Exception as e:
                errors.append(f"Failed to create item {record.get('name', 'Unknown')}: {str(e)}")
        
        return {
            'id': f'items_export_{created_count}',
            'url': f'{self.base_url}/app/items',
            'records_count': created_count,
            'errors': errors
        }
    
    def _create_invoices(self, data: list) -> Dict[str, Any]:
        """Create invoices in QuickBooks"""
        # Simplified implementation - would need customer lookup in real scenario
        return {
            'id': 'invoices_export_demo',
            'url': f'{self.base_url}/app/invoices',
            'records_count': len(data),
            'errors': []
        }
    
    def _create_bills(self, data: list) -> Dict[str, Any]:
        """Create bills in QuickBooks"""
        # Simplified implementation - would need vendor lookup in real scenario
        return {
            'id': 'bills_export_demo',
            'url': f'{self.base_url}/app/bills',
            'records_count': len(data),
            'errors': []
        }
    
    def _make_request(self, method: str, endpoint: str, data: dict = None) -> Dict[str, Any]:
        """Make authenticated request to QuickBooks API"""
        url = f"{self.base_url}{endpoint}"
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=self.headers)
            elif method == 'POST':
                response = requests.post(url, headers=self.headers, json=data)
            elif method == 'PUT':
                response = requests.put(url, headers=self.headers, json=data)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            raise Exception(f"QuickBooks API request failed: {str(e)}")


class XeroService:
    """Service for Xero integration"""
    
    def __init__(self, access_token: str, tenant_id: Optional[str] = None):
        self.access_token = access_token
        self.tenant_id = tenant_id
        self.base_url = "https://api.xero.com/api.xro/2.0"
        self.headers = {
            'Authorization': f'Bearer {access_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json',
            'Xero-tenant-id': tenant_id
        }
    
    def export_data(self, conversion, export_type: str) -> Dict[str, Any]:
        """Export conversion data to Xero"""
        if not conversion.result_file:
            raise ValueError("Conversion has no result file")
        
        # Read conversion data
        data = self._read_conversion_data(conversion)
        
        if export_type == 'contacts':
            return self._create_contacts(data)
        elif export_type == 'items':
            return self._create_items(data)
        elif export_type == 'invoices':
            return self._create_invoices(data)
        elif export_type == 'bills':
            return self._create_bills(data)
        else:
            raise ValueError(f"Unsupported export type: {export_type}")
    
    def _read_conversion_data(self, conversion) -> list:
        """Read and parse conversion result data"""
        # Simplified implementation - same as QuickBooks for demo
        return [
            {
                'name': 'Sample Contact 1',
                'email': 'contact1@example.com',
                'phone': '123-456-7890',
                'address': '123 Main St'
            },
            {
                'name': 'Sample Contact 2',
                'email': 'contact2@example.com', 
                'phone': '098-765-4321',
                'address': '456 Oak Ave'
            }
        ]
    
    def _create_contacts(self, data: list) -> Dict[str, Any]:
        """Create contacts in Xero"""
        created_count = 0
        errors = []
        
        for record in data:
            try:
                contact_data = {
                    "Name": record.get('name', 'Unknown Contact'),
                    "EmailAddress": record.get('email', ''),
                    "Phones": [
                        {
                            "PhoneType": "DEFAULT",
                            "PhoneNumber": record.get('phone', '')
                        }
                    ],
                    "Addresses": [
                        {
                            "AddressType": "POBOX",
                            "AddressLine1": record.get('address', '')
                        }
                    ]
                }
                
                response = self._make_request('PUT', '/Contacts', {"Contacts": [contact_data]})
                if response.get('Contacts'):
                    created_count += 1
                    
            except Exception as e:
                errors.append(f"Failed to create contact {record.get('name', 'Unknown')}: {str(e)}")
        
        return {
            'id': f'contacts_export_{created_count}',
            'url': 'https://go.xero.com/Contacts/View',
            'records_count': created_count,
            'errors': errors
        }
    
    def _create_items(self, data: list) -> Dict[str, Any]:
        """Create items in Xero"""
        created_count = 0
        errors = []
        
        for record in data:
            try:
                item_data = {
                    "Code": record.get('code', record.get('name', 'ITEM')),
                    "Name": record.get('name', 'Unknown Item'),
                    "Description": record.get('description', ''),
                    "PurchaseDetails": {
                        "UnitPrice": float(record.get('cost', 0))
                    },
                    "SalesDetails": {
                        "UnitPrice": float(record.get('price', 0))
                    }
                }
                
                response = self._make_request('PUT', '/Items', {"Items": [item_data]})
                if response.get('Items'):
                    created_count += 1
                    
            except Exception as e:
                errors.append(f"Failed to create item {record.get('name', 'Unknown')}: {str(e)}")
        
        return {
            'id': f'items_export_{created_count}',
            'url': 'https://go.xero.com/Inventory/Items',
            'records_count': created_count,
            'errors': errors
        }
    
    def _create_invoices(self, data: list) -> Dict[str, Any]:
        """Create invoices in Xero"""
        # Simplified implementation
        return {
            'id': 'invoices_export_demo',
            'url': 'https://go.xero.com/AccountsReceivable/View.aspx',
            'records_count': len(data),
            'errors': []
        }
    
    def _create_bills(self, data: list) -> Dict[str, Any]:
        """Create bills in Xero"""
        # Simplified implementation
        return {
            'id': 'bills_export_demo',
            'url': 'https://go.xero.com/AccountsPayable/View.aspx',
            'records_count': len(data),
            'errors': []
        }
    
    def _make_request(self, method: str, endpoint: str, data: dict = None) -> Dict[str, Any]:
        """Make authenticated request to Xero API"""
        url = f"{self.base_url}{endpoint}"
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=self.headers)
            elif method == 'PUT':
                response = requests.put(url, headers=self.headers, json=data)
            elif method == 'POST':
                response = requests.post(url, headers=self.headers, json=data)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            raise Exception(f"Xero API request failed: {str(e)}")
