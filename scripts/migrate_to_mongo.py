import sqlite3
from pymongo import MongoClient

sqlite_conn = sqlite3.connect('instance/tracefound.db')
sqlite_conn.row_factory = sqlite3.Row
cursor = sqlite_conn.cursor()

mongo_client = MongoClient('mongodb://localhost:27017/')
mongo_db = mongo_client['tracefound']

tables = ['users', 'lost_items', 'found_items', 'claim_requests', 'otp_tokens', 'activity_logs', 'app_config']

for table in tables:
    cursor.execute(f'SELECT * FROM {table}')
    rows = [dict(row) for row in cursor.fetchall()]
    if rows:
        mongo_db[table].drop()
        mongo_db[table].insert_many(rows)
        print(f'✅ {table}: {len(rows)} records migrated')
    else:
        print(f'⚠️ {table}: empty, skipped')

sqlite_conn.close()
mongo_client.close()
print('Migration complete!')
