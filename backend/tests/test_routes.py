"""Full project audit for TraceFound - tests ALL routes, forms, edge cases."""
from app import create_app
from werkzeug.security import generate_password_hash
import sys

app = create_app()
PASS = 0
FAIL = 0
ISSUES = []

def check(label, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  [PASS] {label}")
    else:
        FAIL += 1
        ISSUES.append(f"{label}: {detail}")
        print(f"  [FAIL] {label} -- {detail}")

print("=" * 60)
print("  TRACEFOUND - FULL PROJECT AUDIT")
print("=" * 60)

with app.test_client() as c:
    # ── 1. PUBLIC ROUTES ──
    print("\n--- 1. PUBLIC ROUTES ---")
    for route in ["/", "/login", "/register", "/browse", "/admin/login",
                  "/cookies", "/privacy-policy", "/terms-of-service"]:
        r = c.get(route)
        check(f"GET {route}", r.status_code == 200, f"got {r.status_code}")

    # ── 2. ERROR PAGES ──
    print("\n--- 2. ERROR HANDLING ---")
    r = c.get("/nonexistent-page-xyz")
    check("404 page", r.status_code == 404, f"got {r.status_code}")

    # ── 3. AUTH PROTECTION ──
    print("\n--- 3. AUTH PROTECTION (no login) ---")
    for route in ["/dashboard", "/report-lost", "/report-found", "/claim-item"]:
        r = c.get(route)
        check(f"GET {route} redirects", r.status_code == 302, f"got {r.status_code}")
    for route in ["/admin/dashboard", "/admin/lost-items", "/admin/found-items",
                  "/admin/claims", "/admin/users", "/admin/reports", "/admin/settings"]:
        r = c.get(route)
        check(f"GET {route} redirects", r.status_code == 302, f"got {r.status_code}")

    # ── 4. USER REGISTRATION ──
    print("\n--- 4. USER REGISTRATION ---")
    r = c.post("/register", data={
        "full_name": "Audit User", "email": "audit@test.com",
        "password": "AuditPass1!", "confirm_password": "AuditPass1!"
    }, follow_redirects=False)
    check("Register new user", r.status_code == 302, f"got {r.status_code}")

    # Duplicate email
    r = c.post("/register", data={
        "full_name": "Dup User", "email": "audit@test.com",
        "password": "AuditPass1!", "confirm_password": "AuditPass1!"
    }, follow_redirects=False)
    check("Reject duplicate email", r.status_code == 200 and b"already registered" in r.data,
          f"got {r.status_code}")

    # Weak password
    r = c.post("/register", data={
        "full_name": "Weak", "email": "weak@test.com",
        "password": "short", "confirm_password": "short"
    }, follow_redirects=False)
    check("Reject weak password", r.status_code == 200 and b"Password" in r.data,
          f"got {r.status_code}")

    # Password mismatch
    r = c.post("/register", data={
        "full_name": "Mis", "email": "mis@test.com",
        "password": "AuditPass1!", "confirm_password": "Different1!"
    }, follow_redirects=False)
    check("Reject password mismatch", r.status_code == 200 and b"match" in r.data,
          f"got {r.status_code}")

    # ── 5. USER LOGIN ──
    print("\n--- 5. USER LOGIN ---")
    r = c.post("/login", data={"email": "audit@test.com", "password": "AuditPass1!"}, follow_redirects=False)
    loc = r.headers.get("Location", "")
    check("User login redirects to dashboard", r.status_code == 302 and "dashboard" in loc,
          f"got {r.status_code} -> {loc}")

    # Wrong password
    r = c.post("/login", data={"email": "audit@test.com", "password": "wrong"}, follow_redirects=False)
    check("Reject wrong password", r.status_code == 200 and b"Invalid" in r.data,
          f"got {r.status_code}")

    # Nonexistent user
    r = c.post("/login", data={"email": "nobody@test.com", "password": "x"}, follow_redirects=False)
    check("Reject unknown email", r.status_code == 200 and b"Invalid" in r.data,
          f"got {r.status_code}")

    # Login for remaining tests
    c.post("/login", data={"email": "audit@test.com", "password": "AuditPass1!"})

    # ── 6. USER PAGES (logged in) ──
    print("\n--- 6. USER PAGES (logged in) ---")
    for route in ["/dashboard", "/report-lost", "/report-found", "/browse", "/claim-item"]:
        r = c.get(route)
        check(f"GET {route}", r.status_code == 200, f"got {r.status_code}")

    # ── 7. REPORT LOST ITEM ──
    print("\n--- 7. REPORT LOST ITEM ---")
    r = c.post("/report-lost", data={
        "item_name": "Audit Laptop", "category": "electronics",
        "description": "Silver laptop lost at library", "location": "Main Library", "color": "Silver"
    }, follow_redirects=False)
    check("Report lost item", r.status_code == 200 and b"success" in r.data.lower(),
          f"got {r.status_code}")

    # Missing required field
    r = c.post("/report-lost", data={
        "item_name": "", "category": "electronics",
        "description": "Test", "location": "Library", "color": "Black"
    }, follow_redirects=False)
    check("Reject empty item name", r.status_code == 200 and b"required" in r.data.lower(),
          f"got {r.status_code}")

    # ── 8. REPORT FOUND ITEM ──
    print("\n--- 8. REPORT FOUND ITEM ---")
    r = c.post("/report-found", data={
        "item_name": "Audit Keys", "category": "keys",
        "description": "Set of keys found near cafeteria", "location": "Cafeteria", "color": "Gold"
    }, follow_redirects=False)
    check("Report found item", r.status_code == 200 and b"success" in r.data.lower(),
          f"got {r.status_code}")

    # ── 9. BROWSE & SEARCH ──
    print("\n--- 9. BROWSE & SEARCH ---")
    r = c.get("/browse")
    check("Browse all items", r.status_code == 200, f"got {r.status_code}")

    r = c.get("/browse?type=lost")
    check("Browse lost items", r.status_code == 200, f"got {r.status_code}")

    r = c.get("/browse?type=found")
    check("Browse found items", r.status_code == 200, f"got {r.status_code}")

    r = c.get("/browse?q=Laptop")
    check("Search items", r.status_code == 200, f"got {r.status_code}")

    r = c.get("/browse?q=Laptop&type=lost")
    check("Search lost items", r.status_code == 200, f"got {r.status_code}")

    r = c.get("/browse?category=electronics")
    check("Filter by category", r.status_code == 200, f"got {r.status_code}")

    r = c.get("/browse?page=1")
    check("Browse page 1", r.status_code == 200, f"got {r.status_code}")

    r = c.get("/browse?page=99")
    check("Browse empty page", r.status_code == 200, f"got {r.status_code}")

    # ── 10. CLAIM ITEM ──
    print("\n--- 10. CLAIM ITEM ---")
    r = c.post("/claim-item", data={
        "claim_code": "AUDIT-001", "item_type": "found", "item_id": "1",
        "proof_text": "This is my proof text with sufficient details for verification.",
        "verification_q1": "Detailed answer about the item appearance and markings",
        "verification_q2": "Detailed answer about when and where I lost it",
        "verification_q3": "Additional context"
    }, follow_redirects=False)
    check("Submit claim", r.status_code == 200, f"got {r.status_code}")

    # Short proof
    r = c.post("/claim-item", data={
        "claim_code": "X", "item_type": "found", "item_id": "1",
        "proof_text": "short",
        "verification_q1": "a", "verification_q2": "b"
    }, follow_redirects=False)
    check("Reject short proof", r.status_code == 200 and b"proof" in r.data.lower(),
          f"got {r.status_code}")

    # User logout
    c.get("/user/logout")

    # ── 11. ADMIN LOGIN ──
    print("\n--- 11. ADMIN LOGIN ---")
    r = c.post("/admin/login", data={"email": "admin@tracefound.com", "password": "admin123"}, follow_redirects=False)
    loc = r.headers.get("Location", "")
    check("Admin login redirects to dashboard", r.status_code == 302 and "dashboard" in loc,
          f"got {r.status_code} -> {loc}")

    # Wrong admin password
    r = c.post("/admin/login", data={"email": "admin@tracefound.com", "password": "wrong"}, follow_redirects=False)
    check("Reject wrong admin password", r.status_code == 200 and b"Invalid" in r.data,
          f"got {r.status_code}")

    # Non-admin user trying admin login
    r = c.post("/admin/login", data={"email": "audit@test.com", "password": "AuditPass1!"}, follow_redirects=False)
    check("Reject non-admin at admin login", r.status_code == 200 and b"Admin access" in r.data,
          f"got {r.status_code}")

    # Login as admin for remaining tests
    c.post("/admin/login", data={"email": "admin@tracefound.com", "password": "admin123"})

    # ── 12. ADMIN PAGES ──
    print("\n--- 12. ADMIN PAGES (logged in) ---")
    for route in ["/admin/dashboard", "/admin/lost-items", "/admin/found-items",
                  "/admin/claims", "/admin/users", "/admin/reports", "/admin/settings"]:
        r = c.get(route)
        check(f"GET {route}", r.status_code == 200, f"got {r.status_code}")

    # Admin accessing user routes
    for route in ["/report-lost", "/report-found", "/browse", "/dashboard"]:
        r = c.get(route)
        check(f"Admin GET {route}", r.status_code == 200, f"got {r.status_code}")

    # ── 13. EXPORT ──
    print("\n--- 13. EXPORT ROUTES ---")
    for d in ["lost-items", "found-items", "users"]:
        r = c.get(f"/admin/export/{d}")
        check(f"Export {d}", r.status_code == 200, f"got {r.status_code}")
        if r.status_code == 200:
            check(f"Export {d} is CSV", "text/csv" in r.content_type, f"got {r.content_type}")

    # ── 14. ADMIN ACTIONS ──
    print("\n--- 14. ADMIN ACTIONS ---")
    # Block/unblock
    from app import _get_db
    with app.app_context():
        db = _get_db()
        user = db.execute("SELECT id FROM users WHERE role='user' LIMIT 1").fetchone()
    if user:
        uid = user["id"]
        r = c.post(f"/admin/users/{uid}/block")
        check(f"Block user {uid}", r.status_code == 302, f"got {r.status_code}")
        r = c.post(f"/admin/users/{uid}/unblock")
        check(f"Unblock user {uid}", r.status_code == 302, f"got {r.status_code}")

    # Approve/reject claim
    with app.app_context():
        db = _get_db()
        claim = db.execute("SELECT id FROM claim_requests LIMIT 1").fetchone()
    if claim:
        cid = claim["id"]
        r = c.post(f"/admin/claims/{cid}/approve")
        check(f"Approve claim {cid}", r.status_code == 302, f"got {r.status_code}")
        r = c.post(f"/admin/claims/{cid}/reject")
        check(f"Reject claim {cid}", r.status_code == 302, f"got {r.status_code}")

    # ── 15. ADMIN SETTINGS / PASSWORD CHANGE ──
    print("\n--- 15. ADMIN SETTINGS ---")
    r = c.post("/admin/settings", data={
        "action": "change_password",
        "current_password": "admin123",
        "new_password": "NewAdmin1!",
        "confirm_password": "NewAdmin1!"
    })
    check("Change admin password", r.status_code == 200 and b"success" in r.data.lower(),
          f"got {r.status_code}")

    # Change it back
    r = c.post("/admin/settings", data={
        "action": "change_password",
        "current_password": "NewAdmin1!",
        "new_password": "Admin123!",
        "confirm_password": "Admin123!"
    })
    check("Change password back", r.status_code == 200 and b"success" in r.data.lower(),
          f"got {r.status_code}")

    # Wrong current password
    r = c.post("/admin/settings", data={
        "action": "change_password",
        "current_password": "totallyWrong",
        "new_password": "New123!",
        "confirm_password": "New123!"
    })
    check("Reject wrong current password", r.status_code == 200 and b"incorrect" in r.data.lower(),
          f"got {r.status_code}")

    # ── 16. LOGOUT ──
    print("\n--- 16. LOGOUT ---")
    r = c.get("/admin/logout", follow_redirects=False)
    check("Admin logout redirects", r.status_code == 302, f"got {r.status_code}")

    r = c.post("/login", data={"email": "audit@test.com", "password": "AuditPass1!"})
    r = c.get("/user/logout", follow_redirects=False)
    check("User logout redirects", r.status_code == 302, f"got {r.status_code}")

    # ── 17. XSS PROTECTION ──
    print("\n--- 17. SECURITY ---")
    c.post("/login", data={"email": "audit@test.com", "password": "AuditPass1!"})
    r = c.post("/report-lost", data={
        "item_name": '<script>alert("xss")</script>',
        "category": "electronics",
        "description": "Test", "location": "Lib", "color": "Black"
    })
    check("XSS in item_name sanitized", b'<script>' not in r.data, "raw <script> tag in response")
    c.get("/user/logout")

# ── FINAL REPORT ──
print("\n" + "=" * 60)
total = PASS + FAIL
pct = (PASS / total * 100) if total else 0
print(f"  RESULTS: {PASS}/{total} passed ({pct:.0f}%)")
if ISSUES:
    print(f"\n  FAILURES ({len(ISSUES)}):")
    for i, issue in enumerate(ISSUES, 1):
        print(f"    {i}. {issue}")
else:
    print("  ALL TESTS PASSED!")
print("=" * 60)
