import sys
sys.path.insert(0, '.')
from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import generate_password_hash
from datetime import datetime, timezone

def utc_now():
    return datetime.now(timezone.utc).isoformat()

# Initialize database
db = SQLiteWrapper("instance/tracefound.db")

# Create test users
test_users = [
    {
        "email": "admin@tracefound.com",
        "name": "System Admin",
        "password_hash": generate_password_hash("admin123"),
        "role": "admin",
        "status": "active",
        "created_at": utc_now()
    },
    {
        "email": "user@tracefound.com",
        "name": "Test User",
        "password_hash": generate_password_hash("password123"),
        "role": "user",
        "status": "active",
        "created_at": utc_now()
    },
    {
        "email": "bytebrilli@awc.com",
        "name": "Brilli User",
        "password_hash": generate_password_hash("password123"),
        "role": "user",
        "status": "active",
        "created_at": utc_now()
    }
]

for user in test_users:
    user_id = db.create_user(user)
    if user_id:
        print(f"✅ Created user: {user['email']} (ID: {user_id})")
    else:
        print(f"❌ Failed to create user: {user['email']}")

# Verify
cursor = db._connection.cursor()
cursor.execute("SELECT id, email, role FROM users")
rows = cursor.fetchall()
print(f"\n📊 Total users in database: {len(rows)}")
for row in rows:
    print(f"   - {row[1]} (ID: {row[0]}, Role: {row[2]})")
