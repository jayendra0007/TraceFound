"""
Clear all data from the TraceFound database while preserving the admin user
"""
import sqlite3
import os

DB_PATH = "instance/tracefound.db"

def clear_all_data():
    """Clear all data from the database"""
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}")
        return False
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Get admin user ID before clearing (if exists)
        cursor.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1")
        admin = cursor.fetchone()
        admin_id = admin[0] if admin else None
        
        print("Clearing data...")
        
        # Clear activity logs first (no foreign keys)
        cursor.execute("DELETE FROM activity_logs")
        print("✓ Cleared activity logs")
        
        # Clear claim requests
        cursor.execute("DELETE FROM claim_requests")
        print("✓ Cleared claim requests")
        
        # Clear found items
        cursor.execute("DELETE FROM found_items")
        print("✓ Cleared found items")
        
        # Clear lost items
        cursor.execute("DELETE FROM lost_items")
        print("✓ Cleared lost items")
        
        # Clear non-admin users
        cursor.execute("DELETE FROM users WHERE role != 'admin'")
        print("✓ Cleared non-admin users")
        
        # Reset auto-increment sequences
        cursor.execute("DELETE FROM sqlite_sequence")
        cursor.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('users', 1)")
        cursor.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('lost_items', 0)")
        cursor.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('found_items', 0)")
        cursor.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('claim_requests', 0)")
        cursor.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('activity_logs', 0)")
        print("✓ Reset auto-increment sequences")
        
        conn.commit()
        conn.close()
        
        print("\n✅ Database cleared successfully!")
        print(f"   Admin user ID {admin_id} preserved if it existed")
        return True
        
    except Exception as e:
        print(f"❌ Error clearing database: {e}")
        return False

if __name__ == "__main__":
    clear_all_data()
