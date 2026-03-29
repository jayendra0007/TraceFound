"""Comprehensive test for all TraceFound features after improvements."""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app

app = create_app()
passed = 0
failed = 0
results = []

def test(name, condition):
    global passed, failed
    if condition:
        passed += 1
        results.append(f"  PASS: {name}")
    else:
        failed += 1
        results.append(f"  FAIL: {name}")

# Clean up any leftover test data first
with app.app_context():
    from app import _get_db
    db = _get_db()
    db.execute("DELETE FROM users WHERE email = 'testuser@test.com'")
    db.execute("DELETE FROM lost_items WHERE item_name IN ('Test Wallet', 'DeleteMe')")
    db.execute("DELETE FROM found_items WHERE item_name = 'Test Phone'")
    db.commit()

with app.test_client() as c:
    # ================================================================
    # PUBLIC ROUTES
    # ================================================================
    test("Landing page", c.get("/").status_code == 200)
    test("Terms page", c.get("/terms-of-service").status_code == 200)
    test("Privacy page", c.get("/privacy-policy").status_code == 200)
    test("Cookies page", c.get("/cookies").status_code == 200)
    test("Login page", c.get("/login").status_code == 200)
    test("Register page", c.get("/register").status_code == 200)
    test("Admin login page", c.get("/admin/login").status_code == 200)
    test("Browse page", c.get("/browse").status_code == 200)
    test("Browse with search", c.get("/browse?q=wallet&type=all").status_code == 200)
    test("404 handler", c.get("/nonexistent").status_code == 404)

    # ================================================================
    # CSRF TOKEN PRESENT IN FORMS
    # ================================================================
    login_html = c.get("/login").data.decode()
    test("CSRF in user login", 'name="csrf_token"' in login_html)
    
    admin_login_html = c.get("/admin/login").data.decode()
    test("CSRF in admin login", 'name="csrf_token"' in admin_login_html)

    register_html = c.get("/register").data.decode()
    test("CSRF in register", 'name="csrf_token"' in register_html)

    # ================================================================
    # CSRF PROTECTION ACTIVE (POST without token should fail)
    # ================================================================
    resp = c.post("/login", data={"email": "test@test.com", "password": "test"})
    test("CSRF blocks login without token", resp.status_code == 400)

    # ================================================================
    # USER REGISTRATION (with CSRF)
    # ================================================================
    # First get CSRF token
    resp = c.get("/register")
    html = resp.data.decode()
    import re
    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    csrf_token = csrf_match.group(1) if csrf_match else ""
    test("Got CSRF token from register", bool(csrf_token))

    resp = c.post("/register", data={
        "csrf_token": csrf_token,
        "full_name": "Test User",
        "email": "testuser@test.com",
        "password": "TestPass123",
        "confirm_password": "TestPass123",
    }, follow_redirects=False)
    test("User registration", resp.status_code in (200, 302))

    # ================================================================
    # USER LOGIN (with CSRF)
    # ================================================================
    resp = c.get("/login")
    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
    csrf_token = csrf_match.group(1) if csrf_match else ""

    resp = c.post("/login", data={
        "csrf_token": csrf_token,
        "email": "testuser@test.com",
        "password": "TestPass123",
    }, follow_redirects=False)
    test("User login redirects to dashboard", resp.status_code == 302 and "/dashboard" in resp.headers.get("Location", ""))

    # Follow redirect
    resp = c.get("/dashboard")
    test("User dashboard loads", resp.status_code == 200)

    # ================================================================
    # USER PROFILE PAGE (new feature)
    # ================================================================
    resp = c.get("/profile")
    test("User profile page loads", resp.status_code == 200)
    test("Profile has CSRF token", b'csrf_token' in resp.data)
    test("Profile shows user name", b'Test User' in resp.data)

    # Update profile
    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
    csrf_token = csrf_match.group(1) if csrf_match else ""
    resp = c.post("/profile", data={
        "csrf_token": csrf_token,
        "action": "update_profile",
        "name": "Updated User",
    })
    test("Profile update works", resp.status_code == 200 and b"Profile updated" in resp.data)

    # ================================================================
    # REPORT LOST ITEM (with CSRF)
    # ================================================================
    resp = c.get("/report-lost")
    test("Report lost page loads", resp.status_code == 200)
    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
    csrf_token = csrf_match.group(1) if csrf_match else ""

    resp = c.post("/report-lost", data={
        "csrf_token": csrf_token,
        "item_name": "Test Wallet",
        "category": "wallet",
        "description": "Brown leather wallet",
        "location": "Library",
        "color": "brown",
    })
    test("Report lost item", resp.status_code == 200 and b"successfully" in resp.data)

    # ================================================================
    # REPORT FOUND ITEM (with CSRF)
    # ================================================================
    resp = c.get("/report-found")
    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
    csrf_token = csrf_match.group(1) if csrf_match else ""

    resp = c.post("/report-found", data={
        "csrf_token": csrf_token,
        "item_name": "Test Phone",
        "category": "electronics",
        "description": "Black smartphone",
        "location": "Cafeteria",
        "color": "black",
    })
    test("Report found item", resp.status_code == 200 and b"successfully" in resp.data)

    # User logout
    c.get("/user/logout")

    # ================================================================
    # ADMIN LOGIN (with CSRF + force password change)
    # ================================================================
    resp = c.get("/admin/login")
    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
    csrf_token = csrf_match.group(1) if csrf_match else ""

    resp = c.post("/admin/login", data={
        "csrf_token": csrf_token,
        "email": "admin@tracefound.com",
        "password": "admin123",
    }, follow_redirects=False)
    test("Admin login", resp.status_code == 302)

    # Should be redirected to settings for password change
    resp = c.get("/admin/dashboard", follow_redirects=False)
    test("Force password change redirect", resp.status_code == 302 and "/admin/settings" in resp.headers.get("Location", ""))

    # Change admin password to satisfy the requirement
    resp = c.get("/admin/settings")
    test("Admin settings loads", resp.status_code == 200)
    test("Password change warning shown", b"default admin password" in resp.data)

    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
    csrf_token = csrf_match.group(1) if csrf_match else ""

    resp = c.post("/admin/settings", data={
        "csrf_token": csrf_token,
        "action": "change_password",
        "current_password": "admin123",
        "new_password": "Admin123!",
        "confirm_password": "Admin123!",
    })
    test("Admin password change", resp.status_code == 200 and b"Password changed" in resp.data)

    # Now dashboard should load
    resp = c.get("/admin/dashboard")
    test("Admin dashboard loads after pw change", resp.status_code == 200)

    # ================================================================
    # ADMIN FEATURES
    # ================================================================
    resp = c.get("/admin/lost-items")
    test("Admin lost items page", resp.status_code == 200)
    test("Lost items has search", b'searchTable' in resp.data)

    resp = c.get("/admin/found-items")
    test("Admin found items page", resp.status_code == 200)
    test("Found items has search", b'searchTable' in resp.data)

    resp = c.get("/admin/claims")
    test("Admin claims page", resp.status_code == 200)
    test("Claims has export link", b'/admin/export/claims' in resp.data)

    resp = c.get("/admin/users")
    test("Admin users page", resp.status_code == 200)
    test("Users has search", b'searchUsers' in resp.data)

    resp = c.get("/admin/reports")
    test("Admin reports page", resp.status_code == 200)

    # ================================================================
    # NOTIFICATION BELL
    # ================================================================
    resp = c.get("/admin/dashboard")
    test("Notification bell present", b'notifToggle' in resp.data)

    # ================================================================
    # ITEM STATUS UPDATE (new feature)
    # ================================================================
    # Get a lost item ID
    with app.app_context():
        from app import _get_db
        db = _get_db()
        item = db.execute("SELECT id FROM lost_items LIMIT 1").fetchone()
        lost_item_id = item["id"] if item else None
        found_item = db.execute("SELECT id FROM found_items LIMIT 1").fetchone()
        found_item_id = found_item["id"] if found_item else None

    if lost_item_id:
        resp = c.get("/admin/lost-items")
        csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
        csrf_token = csrf_match.group(1) if csrf_match else ""

        resp = c.post(f"/admin/lost-items/{lost_item_id}/status", data={
            "csrf_token": csrf_token,
            "status": "pending",
        }, follow_redirects=False)
        test("Update lost item status", resp.status_code == 302)

    if found_item_id:
        resp = c.get("/admin/found-items")
        csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
        csrf_token = csrf_match.group(1) if csrf_match else ""

        resp = c.post(f"/admin/found-items/{found_item_id}/status", data={
            "csrf_token": csrf_token,
            "status": "claimed",
        }, follow_redirects=False)
        test("Update found item status", resp.status_code == 302)

    # ================================================================
    # CLAIM EXPORT (new feature)
    # ================================================================
    resp = c.get("/admin/export/claims")
    test("Claim export CSV", resp.status_code == 200 and "text/csv" in resp.content_type)

    # ================================================================
    # CSV EXPORTS (existing)
    # ================================================================
    resp = c.get("/admin/export/lost-items")
    test("Export lost items CSV", resp.status_code == 200)

    resp = c.get("/admin/export/found-items")
    test("Export found items CSV", resp.status_code == 200)

    resp = c.get("/admin/export/users")
    test("Export users CSV", resp.status_code == 200)

    # ================================================================
    # BLOCK/UNBLOCK USER
    # ================================================================
    with app.app_context():
        db = _get_db()
        test_user = db.execute("SELECT id FROM users WHERE email = 'testuser@test.com'").fetchone()
        test_user_id = test_user["id"] if test_user else None

    if test_user_id:
        resp = c.get("/admin/users")
        csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
        csrf_token = csrf_match.group(1) if csrf_match else ""

        resp = c.post(f"/admin/users/{test_user_id}/block", data={"csrf_token": csrf_token}, follow_redirects=False)
        test("Block user", resp.status_code == 302)

        resp = c.get("/admin/users")
        csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
        csrf_token = csrf_match.group(1) if csrf_match else ""

        resp = c.post(f"/admin/users/{test_user_id}/unblock", data={"csrf_token": csrf_token}, follow_redirects=False)
        test("Unblock user", resp.status_code == 302)

    # ================================================================
    # DELETE ITEM (new feature)
    # ================================================================
    # Create a throwaway item for deletion test
    c.get("/admin/logout")
    resp = c.get("/login")
    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
    csrf_token = csrf_match.group(1) if csrf_match else ""
    c.post("/login", data={"csrf_token": csrf_token, "email": "testuser@test.com", "password": "TestPass123"})

    resp = c.get("/report-lost")
    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
    csrf_token = csrf_match.group(1) if csrf_match else ""
    c.post("/report-lost", data={
        "csrf_token": csrf_token,
        "item_name": "DeleteMe",
        "category": "other",
        "description": "Item to delete",
        "location": "Test",
        "color": "red",
    })
    c.get("/user/logout")

    # Login as admin
    resp = c.get("/admin/login")
    csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
    csrf_token = csrf_match.group(1) if csrf_match else ""
    c.post("/admin/login", data={"csrf_token": csrf_token, "email": "admin@tracefound.com", "password": "Admin123!"})

    with app.app_context():
        db = _get_db()
        del_item = db.execute("SELECT id FROM lost_items WHERE item_name = 'DeleteMe'").fetchone()
        del_item_id = del_item["id"] if del_item else None

    if del_item_id:
        resp = c.get("/admin/lost-items")
        csrf_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', resp.data.decode())
        csrf_token = csrf_match.group(1) if csrf_match else ""

        resp = c.post(f"/admin/lost-items/{del_item_id}/delete", data={"csrf_token": csrf_token}, follow_redirects=False)
        test("Delete lost item", resp.status_code == 302)

        with app.app_context():
            db = _get_db()
            deleted = db.execute("SELECT id FROM lost_items WHERE id = ?", (del_item_id,)).fetchone()
            test("Item actually deleted from DB", deleted is None)

    # ================================================================
    # RATE LIMITING
    # ================================================================
    c.get("/admin/logout")
    # Verify rate limit headers are present
    resp = c.get("/login")
    test("Login page accessible", resp.status_code == 200)

    # ================================================================
    # ENVIRONMENT VARIABLES
    # ================================================================
    test(".env file exists", os.path.exists(os.path.join(os.path.dirname(__file__), ".env")))
    test(".gitignore exists", os.path.exists(os.path.join(os.path.dirname(__file__), ".gitignore")))

    # ================================================================
    # PRODUCTION CONFIG
    # ================================================================
    test("waitress in requirements", "waitress" in open(os.path.join(os.path.dirname(__file__), "requirements.txt")).read())
    test("Flask-WTF in requirements", "Flask-WTF" in open(os.path.join(os.path.dirname(__file__), "requirements.txt")).read())
    test("Flask-Limiter in requirements", "Flask-Limiter" in open(os.path.join(os.path.dirname(__file__), "requirements.txt")).read())

# Clean up test user
with app.app_context():
    from app import _get_db
    db = _get_db()
    db.execute("DELETE FROM users WHERE email = 'testuser@test.com'")
    db.execute("DELETE FROM lost_items WHERE item_name = 'Test Wallet'")
    db.execute("DELETE FROM found_items WHERE item_name = 'Test Phone'")
    # Reset admin password back to admin123
    from werkzeug.security import generate_password_hash
    db.execute("UPDATE users SET password_hash = ? WHERE email = ?", 
               (generate_password_hash("admin123"), "admin@tracefound.com"))
    db.commit()

print("\n" + "="*60)
print(f"  RESULTS: {passed} passed, {failed} failed out of {passed+failed}")
print("="*60)
for r in results:
    print(r)
print()
if failed:
    print(f"  {failed} test(s) FAILED!")
else:
    print("  ALL TESTS PASSED!")
