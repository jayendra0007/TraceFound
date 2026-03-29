import sqlite3
conn = sqlite3.connect('instance/tracefound.db')
tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print('Tables found:', tables)
for t in tables:
    cols = conn.execute(f"PRAGMA table_info({t[0]})").fetchall()
    print(f'\nTable: {t[0]}')
    for c in cols:
        print(f'  Column: {c[1]} | Type: {c[2]}')
conn.close()
