import sqlite3
conn = sqlite3.connect('instance/tracefound.db')
tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
for t in tables:
    print('\n---', t[0])
    cols = conn.execute("PRAGMA table_info(" + t[0] + ")").fetchall()
    for c in cols:
        print(' ', c[1], c[2])
conn.close()