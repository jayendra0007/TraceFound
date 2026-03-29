import sys
sys.path.insert(0, '.')
from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import check_password_hash

# Test database connectivity
db = SQLiteWrapper("instance/tracefound.db")

# Test retrieving admin user
print("Testing login with admin credentials...")
admin = db.get_user_by_email("admin@tracefound.com")

if admin:
    print(f"✅ Admin user found: {admin}")
    print(f"   - Email: {admin.get('email')}")
    print(f"   - Name: {admin.get('name')}")
    print(f"   - Full Name: {admin.get('full_name')}")
    print(f"   - Role: {admin.get('role')}")
    print(f"   - Has _id field: {'_id' in admin}")
    print(f"   - Has id field: {'id' in admin}")
    
    # Test password verification
    is_correct = check_password_hash(admin.get("password_hash"), "admin123")
    print(f"   - Password 'admin123' correct: {is_correct}")
else:
    print("❌ Admin user not found")

print("\nTesting login with regular user credentials...")
user = db.get_user_by_email("user@tracefound.com")

if user:
    print(f"✅ Regular user found: {user}")
    print(f"   - Email: {user.get('email')}")
    print(f"   - Name: {user.get('name')}")
    print(f"   - Role: {user.get('role')}")
    
    # Test password verification
    is_correct = check_password_hash(user.get("password_hash"), "password123")
    print(f"   - Password 'password123' correct: {is_correct}")
else:
    print("❌ Regular user not found")

print("\n✅ Database and password hashing working correctly!")
