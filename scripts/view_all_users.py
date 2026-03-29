#!/usr/bin/env python
"""Display all users from TraceFound database"""
import sqlite3
from datetime import datetime

db_path = 'instance/tracefound.db'

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get all users
    cursor.execute("SELECT id, email, username, full_name, phone, role, status, created_at FROM users ORDER BY id")
    users = cursor.fetchall()
    
    print("\n" + "="*100)
    print("👥 TRACEFOUND USER DATABASE - ALL USERS")
    print("="*100 + "\n")
    
    if not users:
        print("❌ No users found in database\n")
    else:
        print(f"✅ Found {len(users)} users:\n")
        
        # Column headers
        print(f"{'ID':<4} | {'Email':<30} | {'Username':<15} | {'Full Name':<20} | {'Role':<8} | {'Status':<10}")
        print("-" * 100)
        
        for user in users:
            user_id, email, username, full_name, phone, role, status, created_at = user
            username = username or "N/A"
            full_name = full_name or "N/A"
            role = role or "N/A"
            status = status or "N/A"
            print(f"{user_id:<4} | {email:<30} | {username:<15} | {full_name:<20} | {role:<8} | {status:<10}")
        
        print("\n" + "-" * 100)
        print("\n📋 DETAILED USER INFORMATION:\n")
        
        for idx, user in enumerate(users, 1):
            user_id, email, username, full_name, phone, role, status, created_at = user
            print(f"User #{idx}")
            print(f"  ID:        {user_id}")
            print(f"  Email:     {email}")
            print(f"  Username:  {username}")
            print(f"  Full Name: {full_name}")
            print(f"  Phone:     {phone}")
            print(f"  Role:      {role}")
            print(f"  Status:    {status}")
            print(f"  Created:   {created_at}")
            print()
    
    # Also show activity logs
    print("="*100)
    print("📝 ACTIVITY LOGS - LAST 5 ACTIVITIES")
    print("="*100 + "\n")
    
    cursor.execute("SELECT action, entity_type, details, created_at FROM activity_logs ORDER BY created_at DESC LIMIT 5")
    activities = cursor.fetchall()
    
    if activities:
        print(f"{'Action':<15} | {'Entity Type':<15} | {'Details':<40} | {'Timestamp':<20}")
        print("-" * 100)
        for action, entity_type, details, created_at in activities:
            print(f"{action:<15} | {entity_type:<15} | {str(details):<40} | {created_at:<20}")
    else:
        print("No activity logs found")
    
    print("\n" + "="*100 + "\n")
    
    conn.close()

except sqlite3.Error as e:
    print(f"❌ Database Error: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
