"""Bug verification tests for TraceFound."""
from app import create_app

app = create_app()
print("=== BUG VERIFICATION TESTS ===\n")

with app.test_client() as c:
    # BUG 4: User login redirect
    print("--- BUG 4: User login redirect ---")
    r = c.post("/login", data={"email": "testuser@test.com", "password": "test123"}, follow_redirects=False)
    loc = r.headers.get("Location", "")
    print(f"  After login redirect to: {loc}")
    if "dashboard" not in loc:
        print("  ** BUG CONFIRMED: Redirects to index instead of dashboard!")
    else:
        print("  OK: Redirects to dashboard")
    c.get("/user/logout")

    # Registration test
    print("\n--- Registration test ---")
    r = c.post("/register", data={
        "name": "BugTestUser2",
        "email": "bugtest2@test.com",
        "password": "StrongPass123!",
        "confirm_password": "StrongPass123!"
    }, follow_redirects=False)
    print(f"  Register: {r.status_code}")
    if r.status_code == 500:
        print("  ** BUG: Registration crashes!")
    elif r.status_code == 302:
        print(f"  Redirects to: {r.headers.get('Location', '')}")
    elif r.status_code == 200:
        data = r.data.decode()
        if "already" in data.lower():
            print("  Got duplicate email error (OK)")
        elif "success" in data.lower() or "registered" in data.lower():
            print("  OK: Registration succeeded")
        else:
            print("  Page rendered (check manually)")

    # Report items test
    print("\n--- Report lost item ---")
    c.post("/login", data={"email": "testuser@test.com", "password": "test123"})
    r = c.post("/report-lost", data={
        "item_name": "BugTest Phone",
        "category": "Electronics",
        "description": "Testing for bugs",
        "location": "Test Location",
        "color": "Red"
    }, follow_redirects=False)
    print(f"  Status: {r.status_code}")
    if r.status_code == 500:
        print("  ** BUG: Lost item report crashes!")
    else:
        print("  OK")

    print("\n--- Report found item ---")
    r = c.post("/report-found", data={
        "item_name": "BugTest Wallet",
        "category": "Personal Items",
        "description": "Testing for bugs",
        "location": "Test Location",
        "color": "Brown"
    }, follow_redirects=False)
    print(f"  Status: {r.status_code}")
    if r.status_code == 500:
        print("  ** BUG: Found item report crashes!")
    else:
        print("  OK")

    # Claim item test
    print("\n--- Claim item ---")
    r = c.post("/claim-item", data={
        "claim_code": "TEST-CLM-001",
        "item_type": "lost",
        "item_id": "1",
        "verification_q1": "It is a black phone with scratches",
        "verification_q2": "Samsung Galaxy S21 model",
        "verification_q3": "It has a crack on the screen corner",
        "proof_text": "I lost it yesterday at the library entrance"
    }, follow_redirects=False)
    print(f"  Status: {r.status_code}")
    if r.status_code == 500:
        print("  ** BUG: Claim item crashes!")
    else:
        data = r.data.decode()
        if "success" in data.lower() or "submitted" in data.lower():
            print("  OK: Claim submitted")
        elif "error" in data.lower() or "not found" in data.lower():
            print("  Got validation error (expected)")
        else:
            print("  OK: Page rendered")

    c.get("/user/logout")

    # Admin settings
    print("\n--- Admin settings password change ---")
    c.post("/admin/login", data={"email": "admin@tracefound.com", "password": "admin123"})
    r = c.post("/admin/settings", data={
        "email": "admin@tracefound.com",
        "current_password": "admin123",
        "new_password": "admin123",
        "confirm_password": "admin123"
    }, follow_redirects=False)
    print(f"  Status: {r.status_code}")
    if r.status_code == 500:
        print("  ** BUG: Settings crashes!")
    else:
        print("  OK")

    # Duplicate email registration
    print("\n--- Duplicate email registration ---")
    c.get("/admin/logout")
    r = c.post("/register", data={
        "name": "Duplicate",
        "email": "testuser@test.com",
        "password": "StrongPass123!",
        "confirm_password": "StrongPass123!"
    }, follow_redirects=False)
    print(f"  Status: {r.status_code}")
    data = r.data.decode()
    if "already" in data.lower() or "registered" in data.lower():
        print("  OK: Duplicate email properly rejected")
    elif r.status_code == 500:
        print("  ** BUG: Duplicate email crashes!")
    else:
        print("  Check manually")

    # User dashboard - check template rendering
    print("\n--- User dashboard rendering ---")
    c.post("/login", data={"email": "testuser@test.com", "password": "test123"})
    r = c.get("/dashboard")
    print(f"  Status: {r.status_code}")
    if r.status_code == 500:
        print("  ** BUG: Dashboard crashes!")
    else:
        print("  OK")

    # Browse page with search
    print("\n--- Browse page with search ---")
    r = c.get("/browse?search=phone&type=all")
    print(f"  Status: {r.status_code}")
    if r.status_code == 500:
        print("  ** BUG: Browse with search crashes!")
    else:
        print("  OK")

    # Browse page with type filter
    r = c.get("/browse?type=lost")
    print(f"  Browse lost only: {r.status_code}")
    r = c.get("/browse?type=found")
    print(f"  Browse found only: {r.status_code}")

print("\n=== ALL TESTS COMPLETE ===")
