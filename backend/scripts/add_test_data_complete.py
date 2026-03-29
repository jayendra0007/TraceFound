"""
Generate test data for TraceFound - creates users, lost items, found items, and claim requests
"""
import sqlite3
import random
import string
from datetime import datetime, timezone, timedelta
from werkzeug.security import generate_password_hash

DB_PATH = "instance/tracefound.db"

def _utc_now():
    return datetime.now(timezone.utc).isoformat()

def _generate_claim_code():
    """Generate a unique claim code like CL-88291"""
    return "CL-" + ''.join(random.choices(string.digits, k=5))

def add_test_data():
    """Add comprehensive test data to the database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        print("Adding test data...")
        
        # Add test users
        test_users = [
            ("Alice Johnson", "alice@example.com", "user", _utc_now()),
            ("Bob Smith", "bob@example.com", "user", _utc_now()),
            ("Carol White", "carol@example.com", "user", _utc_now()),
            ("David Brown", "david@example.com", "user", _utc_now()),
        ]
        
        for name, email, role, created_at in test_users:
            cursor.execute(
                """INSERT INTO users (name, email, password_hash, role, status, created_at)
                   VALUES (?, ?, ?, ?, 'active', ?)""",
                (name, email, generate_password_hash("password123"), role, created_at)
            )
        print("✓ Added 4 test users")
        
        # Add test lost items
        lost_items = [
            ("Silver Laptop", "Electronics", "Dell XPS 13, last seen at coffee shop", "Coffee Shop", "2026-02-28"),
            ("Blue Wallet", "Accessories", "Blue leather wallet with driver's license", "Bus Station", "2026-02-27"),
            ("Car Keys", "Keys", "Black car keys with Audi keychain", "Shopping Mall", "2026-02-26"),
            ("Airpods Pro", "Electronics", "White Airpods Pro with charging case", "Gym", "2026-03-01"),
            ("Gold Ring", "Jewelry", "Gold wedding ring with initials 'JK'", "Park", "2026-02-25"),
        ]
        
        for item_name, category, description, location, reported_date in lost_items:
            cursor.execute(
                """INSERT INTO lost_items (item_name, category, description, location, status, reported_at)
                   VALUES (?, ?, ?, ?, 'open', ?)""",
                (item_name, category, description, location, reported_date + "T10:00:00Z")
            )
        print("✓ Added 5 lost items")
        
        # Add test found items
        found_items = [
            ("Black Smartphone", "Electronics", "iPhone 14 Pro, black color", "Train Station", "2026-02-28"),
            ("Red Backpack", "Bags", "Red backpack with school supplies", "Library", "2026-02-27"),
            ("Glasses", "Accessories", "Brown frame prescription glasses", "Restaurant", "2026-02-26"),
            ("Umbrella", "Accessories", "Black umbrella with wooden handle", "Bus Stop", "2026-03-01"),
            ("Notebook", "Stationery", "Blue notebook with contact info", "Office Building", "2026-02-25"),
        ]
        
        for item_name, category, description, location, reported_date in found_items:
            cursor.execute(
                """INSERT INTO found_items (item_name, category, description, location, status, reported_at)
                   VALUES (?, ?, ?, ?, 'stored', ?)""",
                (item_name, category, description, location, reported_date + "T14:00:00Z")
            )
        print("✓ Added 5 found items")
        
        # Add test claim requests with different statuses
        claim_requests = [
            (_generate_claim_code(), "lost", 1, "Alice Johnson", "pending", "High", None, _utc_now()),
            (_generate_claim_code(), "lost", 2, "Bob Smith", "pending", "Medium", None, _utc_now()),
            (_generate_claim_code(), "found", 1, "Carol White", "pending", "Low", None, _utc_now()),
            (_generate_claim_code(), "lost", 3, "David Brown", "approved", "High", "admin", _utc_now()),
            (_generate_claim_code(), "found", 2, "Alice Johnson", "rejected", "Medium", "admin", _utc_now()),
        ]
        
        for claim_code, item_type, item_id, claimant_name, status, risk_level, assigned_to, submitted_at in claim_requests:
            reviewed_at = _utc_now() if status in ["approved", "rejected"] else None
            cursor.execute(
                """INSERT INTO claim_requests 
                   (claim_code, item_type, item_id, claimant_name, status, risk_level, assigned_to, submitted_at, reviewed_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (claim_code, item_type, item_id, claimant_name, status, risk_level, assigned_to, submitted_at, reviewed_at)
            )
        print("✓ Added 5 claim requests (2 pending, 1 approved, 1 rejected, 1 pending)")
        
        # Add activity logs
        activity_logs = [
            ("admin", "add_lost_item", "lost_item", 1, _utc_now(), "Added Dell XPS Laptop"),
            ("user", "add_found_item", "found_item", 1, _utc_now(), "Found iPhone at train station"),
            ("admin", "approve_claim", "claim_request", 4, _utc_now(), "Claim approved"),
            ("admin", "reject_claim", "claim_request", 5, _utc_now(), "Claim rejected"),
        ]
        
        for actor, action, entity_type, entity_id, created_at, details in activity_logs:
            cursor.execute(
                """INSERT INTO activity_logs (actor, action, entity_type, entity_id, created_at, details)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (actor, action, entity_type, entity_id, created_at, details)
            )
        print("✓ Added 4 activity log entries")
        
        conn.commit()
        conn.close()
        
        print("\n✅ Test data added successfully!")
        print("\nSummary:")
        print("   • 4 test users (regular users, not including admin)")
        print("   • 5 lost items")
        print("   • 5 found items")
        print("   • 5 claim requests (2 pending, 1 approved, 1 rejected, 1 pending)")
        print("   • 4 activity log entries")
        print("\nYou can now:")
        print("   1. Log in as admin to access /admin/dashboard")
        print("   2. View claim requests at /admin/claims")
        print("   3. Test approve/reject buttons on pending claims")
        print("   4. Browse lost items at /lost")
        print("   5. Browse found items at /found")
        return True
        
    except Exception as e:
        print(f"❌ Error adding test data: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    add_test_data()
