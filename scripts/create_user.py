#!/usr/bin/env python
from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import generate_password_hash
from datetime import datetime, timezone

db = SQLiteWrapper()

# Check if user already exists
existing = db.get_user_by_email('tracefoundofficial@gmail.com')
if existing:
    print(f"❌ User already exists with ID: {existing['id']}")
else:
    # Create new user
    try:
        user_id = db.create_user(
            name="TraceFound Admin",  
            email="tracefoundofficial@gmail.com",
            password_hash=generate_password_hash("TraceFound@123"),
            role="admin",
            status="active"
        )
        print(f"✅ User created successfully with ID: {user_id}")
        print(f"📧 Email: tracefoundofficial@gmail.com")
        print(f"🔐 Password: TraceFound@123")
        print(f"👤 Role: admin")
    except Exception as e:
        print(f"❌ Error creating user: {e}")
        import traceback
        traceback.print_exc()
