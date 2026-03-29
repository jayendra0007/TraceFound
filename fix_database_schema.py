#!/usr/bin/env python3
"""
Fix missing columns in SQLite database
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from backend.sqlite_wrapper import SQLiteWrapper

def fix_missing_columns():
    """Add missing columns to users table if they don't exist"""
    db = SQLiteWrapper()
    print("\n" + "="*70)
    print("DATABASE SCHEMA FIX - Missing Columns")
    print("="*70)
    
    # Check current columns
    print("\n[1] Checking current users table columns...")
    cursor = db._connection.cursor()
    result = cursor.execute('PRAGMA table_info(users)').fetchall()
    columns = [row[1] for row in result]
    
    print("Current columns:")
    for col in columns:
        print(f"  - {col}")
    
    # Define required columns and their definitions
    required_columns = {
        'last_password_change': 'TEXT',
        'full_name': 'TEXT',
        'phone': 'TEXT',
        'phone_verified': 'INTEGER DEFAULT 0',
        'address': 'TEXT',
        'city': 'TEXT',
        'state': 'TEXT',
        'zip_code': 'TEXT',
        'country': 'TEXT',
        'profile_image': 'TEXT',
        'bio': 'TEXT',
        'department': 'TEXT',
        'student_id': 'TEXT',
        'account_type': 'TEXT',
        'is_phone_verified': 'INTEGER DEFAULT 0',
        'notification_preferences': 'TEXT',
        'preferences': 'TEXT',
    }
    
    # Add missing columns
    print("\n[2] Adding missing columns...")
    added = False
    for col_name, col_type in required_columns.items():
        if col_name not in columns:
            print(f"  Adding: {col_name} ({col_type})")
            try:
                cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}")
                db._connection.commit()
                added = True
            except Exception as e:
                db._connection.rollback()
                # Column might already exist or error
                print(f"    -> Error: {e}")
    
    if added:
        print("\n[3] Verifying columns were added...")
        result = cursor.execute('PRAGMA table_info(users)').fetchall()
        columns = [row[1] for row in result]
        print("Updated columns:")
        for col in columns:
            print(f"  - {col}")
        print("\n✓ Successfully added missing columns!")
    else:
        print("\n  All required columns already exist")
    
    print("\n" + "="*70)
    user_count_result = cursor.execute('SELECT COUNT(*) FROM users').fetchone()
    user_count = user_count_result[0] if user_count_result else 0
    print(f"Users in database: {user_count}")
    print("="*70 + "\n")

if __name__ == "__main__":
    try:
        fix_missing_columns()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
