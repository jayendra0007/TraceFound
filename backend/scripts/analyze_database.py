import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "instance", "tracefound.db")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()

print("=" * 80)
print("DATABASE SCHEMA ANALYSIS")
print("=" * 80)

for table in tables:
    table_name = table[0]
    print(f"\n📋 Table: {table_name}")
    print("-" * 80)
    
    # Get table schema
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = cursor.fetchall()
    
    for col in columns:
        col_id, name, dtype, notnull, default, pk = col
        pk_mark = " [PRIMARY KEY]" if pk else ""
        notnull_mark = " NOT NULL" if notnull else ""
        default_mark = f" DEFAULT {default}" if default else ""
        print(f"  - {name}: {dtype}{pk_mark}{notnull_mark}{default_mark}")
    
    # Get row count
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cursor.fetchone()[0]
    print(f"  Total rows: {count}")

# Check for missing columns in claim_requests
print("\n" + "=" * 80)
print("MISSING COLUMNS ANALYSIS")
print("=" * 80)

cursor.execute("PRAGMA table_info(claim_requests)")
claim_columns = {row[1] for row in cursor.fetchall()}

required_columns = {
    'id', 'claim_code', 'item_type', 'item_id', 'claimant_name', 
    'status', 'risk_level', 'assigned_to', 'submitted_at', 
    'reviewed_at', 'user_id', 'verification_answers', 'proof_text', 'proof_image'
}

missing = required_columns - claim_columns
if missing:
    print(f"❌ Missing columns in claim_requests: {missing}")
else:
    print("✅ All required columns present in claim_requests")

# Check for foreign key constraints
print("\n" + "=" * 80)
print("FOREIGN KEY CONSTRAINTS")
print("=" * 80)

for table in tables:
    table_name = table[0]
    cursor.execute(f"PRAGMA foreign_key_list({table_name})")
    fks = cursor.fetchall()
    if fks:
        print(f"\n{table_name}:")
        for fk in fks:
            print(f"  - {fk}")
    else:
        print(f"\n{table_name}: No foreign keys defined")

conn.close()

print("\n" + "=" * 80)
print("ANALYSIS COMPLETE")
print("=" * 80)
