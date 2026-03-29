"""Get actual traceback for 500 errors."""
import traceback as tb
from app import create_app

app = create_app()
app.config['TESTING'] = True
app.config['WTF_CSRF_ENABLED'] = False
app.config['PROPAGATE_EXCEPTIONS'] = True
app.config['TRAP_HTTP_EXCEPTIONS'] = True

with app.test_client() as c:
    # Login as admin
    c.post('/admin/login', data={
        'email': 'admin@tracefound.com',
        'password': 'admin123'
    })
    
    pages = ['/report-lost', '/report-found', '/admin/users', '/admin/settings',
             '/dashboard', '/browse', '/admin/dashboard', '/admin/claims',
             '/admin/lost-items', '/admin/found-items']
    
    for page in pages:
        try:
            r = c.get(page)
            print(f"OK  {page}: {r.status_code}")
        except Exception as e:
            print(f"\nFAIL {page}:")
            tb.print_exc()
            print()
