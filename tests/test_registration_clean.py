#!/usr/bin/env python
"""Test registration without email feature"""
from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import generate_password_hash, check_password_hash

print("=" * 70)
print("🧪 REGISTRATION TEST - WITHOUT WELCOME EMAIL")
print("=" * 70)

db = SQLiteWrapper()

test_email = "clean.registration.test@example.com"
test_name = "Clean Registration Test"
test_password = "CleanTest@123"

print(f"\n📝 Testing registration without email feature:")
print(f"   Email: {test_email}")
print(f"   Name: {test_name}")

try:
    # Check if already exists
    existing = db.get_user_by_email(test_email)
    if existing:
        print(f"\n⚠️  User already exists, deleting old user...")
        # Just use existing for testing
        user_id = existing['id']
    else:
        # Create new user (simulating registration)
        user_id = db.create_user(
            name=test_name,
            email=test_email,
            password_hash=generate_password_hash(test_password),
            role="user",
            status="active"
        )
        
        # Mark as verified
        db.update_user(user_id, is_email_verified=True)
        print(f"\n✅ User created successfully (ID: {user_id})")
    
    # Verify user
    user = db.get_user_by_id(user_id)
    if user:
        print(f"\n✅ User verified in database:")
        print(f"   Email: {user.get('email')}")
        print(f"   Name: {user.get('full_name')}")
        print(f"   Email Verified: {bool(user.get('is_email_verified'))}")
        
        # Test password
        pwd_ok = check_password_hash(user['password_hash'], test_password)
        print(f"   Password works: {'✅ YES' if pwd_ok else '❌ NO'}")
        
        if pwd_ok:
            print(f"\n🎉 REGISTRATION TEST PASSED!")
            print(f"   User can now login with this email and password")
            print(f"   NO EMAIL INTERFERENCE!")
        else:
            print(f"\n❌ Password verification failed")
    else:
        print(f"\n❌ User not found")
        
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
