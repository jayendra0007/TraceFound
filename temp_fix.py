import sys, os
sys.path.insert(0, os.getcwd())
from backend.sqlite_wrapper import SQLiteWrapper
from werkzeug.security import generate_password_hash

db = SQLiteWrapper()
email = 'tracefoundofficial@gmail.com'
pwd = 'TraceFound@Admin2026'

cursor = db._connection.cursor()
cursor.execute('DELETE FROM users WHERE email = ?', ('u1515819@gmail.com',))
db._connection.commit()

existing = db.get_user_by_email(email)
if existing:
    new_hash = generate_password_hash(pwd)
    cursor.execute('UPDATE users SET password_hash=?, full_name=?, status=? WHERE email=?', 
                   (new_hash, 'TraceFound Admin', 'active', email))
    db._connection.commit()

print("\n✅ ADMIN FIXED!\nEmail:", email, "\nPasswordy:", pwd)
