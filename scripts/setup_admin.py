#!/usr/bin/env python
"""
Create Admin User Script
Sets up admin account with tracefoundofficial@gmail.com
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import generate_password_hash
from datetime import datetime as dt, timezone

# Initialize database
db = SQLiteWrapper()

# Admin credentials
admin_email = "tracefoundofficial@gmail.com"
admin_password = "TraceFound@Admin2026"  # Strong password for admin
admin_name = "TraceFound Admin"

def create_admin_user():
    """Create or update admin user"""
    try:
        # Check if admin already exists
        existing_admin = db.get_user_by_email(admin_email)
        
        if existing_admin:
            print(f"✓ Admin user already exists: {admin_email}")
            print(f"  ID: {existing_admin.get('id')}")
            print(f"  Name: {existing_admin.get('name', 'N/A')}")
            print(f"  Role: {existing_admin.get('role')}")
            return existing_admin
        
        # Create new admin user
        print(f"Creating admin user: {admin_email}")
        
        password_hash = generate_password_hash(admin_password)
        
        result = db.create_user(
            email=admin_email,
            password_hash=password_hash,
            name=admin_name,
            role="admin",
            status="active",
            is_blocked=False
        )
        
        print(f"\n✅ ADMIN ACCOUNT CREATED SUCCESSFULLY!")
        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print(f"Email:    {admin_email}")
        print(f"Password: {admin_password}")
        print(f"Role:     ADMIN")
        print(f"Status:   ACTIVE")
        print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        
        return result
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        import traceback
        traceback.print_exc()
        return None

def verify_admin():
    """Verify admin user in database"""
    try:
        admin = db.get_user_by_email(admin_email)
        if admin:
            print(f"\n✓ Admin user verified in database:")
            print(f"  Email: {admin.get('email')}")
            print(f"  Name: {admin.get('name')}")
            print(f"  Role: {admin.get('role')}")
            print(f"  Status: {admin.get('status')}")
            print(f"  Created: {admin.get('created_at')}")
            return True
        return False
    except Exception as e:
        print(f"❌ Error verifying admin: {e}")
        return False

if __name__ == "__main__":
    print("╔════════════════════════════════════════════════╗")
    print("║   TraceFound Admin Account Setup               ║")
    print("╚════════════════════════════════════════════════╝\n")
    
    # Create admin
    create_admin_user()
    
    # Verify
    print("\n" + "="*50)
    print("VERIFYING ADMIN ACCOUNT...")
    print("="*50)
    verify_admin()
    
    print("\n" + "="*50)
    print("ADMIN SETUP COMPLETE!")
    print("="*50)
    print("\n🔗 Next Steps:")
    print("1. Go to: http://127.0.0.1:5000/admin/login")
    print(f"2. Email: {admin_email}")
    print(f"3. Password: {admin_password}")
    print("4. Click Login")
    print("5. Go to: http://127.0.0.1:5000/database")
    print("\n✅ You will see LIVE DATABASE DASHBOARD with all tables!")
