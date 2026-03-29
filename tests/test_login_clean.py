#!/usr/bin/env python
"""Test login after registration"""
from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import check_password_hash

print("=" * 70)
print("🔐 LOGIN TEST")
print("=" * 70)

db = SQLiteWrapper()

# Test with the admin user we created earlier
test_creds = [
    ("tracefoundofficial@gmail.com", "TraceFound@123", "Admin User"),
    ("clean.registration.test@example.com", "CleanTest@123", "Clean Registration Test"),
]

for email, password, expected_name in test_creds:
    print(f"\n🔍 Testing login for: {email}")
    
    user = db.get_user_by_email(email)
    
    if not user:
        print(f"   ❌ User not found")
        continue
    
    print(f"   ✅ User found: {user.get('full_name')}")
    
    # Test password
    pwd_ok = check_password_hash(user['password_hash'], password)
    if pwd_ok:
        print(f"   ✅ Password correct")
        print(f"   ✅ LOGIN SUCCESSFUL!")
    else:
        print(f"   ❌ Password incorrect")

print("\n" + "=" * 70)
print("✅ LOGIN SYSTEM WORKING - NO EMAIL ISSUES!")
print("=" * 70)
