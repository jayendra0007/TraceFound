#!/usr/bin/env python3
import requests
from bs4 import BeautifulSoup
import subprocess
import time
import sys

BASE_URL = "http://127.0.0.1:5000"

print("Starting Flask server...")
server = subprocess.Popen([
    sys.executable, 'app.py'
], cwd=r"c:\Users\j9376\Desktop\TraceFound Project",
   stdout=subprocess.DEVNULL,
   stderr=subprocess.DEVNULL)

time.sleep(4)

try:
    session = requests.Session()
    
    # Get CSRF token from admin login page
    print("Getting admin login page...")
    r = session.get(f"{BASE_URL}/admin/login")
    soup = BeautifulSoup(r.text, 'html.parser')
    csrf_input = soup.find('input', {'name': 'csrf_token'})
    if csrf_input:
        csrf_value = csrf_input.get('value')
    else:
        csrf_value = "no_token"
    
    print(f"CSRF Token found: {bool(csrf_input)}")
    print(f"CSRF Token value: {csrf_value[:20] if csrf_value != 'no_token' else 'NOT FOUND'}...")
    
    # Try login
    print("\nAttempting login to /admin/login...")
    r = session.post(f"{BASE_URL}/admin/login", data={
        'email': 'admin@tracefound.com',
        'password': 'admin123',
        'csrf_token': csrf_value
    }, allow_redirects=False)
    
    print(f"Status Code: {r.status_code}")
    print(f"Location Header: {r.headers.get('Location', 'No location')}")
    
    # Check for redirects
    if r.status_code in (301, 302, 307):
        location = r.headers.get('Location', '')
        if '/verify-otp' in location:
            print("✓ SUCCESS: Redirected to /verify-otp")
        elif '/admin/dashboard' in location:
            print("✗ ERROR: Redirected to /admin/dashboard (not /verify-otp)")
        else:
            print(f"! Redirected to: {location}")
    else:
        print(f"! Response body (first 500 chars):\n{r.text[:500]}")
        
finally:
    # Kill server
    server.terminate()
    try:
        server.wait(timeout=5)
    except:
        server.kill()
    print("\nServer terminated")
