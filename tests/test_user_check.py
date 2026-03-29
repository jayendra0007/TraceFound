#!/usr/bin/env python
from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import check_password_hash

db = SQLiteWrapper()
user = db.get_user_by_email('admin@tracefound.com')
if user:
    print(f'✅ User found: {user["email"]}')
    print(f'Password hash exists: {bool(user.get("password_hash"))}')
    # Try checking a test password
    if user.get("password_hash"):
        test_pass = check_password_hash(user.get("password_hash"), "admin123")
        print(f'Test password match with "admin123": {test_pass}')
else:
    print('❌ User not found')
