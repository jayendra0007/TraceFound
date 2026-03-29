from app import create_app, _get_db, _ensure_admin_seed
from werkzeug.security import check_password_hash, generate_password_hash

app = create_app()
ctx = app.app_context()
ctx.push()

db = _get_db()

# Check current admin
admin = db.execute(
    'SELECT id, email, password_hash, role FROM users WHERE role = "admin" LIMIT 1'
).fetchone()

if admin:
    print(f"Current Admin ID: {admin[0]}")
    print(f"Email: {admin[1]}")
    print(f"Role: {admin[3]}")
    print(f"Password hash: {admin[2][:50]}...")
    
    # Test passwords
    passwords_to_test = ["admin123", "admin", "password", "test123"]
    for test_pass in passwords_to_test:
        is_valid = check_password_hash(admin[2], test_pass)
        print(f"  Password '{test_pass}': {is_valid}")
    
    # Reset admin password
    print("\nResetting admin password to 'admin123'")
    new_hash = generate_password_hash("admin123")
    db.execute(
        'UPDATE users SET password_hash = ? WHERE role = "admin"',
        (new_hash,)
    )
    db.commit()
    
    # Verify
    admin = db.execute(
        'SELECT password_hash FROM users WHERE role = "admin" LIMIT 1'
    ).fetchone()
    is_valid = check_password_hash(admin[0], "admin123")
    print(f"After reset, password 'admin123' is valid: {is_valid}")
else:
    print("No admin user found, seeding...")
    _ensure_admin_seed(db)
    print("Admin seeded successfully")

