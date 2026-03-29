"""
Verify MongoDB-like database schema
"""
import sqlite3

db_path = 'instance/tracefound.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("="*70)
print("USERS TABLE - MONGODB-LIKE SCHEMA")
print("="*70)

cursor.execute("PRAGMA table_info(users)")
columns = cursor.fetchall()

categories = {
    'Authentication': ['username', 'email', 'password_hash'],
    'Personal Info': ['name', 'full_name', 'phone', 'phone_verified'],
    'Address': ['address', 'city', 'state', 'zip_code', 'country'],
    'Profile': ['profile_image', 'bio', 'department', 'student_id'],
    'Account Management': ['role', 'status', 'account_type'],
    'Security': ['failed_login_attempts', 'locked_until', 'last_password_change',
                 'is_email_verified', 'is_phone_verified', 'is_blocked'],
    'Activity Tracking': ['last_login', 'last_seen'],
    'User Preferences': ['notification_preferences', 'preferences'],
    'Timestamps': ['created_at', 'updated_at', 'deleted_at']
}

col_names = {col[1] for col in columns}

for category, field_list in categories.items():
    print(f"\n{category}:")
    for field in field_list:
        if field in col_names:
            for col in columns:
                if col[1] == field:
                    print(f"  ✓ {field:35} ({col[2]})")
                    break

print("\n" + "="*70)
print("SAMPLE DATA")
print("="*70)

cursor.execute("SELECT username, email, full_name, phone, role, status FROM users LIMIT 1")
user = cursor.fetchone()
if user:
    print(f"\nSample User Record:")
    print(f"  Username:    {user[0]}")
    print(f"  Email:       {user[1]}")
    print(f"  Full Name:   {user[2]}")
    print(f"  Phone:       {user[3]}")
    print(f"  Role:        {user[4]}")
    print(f"  Status:      {user[5]}")

print("\n" + "="*70)
print("TOTAL COLUMNS: " + str(len(columns)))
print("="*70)

# Count records
cursor.execute("SELECT COUNT(*) FROM users")
user_count = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM lost_items")
lost_count = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM found_items")
found_count = cursor.fetchone()[0]

print(f"\nDatabase Status:")
print(f"  Users:        {user_count}")
print(f"  Lost Items:   {lost_count}")
print(f"  Found Items:  {found_count}")
print(f"  Total Records: {user_count + lost_count + found_count}")

conn.close()
