#!/usr/bin/env python
"""Check SQLite database status and integrity"""
import sqlite3
import os

db_path = 'instance/tracefound.db'

print('✅ DATABASE STATUS CHECK')
print('=' * 70)

# Check if file exists
if not os.path.exists(db_path):
    print(f'❌ Database file NOT found at: {db_path}')
    exit(1)

file_size = os.path.getsize(db_path)
print(f'✅ Database file exists: {db_path}')
print(f'✅ File size: {file_size:,} bytes')

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
    tables = cursor.fetchall()

    print(f'✅ Found {len(tables)} tables:\n')

    total_rows = 0
    for table in tables:
        table_name = table[0]
        cursor.execute(f'PRAGMA table_info({table_name})')
        columns = cursor.fetchall()
        cursor.execute(f'SELECT COUNT(*) FROM {table_name}')
        row_count = cursor.fetchone()[0]
        total_rows += row_count
        print(f'   📊 {table_name:<25} | Columns: {len(columns):<3} | Rows: {row_count}')

    print(f'\n✅ Database Summary:')
    print(f'   Total tables: {len(tables)}')
    print(f'   Total rows: {total_rows}')

    # Integrity check
    print(f'\n✅ Integrity Check:')
    cursor.execute('PRAGMA integrity_check')
    result = cursor.fetchone()
    if result[0] == 'ok':
        print(f'   ✅ {result[0].upper()} - Database is not corrupted')
    else:
        print(f'   ⚠️  {result[0]} - Issues detected')

    # Check for foreign key constraints
    cursor.execute('PRAGMA foreign_keys;')
    fk_status = cursor.fetchone()[0]
    print(f'   Foreign Keys: {"Enabled" if fk_status else "Disabled"}')

    conn.close()
    print(f'\n✅ Database is ready to use with SQLite GUI tools!')
    print(f'\n📝 Recommended SQLite GUI Apps:')
    print(f'   • SQLite Browser (DB Browser for SQLite) - https://sqlitebrowser.org/')
    print(f'   • DBeaver - https://dbeaver.io/')
    print(f'   • SQLiteStudio - https://sqlitestudio.pl/')

except sqlite3.Error as e:
    print(f'❌ Database Error: {e}')
    exit(1)
except Exception as e:
    print(f'❌ Unexpected Error: {e}')
    exit(1)
