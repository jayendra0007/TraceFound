"""Get actual traceback with CSRF enabled (matching real browser behavior)."""
import re, traceback as tb
from app import create_app

app = create_app()
app.config['TESTING'] = True
# Keep CSRF enabled to match real browser behavior
app.config['PROPAGATE_EXCEPTIONS'] = True

with app.test_client() as c:
    # Get CSRF token from admin login page
    r = c.get('/admin/login')
    html = r.data.decode()
    m = re.search(r'value="([^"]+)"[^>]*name="csrf_token"', html)
    if not m:
        m = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    if not m:
        # Try searching for any hidden input with a long value
        m = re.search(r'<input[^>]*type="hidden"[^>]*name="csrf_token"[^>]*value="([^"]+)"', html)
    if not m:
        # Search more broadly
        for line in html.split('\n'):
            if 'csrf' in line.lower():
                print(f"CSRF line found: {line.strip()}")
    
    csrf = m.group(1) if m else ""
    print(f"CSRF token: {csrf[:30]}..." if csrf else "NO CSRF TOKEN FOUND")
    
    # Login as admin
    r = c.post('/admin/login', data={
        'csrf_token': csrf,
        'email': 'admin@tracefound.com',
        'password': 'admin123'
    }, follow_redirects=False)
    print(f"Admin login: {r.status_code} -> {r.headers.get('Location','')}")
    
    # Check session
    with c.session_transaction() as sess:
        print(f"Session: user_id={sess.get('user_id')}, role={sess.get('user_role')}, force_pw={sess.get('force_password_change')}")
    
    # Test each page
    pages = ['/report-lost', '/report-found', '/admin/users', '/admin/settings',
             '/admin/dashboard', '/dashboard', '/browse']
    
    for page in pages:
        try:
            r = c.get(page, follow_redirects=False)
            loc = r.headers.get('Location', '')
            if r.status_code == 500:
                print(f"500 {page}: {r.data.decode()[:300]}")
            else:
                print(f"OK  {page}: {r.status_code} {loc}")
        except Exception as e:
            print(f"\nEXCEPTION on {page}:")
            tb.print_exc()
            print()
