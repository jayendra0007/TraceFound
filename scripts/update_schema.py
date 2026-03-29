"""
Update database schema with MongoDB-like fields and reseed data
"""
import sqlite3
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash

db_path = 'instance/tracefound.db'

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("Updating users table schema...")

# Get existing user data
cursor.execute("SELECT * FROM users")
existing_users = cursor.fetchall()
user_data = []
for user in existing_users:
    user_data.append({
        'id': user[0],
        'name': user[1],
        'email': user[2],
        'password_hash': user[3],
        'role': user[4],
        'status': user[5]
    })

# Drop and recreate users table with extended schema
cursor.execute("DROP TABLE IF EXISTS users")

cursor.execute("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        name TEXT NOT NULL,
        full_name TEXT,
        phone TEXT,
        phone_verified INTEGER DEFAULT 0,
        address TEXT,
        city TEXT,
        state TEXT,
        zip_code TEXT,
        country TEXT DEFAULT 'USA',
        profile_image TEXT,
        bio TEXT,
        department TEXT,
        student_id TEXT,
        role TEXT DEFAULT 'user' CHECK(role IN ('user', 'admin', 'moderator')),
        status TEXT DEFAULT 'active' CHECK(status IN ('pending', 'active', 'suspended', 'inactive')),
        account_type TEXT DEFAULT 'regular' CHECK(account_type IN ('regular', 'verified', 'premium')),
        failed_login_attempts INTEGER DEFAULT 0,
        locked_until TEXT,
        last_password_change TEXT,
        last_login TEXT,
        last_seen TEXT,
        is_email_verified INTEGER DEFAULT 0,
        is_phone_verified INTEGER DEFAULT 0,
        is_blocked INTEGER DEFAULT 0,
        notification_preferences TEXT,
        preferences TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT,
        deleted_at TEXT
    )
""")
print("  ✓ Users table recreated with extended schema")

# Reseed user data
now = datetime.now(timezone.utc).isoformat()
users_data = [
    ("admin_user", "Admin User", "admin@tracefound.com", "Admin User", "+1-555-0100", "admin", "active"),
    ("john_doe", "John Doe", "john@example.com", "John Doe", "+1-555-0101", "user", "active"),
    ("jane_smith", "Jane Smith", "jane@example.com", "Jane Smith", "+1-555-0102", "user", "active"),
    ("bob_johnson", "Bob Johnson", "bob@example.com", "Bob Johnson", "+1-555-0103", "user", "active"),
]

for username, name, email, full_name, phone, role, status in users_data:
    password_hash = generate_password_hash("Test@12345")
    cursor.execute("""
        INSERT INTO users (username, name, full_name, email, password_hash, phone, 
                          role, status, is_email_verified, is_phone_verified, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (username, name, full_name, email, password_hash, phone, 
          role, status, 1, 1, now))
    print(f"  ✓ User: {email}")

conn.commit()

# Verify schema
print("\n✅ Enhanced users table schema:")
cursor.execute("PRAGMA table_info(users)")
for col in cursor.fetchall():
    print(f"  - {col[1]:30} {col[2]}")

print("\n" + "="*60)
print("✅ DATABASE SCHEMA UPDATED WITH MONGODB-LIKE FIELDS")
print("="*60)
print("\nNew User Fields Added:")
print("  - username (unique)")
print("  - full_name")
print("  - phone + phone_verified")
print("  - address, city, state, zip_code, country")
print("  - profile_image, bio")
print("  - department, student_id")
print("  - account_type (regular/verified/premium)")
print("  - last_login, deleted_at")
print("  - notification_preferences, preferences (JSON)")
print("="*60)

conn.close()
