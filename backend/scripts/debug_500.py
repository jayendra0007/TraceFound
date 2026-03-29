from app import create_app
import re, traceback

app = create_app()
app.config['TESTING'] = True
app.config['PROPAGATE_EXCEPTIONS'] = True

with app.test_client() as c:
    # Login as admin
    r = c.get('/admin/login')
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', r.data.decode())
    csrf = m.group(1) if m else ''
    c.post('/admin/login', data={'csrf_token': csrf, 'email': 'admin@tracefound.com', 'password': 'admin123'})

    # Try report-lost
    try:
        r = c.get('/report-lost')
        print('Status:', r.status_code)
        if r.status_code >= 400:
            print(r.data.decode()[:3000])
    except Exception as e:
        traceback.print_exc()

    # Also try as regular user
    c.get('/admin/logout')
    r = c.get('/login')
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', r.data.decode())
    csrf = m.group(1) if m else ''
    # Register test user
    r = c.get('/register')
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', r.data.decode())
    csrf = m.group(1) if m else ''
    c.post('/register', data={'csrf_token': csrf, 'full_name': 'DebugUser', 'email': 'debug@test.com', 'password': 'Test1234', 'confirm_password': 'Test1234'})
    
    r = c.get('/login')
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', r.data.decode())
    csrf = m.group(1) if m else ''
    c.post('/login', data={'csrf_token': csrf, 'email': 'debug@test.com', 'password': 'Test1234'})

    try:
        r = c.get('/report-lost')
        print('User Status:', r.status_code)
        if r.status_code >= 400:
            print(r.data.decode()[:3000])
    except Exception as e:
        traceback.print_exc()

# Cleanup
with app.app_context():
    from app import _get_db
    db = _get_db()
    db.execute("DELETE FROM users WHERE email = 'debug@test.com'")
    db.commit()
