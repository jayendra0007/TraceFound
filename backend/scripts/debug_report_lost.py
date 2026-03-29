"""Debug the 500 error on /report-lost"""
import traceback
from app import create_app

app = create_app()
app.config['TESTING'] = True
app.config['WTF_CSRF_ENABLED'] = False  # Disable CSRF for testing

with app.test_client() as c:
    # First register a test user
    c.post('/register', data={
        'full_name': 'Debug User',
        'email': 'debug@test.com',
        'password': 'debug123',
        'confirm_password': 'debug123'
    })
    
    # Login
    r = c.post('/login', data={
        'email': 'debug@test.com',
        'password': 'debug123'
    }, follow_redirects=False)
    print(f"Login: {r.status_code} -> {r.headers.get('Location','')}")
    
    # Try report-lost as user
    try:
        r = c.get('/report-lost')
        print(f"GET /report-lost as user: {r.status_code}")
        if r.status_code >= 400:
            print(r.data.decode()[:1000])
    except Exception as e:
        print(f"Exception: {e}")
        traceback.print_exc()

    # Now try as admin
    c.get('/logout')
    r = c.post('/admin/login', data={
        'email': 'admin@tracefound.com',
        'password': 'admin123'
    }, follow_redirects=False)
    print(f"\nAdmin login: {r.status_code} -> {r.headers.get('Location','')}")
    
    # Try report-lost as admin
    try:
        r = c.get('/report-lost')
        print(f"GET /report-lost as admin: {r.status_code}")
        if r.status_code >= 400:
            print(r.data.decode()[:1000])
    except Exception as e:
        print(f"Exception: {e}")
        traceback.print_exc()

# Cleanup
with app.app_context():
    from app import _get_db
    db = _get_db()
    db.execute("DELETE FROM users WHERE email = 'debug@test.com'")
    db.commit()
    print("\nCleanup done")
