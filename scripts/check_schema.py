import sqlite3

conn = sqlite3.connect('instance/tracefound.db')
cursor = conn.cursor()

print("Users table schema:")
cursor.execute("PRAGMA table_info(users)")
for col in cursor.fetchall():
    print(f"  {col[1]:25} {col[2]}")

print("\nAll tables:")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
for table in cursor.fetchall():
    print(f"  - {table[0]}")

conn.close()
