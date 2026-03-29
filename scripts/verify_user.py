#!/usr/bin/env python
"""Quick test of new user in database"""
from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import check_password_hash

db = SQLiteWrapper()

print("=" * 60)
print("TESTING USER LOGIN")
print("=" * 60)

# Test 1: tracefoundofficial@gmail.com (admin we just created)
test_email = "tracefoundofficial@gmail.com"
test_password = "TraceFound@123"

user = db.get_user_by_email(test_email)
if user:
    print(f"\n✅ User exists: {test_email}")
    print(f"   Full Name: {user.get('full_name')}")
    print(f"   Role: {user.get('role')}")
    pwd_ok = check_password_hash(user['password_hash'], test_password)
    print(f"   Password correct: {'✅ YES' if pwd_ok else '❌ NO'}")
    if pwd_ok:
        print(f"\n🎉 LOGIN WILL WORK with these credentials:")
        print(f"   Email: {test_email}")
        print(f"   Password: {test_password}")
else:
    print(f"❌ User not found: {test_email}")

print("\n" + "=" * 60)
