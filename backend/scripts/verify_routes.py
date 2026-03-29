"""Verify all routes work"""
from app import create_app, _get_db

app = create_app()
app.config['WTF_CSRF_ENABLED'] = False

# Cleanup first
with app.app_context():
    db = _get_db()
    db.execute("DELETE FROM users WHERE email = 'test500@t.com'")
    db.commit()

with app.test_client() as c:
    # Register
    r = c.post('/register', data={'full_name': 'Test', 'email': 'test500@t.com', 'password': 'test123', 'confirm_password': 'test123'}, follow_redirects=False)
    print(f"Register: {r.status_code} -> {r.headers.get('Location','')}")
    
    # Login as user
    r = c.post('/login', data={'email': 'test500@t.com', 'password': 'test123'}, follow_redirects=False)
    print(f"Login: {r.status_code} -> {r.headers.get('Location','')}")
    
    routes = ['/report-lost', '/report-found', '/dashboard', '/browse']
    for route in routes:
        r = c.get(route)
        status = "OK" if r.status_code == 200 else f"FAIL ({r.status_code})"
        print(f"User  {route}: {status}")

    # Logout and login as admin
    with c.session_transaction() as sess:
        sess.clear()
    r = c.post('/admin/login', data={'email': 'admin@tracefound.com', 'password': 'admin123'}, follow_redirects=False)
    print(f"\nAdmin Login: {r.status_code} -> {r.headers.get('Location','')}")
    
    admin_routes = ['/report-lost', '/report-found', '/dashboard', '/browse', 
                    '/admin/dashboard', '/admin/claims', '/admin/settings',
                    '/admin/lost-items', '/admin/found-items', '/admin/users']
    for route in admin_routes:
        r = c.get(route, follow_redirects=False)
        status = "OK" if r.status_code == 200 else f"{r.status_code} -> {r.headers.get('Location','')}"
        print(f"Admin {route}: {status}")

# Cleanup
with app.app_context():
    db = _get_db()
    db.execute("DELETE FROM users WHERE email = 'test500@t.com'")
    db.commit()
print("\nAll tests done")
