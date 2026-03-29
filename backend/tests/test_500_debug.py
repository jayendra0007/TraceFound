"""Reproduce the 500 error on /report-lost and other DB pages."""
import requests
import traceback

BASE = "http://127.0.0.1:5000"
s = requests.Session()

# 1) Login as admin via browser session
print("=== Login as admin ===")
r = s.get(f"{BASE}/admin/login")
print(f"GET /admin/login: {r.status_code}")

# Extract CSRF token from the login page
import re
m = re.search(r'name="csrf_token"\s*value="([^"]+)"', r.text)
if not m:
    m = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', r.text)
csrf = m.group(1) if m else ""
print(f"CSRF token found: {bool(csrf)}")

r = s.post(f"{BASE}/admin/login", data={
    "csrf_token": csrf,
    "email": "admin@tracefound.com",
    "password": "admin123"
}, allow_redirects=True)
print(f"POST /admin/login: {r.status_code} (url: {r.url})")

# 2) Now try report-lost as admin
print("\n=== Test pages as admin ===")
pages = [
    "/report-lost",
    "/report-found", 
    "/dashboard",
    "/browse",
    "/admin/dashboard",
    "/admin/claims",
    "/admin/lost-items",
    "/admin/found-items",
    "/admin/users",
    "/admin/settings",
]

for page in pages:
    try:
        r = s.get(f"{BASE}{page}", allow_redirects=True)
        status = f"{r.status_code}"
        if r.status_code >= 400:
            # Look for error info in the response
            error_info = ""
            if "Traceback" in r.text:
                error_info = r.text[r.text.index("Traceback"):][:500]
            elif "500" in r.text or "Server Error" in r.text:
                error_info = "500 Server Error page shown"
            status += f" - {error_info}" if error_info else ""
        print(f"GET {page}: {status}")
    except Exception as e:
        print(f"GET {page}: EXCEPTION - {e}")

# 3) Now try as regular user
print("\n=== Login as regular user ===")
s2 = requests.Session()
r = s2.get(f"{BASE}/login")
m = re.search(r'name="csrf_token"\s*value="([^"]+)"', r.text)
csrf = m.group(1) if m else ""

r = s2.post(f"{BASE}/login", data={
    "csrf_token": csrf,
    "email": "test@test.com",
    "password": "Test1234"
}, allow_redirects=True)
print(f"POST /login: {r.status_code} (url: {r.url})")

for page in ["/report-lost", "/report-found", "/dashboard", "/browse"]:
    try:
        r = s2.get(f"{BASE}{page}", allow_redirects=True)
        status = f"{r.status_code}"
        if r.status_code >= 400:
            error_info = ""
            if "Traceback" in r.text:
                error_info = r.text[r.text.index("Traceback"):][:500]
            elif "500" in r.text or "Server Error" in r.text:
                error_info = "500 Server Error page shown"
            status += f" - {error_info}" if error_info else ""
        print(f"GET {page}: {status}")
    except Exception as e:
        print(f"GET {page}: EXCEPTION - {e}")
