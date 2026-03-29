#!/usr/bin/env python3
"""
Integration test for OTP flow
"""
import requests
import json
from bs4 import BeautifulSoup

BASE_URL = "http://127.0.0.1:5000"

def extract_csrf_token(html):
    """Extract CSRF token from HTML"""
    soup = BeautifulSoup(html, 'html.parser')
    csrf_input = soup.find('input', {'name': 'csrf_token'})
    if csrf_input:
        return csrf_input.get('value')
    return None

def test_login_flow():
    """Test complete login flow with OTP"""
    print("=" * 60)
    print("OTP LOGIN INTEGRATION TEST")
    print("=" * 60)
    
    # Create session for maintaining cookies
    session = requests.Session()
    
    # Step 1: Get login page to extract CSRF token
    print("\nStep 1: Get login page")
    response = session.get(f"{BASE_URL}/login")
    print(f"  Status: {response.status_code}")
    
    csrf_token = extract_csrf_token(response.text)
    if csrf_token:
        print(f"  ✓ CSRF token extracted: {csrf_token[:20]}...")
    else:
        print("  ✗ Failed to extract CSRF token")
        return False
    
    # Step 2: Test with invalid credentials
    print("\nStep 2: Test login with invalid password")
    response = session.post(f"{BASE_URL}/login", data={
        'email': 'admin@tracefound.com',
        'password': 'wrongpassword',
        'csrf_token': csrf_token
    }, allow_redirects=False)
    
    print(f"  Status: {response.status_code}")
    if response.status_code == 200 and "Invalid email or password" in response.text:
        print("  ✓ Correctly rejected invalid credentials")
    else:
        print(f"  ✗ Unexpected response")
    
    # Step 3: Test with valid credentials
    print("\nStep 3: Test login with valid credentials (admin account)")
    
    # First, get admin login page to get fresh CSRF token
    response = session.get(f"{BASE_URL}/admin/login")
    csrf_token = extract_csrf_token(response.text)
    
    response = session.post(f"{BASE_URL}/admin/login", data={
        'email': 'admin@tracefound.com',
        'password': 'admin123',
        'csrf_token': csrf_token
    }, allow_redirects=False)
    
    print(f"  Status: {response.status_code}")
    
    if response.status_code in (302, 307):  # Redirect
        print(f"  ✓ Got redirect (Status: {response.status_code})")
        location = response.headers.get('Location', '')
        print(f"  Redirect location: {location}")
        
        if '/verify-otp' in location:
            print("  ✓ Redirected to OTP verification")
        else:
            print("  ✗ Did not redirect to OTP verification")
            return False
    else:
        print(f"  ✗ Expected redirect, got {response.status_code}")
        return False
    
    # Step 4: Check if OTP verification page is accessible
    print("\nStep 4: Access OTP verification page")
    response = session.get(f"{BASE_URL}/verify-otp")
    print(f"  Status: {response.status_code}")
    
    if response.status_code == 200:
        print("  ✓ OTP verification page accessible")
        
        # Check if email is shown on page
        if 'admin@tracefound.com' in response.text:
            print("  ✓ Email shown on OTP page")
        
        # Extract CSRF token from OTP page
        otp_csrf = extract_csrf_token(response.text)
        if otp_csrf:
            print(f"  ✓ CSRF token available for OTP submission")
        else:
            print("  ✗ No CSRF token on OTP page")
    else:
        print(f"  ✗ Could not access OTP page (Status: {response.status_code})")
        return False
    
    # Step 5: Test invalid OTP
    print("\nStep 5: Test invalid OTP")
    response = session.post(f"{BASE_URL}/verify-otp", data={
        'otp': '000000',
        'csrf_token': otp_csrf
    }, allow_redirects=False)
    
    print(f"  Status: {response.status_code}")
    if response.status_code == 200 and "Invalid or expired OTP" in response.text:
        print("  ✓ Correctly rejected invalid OTP")
    else:
        print(f"  ! Response: {response.status_code}")
    
    # Step 6: Test resend OTP endpoint
    print("\nStep 6: Test resend OTP endpoint")
    response = session.post(f"{BASE_URL}/resend-otp", 
        headers={'X-CSRF-Token': otp_csrf},
        json={})
    
    print(f"  Status: {response.status_code}")
    if response.status_code == 200:
        print("  ✓ Resend OTP request succeeded")
        data = response.json()
        if data.get('success'):
            print(f"  ✓ Message: {data['success']}")
    else:
        print(f"  ! Status: {response.status_code}")
    
    # Step 7: Verify routes exist
    print("\nStep 7: Verify OTP routes in app")
    
    # Check if routes exist by testing OPTIONS or making requests
    verify_otp_status = session.get(f"{BASE_URL}/verify-otp", allow_redirects=False).status_code
    resend_otp_status = session.post(f"{BASE_URL}/resend-otp", 
        json={},
        headers={'X-CSRF-Token': otp_csrf},
        allow_redirects=False).status_code
    
    print(f"  /verify-otp status: {verify_otp_status} (should protect with auth)")
    print(f"  /resend-otp status: {resend_otp_status}")
    
    return True

if __name__ == "__main__":
    try:
        success = test_login_flow()
        
        print("\n" + "=" * 60)
        if success is False:
            print("✗ Test failed")
            exit(1)
        else:
            print("✓ Integration test completed")
            exit(0)
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
