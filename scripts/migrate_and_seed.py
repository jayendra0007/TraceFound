"""
Migrate database to correct schema and seed with test data
"""
import sqlite3
import os
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash

db_path = 'instance/tracefound.db'

# Backup old database
if os.path.exists(db_path):
    import shutil
    backup_path = db_path + '.backup'
    if os.path.exists(backup_path):
        os.remove(backup_path)
    shutil.copy(db_path, backup_path)
    print(f"✓ Backed up database to {backup_path}")
    
    # Try to close connection
    try:
        os.remove(db_path)
        print("✓ Deleted old database")
    except:
        print("⚠ Could not delete database (may be locked)")

# Create fresh database with correct schema
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("Creating tables...")

# Users table - CORRECTED SCHEMA
cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'user' CHECK(role IN ('user', 'admin')),
        status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'active', 'suspended')),
        failed_login_attempts INTEGER DEFAULT 0,
        locked_until TEXT,
        last_password_change TEXT,
        last_seen TEXT,
        is_email_verified INTEGER DEFAULT 0,
        is_blocked INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT
    )
""")
print("  ✓ Users table created")

# Lost items table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS lost_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_name TEXT NOT NULL,
        category TEXT,
        description TEXT,
        location TEXT,
        status TEXT DEFAULT 'open',
        user_id INTEGER,
        image_path TEXT,
        reported_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
""")
print("  ✓ Lost items table created")

# Found items table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS found_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_name TEXT NOT NULL,
        category TEXT,
        description TEXT,
        location TEXT,
        status TEXT DEFAULT 'available',
        user_id INTEGER,
        image_path TEXT,
        reported_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
""")
print("  ✓ Found items table created")

# Claim requests table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS claim_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        claim_code TEXT UNIQUE,
        item_type TEXT,
        item_id INTEGER,
        user_id INTEGER,
        claimant_name TEXT,
        claimant_email TEXT,
        claimant_phone TEXT,
        status TEXT DEFAULT 'pending',
        risk_level TEXT,
        ai_image_detected INTEGER DEFAULT 0,
        assigned_to TEXT,
        notes TEXT,
        submitted_at TEXT,
        reviewed_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
""")
print("  ✓ Claim requests table created")

# Activity logs table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS activity_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        actor TEXT,
        action TEXT,
        entity_type TEXT,
        entity_id INTEGER,
        details TEXT,
        created_at TEXT NOT NULL
    )
""")
print("  ✓ Activity logs table created")

# OTP tokens table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS otp_tokens (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        token TEXT,
        expires_at TEXT,
        used INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
""")
print("  ✓ OTP tokens table created")

# App config table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS app_config (
        key TEXT PRIMARY KEY,
        value TEXT,
        created_at TEXT,
        updated_at TEXT
    )
""")
print("  ✓ App config table created")

conn.commit()

# Now seed test data
print("\nSeeding test data...")

users_data = [
    ("Admin User", "admin@tracefound.com", "admin", "active"),
    ("John Doe", "john@example.com", "user", "active"),
    ("Jane Smith", "jane@example.com", "user", "active"),
    ("Bob Johnson", "bob@example.com", "user", "active"),
]

user_ids = {}
now = datetime.now(timezone.utc).isoformat()

for name, email, role, status in users_data:
    password_hash = generate_password_hash("Test@12345")
    cursor.execute("""
        INSERT INTO users (name, email, password_hash, role, status, is_email_verified, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (name, email, password_hash, role, status, 1, now))
    user_id = cursor.lastrowid
    user_ids[email] = user_id
    print(f"  ✓ Created user: {email}")

# Lost items
lost_items = [
    ("iPhone 14 Pro", "electronics", "Black iPhone 14 Pro with gold accents", "Library, 2nd Floor", user_ids["john@example.com"]),
    ("Blue Nike Backpack", "accessories", "Navy blue Nike backpack with laptop compartment", "Main Campus Parking", user_ids["jane@example.com"]),
    ("Silver Casio Watch", "accessories", "Silver digital watch with black strap", "University Cafeteria", user_ids["bob@example.com"]),
    ("Red Leather Wallet", "accessories", "Red leather bifold wallet with cards", "Gym Locker Room", user_ids["john@example.com"]),
    ("MacBook Pro 16", "electronics", "Space gray MacBook Pro 16 inch", "Computer Lab Building", user_ids["jane@example.com"]),
]

for item_name, category, description, location, user_id in lost_items:
    cursor.execute("""
        INSERT INTO lost_items (item_name, category, description, location, status, user_id, reported_at, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (item_name, category, description, location, "open", user_id, now, now))
    print(f"  ✓ Created lost item: {item_name}")

# Found items
found_items = [
    ("Black Umbrella", "accessories", "Black folding umbrella", "Main Entrance", user_ids["bob@example.com"]),
    ("Blue Water Bottle", "accessories", "Insulated water bottle with stickers", "Lecture Hall C", user_ids["john@example.com"]),
    ("MacBook Charger", "electronics", "White 97W MacBook charger", "Computer Lab Room 305", user_ids["jane@example.com"]),
    ("Samsung Earbuds", "electronics", "White Samsung Galaxy Buds with case", "Dormitory Common Room", user_ids["bob@example.com"]),
    ("Keys with Keychain", "keys", "Set of 5 keys with red plastic keychain", "Library Front Desk", user_ids["admin@tracefound.com"]),
]

for item_name, category, description, location, user_id in found_items:
    cursor.execute("""
        INSERT INTO found_items (item_name, category, description, location, status, user_id, reported_at, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (item_name, category, description, location, "available", user_id, now, now))
    print(f"  ✓ Created found item: {item_name}")

conn.commit()
conn.close()

print("\n✅ Database migration and seeding complete!")
print(f"Users: {len(user_ids)}")
print(f"Lost items: {len(lost_items)}")
print(f"Found items: {len(found_items)}")
