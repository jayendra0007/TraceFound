#!/usr/bin/env python3
"""Direct test without separate server process"""
import sys
import os

# Make sure we're using the fresh module
if 'app' in sys.modules:
    del sys.modules['app']

# Now import
from app import create_app

app = create_app()

# Test the route directly
with app.test_client() as client:
    # Get login page 
    response = client.get('/admin/login')
    print(f"GET /admin/login: {response.status_code}")
    
    # Extract CSRF token
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(response.data, 'html.parser')
    csrf_input = soup.find('input', {'name': 'csrf_token'})
    csrf_value = csrf_input.get('value') if csrf_input else "no_token"
    
    # Try login
    response = client.post('/admin/login', data={
        'email': 'admin@tracefound.com',
        'password': 'admin123',
        'csrf_token': csrf_value
    }, follow_redirects=False)
    
    print(f"POST /admin/login: {response.status_code}")
    if response.status_code in (301, 302, 307):
        location = response.headers.get('Location', '')
        print(f"Location: {location}")
        
        if '/verify-otp' in location:
            print("✓ Correctly redirects to /verify-otp")
        elif '/admin/dashboard' in location:
            print("✗ ERROR: Redirects to /admin/dashboard instead of /verify-otp")
            print("\nThis suggests the old code is still being executed")
            
            # Check the actual code in the function
            import inspect
            from app import admin_login
            source = inspect.getsource(admin_login)
            print("\nActual admin_login function source (last 500 chars):")
            print(source[-500:])
        else:
            print(f"! Unexpected redirect: {location}")
    else:
        print(f"Response:\n{response.data.decode()[:500]}")
