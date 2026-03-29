import sqlite3
from datetime import datetime, timezone

def add_test_data():
    conn = sqlite3.connect('instance/tracefound.db')
    cur = conn.cursor()
    
    # Add lost items
    lost_items = [
        ('iPhone 13 Pro', 'Electronics', 'Black iPhone 13 Pro with cracked screen protector', 'Library Building, 2nd Floor', 'open', 2),
        ('Blue Nike Backpack', 'Bag', 'Contains laptop and textbooks', 'Main Campus Parking', 'open', 2),
        ('Silver Watch', 'Accessories', 'Casio silver watch with black strap', 'Cafeteria', 'open', 3),
        ('Red Wallet', 'Accessories', 'Leather wallet with cards inside', 'Gym Locker Room', 'open', 3),
    ]
    
    for item in lost_items:
        cur.execute("""
            INSERT INTO lost_items (item_name, category, description, location, status, reported_at, user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (*item, datetime.now(timezone.utc).isoformat()))
    
    # Add found items
    found_items = [
        ('Black Umbrella', 'Accessories', 'Black folding umbrella', 'Main Entrance', 'stored', 2),
        ('Blue Water Bottle', 'Other', 'Insulated water bottle with stickers', 'Lecture Hall C', 'stored', 3),
        ('Laptop Charger', 'Electronics', 'MacBook Pro charger', 'Computer Lab', 'stored', 2),
    ]
    
    for item in found_items:
        cur.execute("""
            INSERT INTO found_items (item_name, category, description, location, status, reported_at, user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (*item, datetime.now(timezone.utc).isoformat()))
    
    # Add claim requests
    claims = [
        ('CLM001', 'lost', 1, 'John Doe', 'pending', None, None, 2),
        ('CLM002', 'found', 1, 'Jane Smith', 'pending', None, None, 3),
    ]
    
    for claim in claims:
        cur.execute("""
            INSERT INTO claim_requests (claim_code, item_type, item_id, claimant_name, status, risk_level, assigned_to, submitted_at, reviewed_at, user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (*claim, datetime.now(timezone.utc).isoformat(), None))
    
    conn.commit()
    
    # Verify
    lost_count = cur.execute("SELECT COUNT(*) FROM lost_items").fetchone()[0]
    found_count = cur.execute("SELECT COUNT(*) FROM found_items").fetchone()[0]
    claim_count = cur.execute("SELECT COUNT(*) FROM claim_requests").fetchone()[0]
    
    print(f"✅ Test data added successfully!")
    print(f"   Lost Items: {lost_count}")
    print(f"   Found Items: {found_count}")
    print(f"   Claims: {claim_count}")
    
    conn.close()

if __name__ == "__main__":
    add_test_data()
