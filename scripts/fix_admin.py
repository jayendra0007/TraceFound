#!/usr/bin/env python
"""Fix Admin Account - Set correct admin email"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import generate_password_hash

db = SQLiteWrapper()

admin_email = 'tracefoundofficial@gmail.com'
admin_password = 'TraceFound@Admin2026'

print("\n" + "="*70)
print("FIXING ADMIN ACCOUNT")
print("="*70)

# Show current admins
cursor = db._connection.cursor()
cursor.execute('SELECT id, email, role, name FROM users WHERE role = "admin" ORDER BY id')
admins = cursor.fetchall()

print("\nCurrent Admin Users in Database:")
for admin in admins:
    print(f"  ID: {admin[0]} | Email: {admin[1]}")

# Delete wrong admin if exists
print("\n1. Removing incorrect admin email (u1515819@gmail.com)...")
cursor.execute('DELETE FROM users WHERE email = ?', ('u1515819@gmail.com',))
db._connection.commit()
print("   ✓ Removed")

# Setup correct admin
print(f"\n2. Setting up correct admin email ({admin_email})...")

existing = db.get_user_by_email(admin_email)
if existing:
    print(f"   ✓ Admin exists, updating password...")
    new_hash = generate_password_hash(admin_password)
    cursor.execute('UPDATE users SET password_hash = ?, name = ?, status = "active" WHERE email = ?', 
                   (new_hash, 'TraceFound Admin', admin_email))
    db._connection.commit()
else:
    print(f"   ✓ Creating new admin account...")
    db.create_user(
        email=admin_email,
        password_hash=generate_password_hash(admin_password),
        name='TraceFound Admin',
        role='admin',
        status='active',
        is_blocked=False
    )

# Verify
print("\n3. Verifying setup...")
admin = db.get_user_by_email(admin_email)
if admin:
    print(f"   ✓ Admin verified!")
    print(f"\n" + "="*70)
    print("✅ ADMIN ACCOUNT FIXED AND READY!")
    print("="*70)
    print(f"\nLOGIN CREDENTIALS:")
    print(f"─────────────────────────────────────────")
    print(f"Email:    {admin_email}")
    print(f"Password: {admin_password}")
    print(f"Status:   ACTIVE ✓")
    print(f"─────────────────────────────────────────")
    print(f"\nNEXT STEPS:")
    print(f"1. Go to: http://127.0.0.1:5000/admin/login")
    print(f"2. Enter email: {admin_email}")
    print(f"3. Enter password: {admin_password}")
    print(f"4. Click Sign In")
    print(f"5. You'll see: Database Dashboard")
    print("="*70 + "\n")
else:
    print("   ❌ Error verifying admin")
