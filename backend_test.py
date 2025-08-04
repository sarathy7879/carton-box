#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Carton Manufacturing Management System
Tests all authentication, buyer management, order booking, billing, and PDF generation endpoints
"""

import requests
import sys
import json
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

class CartonManufacturingAPITester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.headers = {'Content-Type': 'application/json'}
        self.tests_run = 0
        self.tests_passed = 0
        
        # Test data storage
        self.test_user_id = None
        self.test_buyer_id = None
        self.test_order_id = None
        self.test_bill_id = None

    def log_test(self, name: str, success: bool, details: str = ""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED {details}")
        else:
            print(f"❌ {name} - FAILED {details}")
        return success

    def make_request(self, method: str, endpoint: str, data: Any = None, 
                    expected_status: int = 200, use_form_data: bool = False) -> tuple[bool, Dict]:
        """Make HTTP request and validate response"""
        url = f"{self.api_url}/{endpoint}"
        headers = self.headers.copy()
        
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        
        try:
            if use_form_data:
                # For OAuth2 token endpoint
                response = requests.post(url, data=data, headers={'Authorization': headers.get('Authorization', '')})
            elif method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)
            else:
                return False, {"error": f"Unsupported method: {method}"}
            
            success = response.status_code == expected_status
            try:
                response_data = response.json() if response.content else {}
            except:
                response_data = {"raw_response": response.text}
            
            if not success:
                response_data["status_code"] = response.status_code
                response_data["expected_status"] = expected_status
                
            return success, response_data
            
        except Exception as e:
            return False, {"error": str(e)}

    def test_user_registration(self) -> bool:
        """Test user registration endpoint"""
        test_data = {
            "username": f"testuser_{datetime.now().strftime('%H%M%S')}",
            "email": f"test_{datetime.now().strftime('%H%M%S')}@example.com",
            "password": "TestPass123!",
            "role": "admin"
        }
        
        success, response = self.make_request('POST', 'register', test_data, 200)
        
        if success:
            self.test_user_id = response.get('id')
            # Store credentials for login
            self.test_username = test_data['username']
            self.test_password = test_data['password']
            
        return self.log_test(
            "User Registration", 
            success,
            f"- User ID: {self.test_user_id}" if success else f"- Error: {response}"
        )

    def test_user_login(self) -> bool:
        """Test user login and token generation"""
        if not hasattr(self, 'test_username'):
            return self.log_test("User Login", False, "- No test user available")
        
        form_data = {
            'username': self.test_username,
            'password': self.test_password
        }
        
        success, response = self.make_request('POST', 'token', form_data, 200, use_form_data=True)
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            
        return self.log_test(
            "User Login", 
            success and self.token is not None,
            f"- Token received" if success else f"- Error: {response}"
        )

    def test_get_current_user(self) -> bool:
        """Test getting current user info"""
        if not self.token:
            return self.log_test("Get Current User", False, "- No token available")
        
        success, response = self.make_request('GET', 'me', expected_status=200)
        
        return self.log_test(
            "Get Current User",
            success and 'username' in response,
            f"- Username: {response.get('username')}" if success else f"- Error: {response}"
        )

    def test_create_buyer(self) -> bool:
        """Test buyer creation"""
        if not self.token:
            return self.log_test("Create Buyer", False, "- No token available")
        
        test_data = {
            "name": "Test Company Ltd",
            "company": "ABC Manufacturing Corp",
            "phone": "1234567890",
            "address": "123 Test Street, Test City, Test State 12345",
            "gst": "GST123456789"
        }
        
        success, response = self.make_request('POST', 'buyers', test_data, 200)
        
        if success:
            self.test_buyer_id = response.get('id')
            
        return self.log_test(
            "Create Buyer",
            success,
            f"- Buyer ID: {self.test_buyer_id}" if success else f"- Error: {response}"
        )

    def test_get_buyers(self) -> bool:
        """Test getting all buyers"""
        if not self.token:
            return self.log_test("Get Buyers", False, "- No token available")
        
        success, response = self.make_request('GET', 'buyers', expected_status=200)
        
        return self.log_test(
            "Get Buyers",
            success and isinstance(response, list),
            f"- Found {len(response)} buyers" if success else f"- Error: {response}"
        )

    def test_rate_calculation(self) -> bool:
        """Test auto rate calculation endpoint"""
        if not self.token:
            return self.log_test("Rate Calculation", False, "- No token available")
        
        # The endpoint expects individual parameters, not nested JSON
        test_data = {
            "dimensions": {"length": 10.0, "breadth": 8.0, "height": 6.0},
            "order_type": "box",
            "gsm_values": [120, 120, 120],
            "print_type": "1-side",
            "addons": ["pin", "handle"],
            "wastage_percent": 5.0
        }
        
        success, response = self.make_request('POST', 'calculate-rate', test_data, 200)
        
        calculated_rate = response.get('rate') if success else None
        
        return self.log_test(
            "Rate Calculation",
            success and calculated_rate is not None,
            f"- Calculated rate: ₹{calculated_rate}" if success else f"- Error: {response}"
        )

    def test_create_order(self) -> bool:
        """Test order creation with auto rate calculation"""
        if not self.token or not self.test_buyer_id:
            return self.log_test("Create Order", False, "- Missing token or buyer ID")
        
        order_date = datetime.now()
        delivery_date = order_date + timedelta(days=7)
        
        test_data = {
            "type": "box",
            "buyer_id": self.test_buyer_id,
            "order_date": order_date.isoformat(),
            "delivery_date": delivery_date.isoformat(),
            "dimensions": {"length": 10.0, "breadth": 8.0, "height": 6.0},
            "ply": 3,
            "gsm_values": [120, 120, 120],
            "quality": ["white", "white", "white"],
            "quantity": 100,
            "print_type": "1-side",
            "addons": ["pin", "handle"],
            "wastage_percent": 5.0,
            "remarks": "Test order for API testing"
        }
        
        success, response = self.make_request('POST', 'orders', test_data, 200)
        
        if success:
            self.test_order_id = response.get('id')
            self.test_order_no = response.get('order_no')
            
        return self.log_test(
            "Create Order",
            success,
            f"- Order ID: {self.test_order_id}, Order No: {self.test_order_no}" if success else f"- Error: {response}"
        )

    def test_get_orders(self) -> bool:
        """Test getting all orders"""
        if not self.token:
            return self.log_test("Get Orders", False, "- No token available")
        
        success, response = self.make_request('GET', 'orders', expected_status=200)
        
        return self.log_test(
            "Get Orders",
            success and isinstance(response, list),
            f"- Found {len(response)} orders" if success else f"- Error: {response}"
        )

    def test_get_single_order(self) -> bool:
        """Test getting a single order by ID"""
        if not self.token or not self.test_order_id:
            return self.log_test("Get Single Order", False, "- Missing token or order ID")
        
        success, response = self.make_request('GET', f'orders/{self.test_order_id}', expected_status=200)
        
        return self.log_test(
            "Get Single Order",
            success and response.get('id') == self.test_order_id,
            f"- Order retrieved successfully" if success else f"- Error: {response}"
        )

    def test_create_bill(self) -> bool:
        """Test bill creation"""
        if not self.token or not self.test_order_id:
            return self.log_test("Create Bill", False, "- Missing token or order ID")
        
        test_data = {
            "order_id": self.test_order_id,
            "tax_percent": 18.0,
            "discount": 50.0,
            "transport": 100.0
        }
        
        success, response = self.make_request('POST', 'bills', test_data, 200)
        
        if success:
            self.test_bill_id = response.get('id')
            self.test_bill_no = response.get('bill_no')
            
        return self.log_test(
            "Create Bill",
            success,
            f"- Bill ID: {self.test_bill_id}, Bill No: {self.test_bill_no}" if success else f"- Error: {response}"
        )

    def test_get_bills(self) -> bool:
        """Test getting all bills"""
        if not self.token:
            return self.log_test("Get Bills", False, "- No token available")
        
        success, response = self.make_request('GET', 'bills', expected_status=200)
        
        return self.log_test(
            "Get Bills",
            success and isinstance(response, list),
            f"- Found {len(response)} bills" if success else f"- Error: {response}"
        )

    def test_pdf_generation(self) -> bool:
        """Test PDF generation for production order"""
        if not self.token or not self.test_order_id:
            return self.log_test("PDF Generation", False, "- Missing token or order ID")
        
        try:
            url = f"{self.api_url}/orders/{self.test_order_id}/production-order-pdf"
            headers = {'Authorization': f'Bearer {self.token}'}
            
            response = requests.get(url, headers=headers)
            success = response.status_code == 200 and response.headers.get('content-type') == 'application/pdf'
            
            return self.log_test(
                "PDF Generation",
                success,
                f"- PDF size: {len(response.content)} bytes" if success else f"- Status: {response.status_code}"
            )
            
        except Exception as e:
            return self.log_test("PDF Generation", False, f"- Error: {str(e)}")

    def test_buyer_update(self) -> bool:
        """Test buyer update functionality"""
        if not self.token or not self.test_buyer_id:
            return self.log_test("Update Buyer", False, "- Missing token or buyer ID")
        
        update_data = {
            "name": "Updated Test Company Ltd",
            "company": "Updated ABC Manufacturing Corp",
            "phone": "9876543210",
            "address": "456 Updated Street, Updated City, Updated State 54321",
            "gst": "UPDATEDGST123"
        }
        
        success, response = self.make_request('PUT', f'buyers/{self.test_buyer_id}', update_data, 200)
        
        return self.log_test(
            "Update Buyer",
            success,
            f"- Buyer updated successfully" if success else f"- Error: {response}"
        )

    def test_order_filtering(self) -> bool:
        """Test order filtering functionality"""
        if not self.token:
            return self.log_test("Order Filtering", False, "- No token available")
        
        # Test filtering by buyer_id
        success, response = self.make_request('GET', f'orders?buyer_id={self.test_buyer_id}', expected_status=200)
        
        return self.log_test(
            "Order Filtering",
            success and isinstance(response, list),
            f"- Filtered orders: {len(response)}" if success else f"- Error: {response}"
        )

    def run_all_tests(self) -> bool:
        """Run all API tests in sequence"""
        print("🚀 Starting Carton Manufacturing API Tests")
        print("=" * 60)
        
        # Authentication Tests
        print("\n📋 AUTHENTICATION TESTS")
        self.test_user_registration()
        self.test_user_login()
        self.test_get_current_user()
        
        # Buyer Management Tests
        print("\n👥 BUYER MANAGEMENT TESTS")
        self.test_create_buyer()
        self.test_get_buyers()
        self.test_buyer_update()
        
        # Rate Calculation Tests
        print("\n💰 RATE CALCULATION TESTS")
        self.test_rate_calculation()
        
        # Order Management Tests
        print("\n📦 ORDER MANAGEMENT TESTS")
        self.test_create_order()
        self.test_get_orders()
        self.test_get_single_order()
        self.test_order_filtering()
        
        # Billing Tests
        print("\n💳 BILLING TESTS")
        self.test_create_bill()
        self.test_get_bills()
        
        # PDF Generation Tests
        print("\n📄 PDF GENERATION TESTS")
        self.test_pdf_generation()
        
        # Summary
        print("\n" + "=" * 60)
        print(f"📊 TEST SUMMARY")
        print(f"Tests Run: {self.tests_run}")
        print(f"Tests Passed: {self.tests_passed}")
        print(f"Tests Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run)*100:.1f}%")
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    # Use the public endpoint from frontend/.env
    BACKEND_URL = "https://f1499c93-fe9f-4c64-8622-e954cc559e1d.preview.emergentagent.com"
    
    print(f"🎯 Testing Backend API at: {BACKEND_URL}")
    
    tester = CartonManufacturingAPITester(BACKEND_URL)
    
    try:
        all_passed = tester.run_all_tests()
        return 0 if all_passed else 1
    except KeyboardInterrupt:
        print("\n⚠️  Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Unexpected error: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())