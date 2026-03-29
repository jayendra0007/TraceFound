"""
TraceFound Database Reset Utility
Resets all statistics and test data to fresh state
Keeps: Admin user, schema, app_config
Removes: All test users, items, claims, logs
"""
import sqlite3
import os
import shutil
from datetime import datetime
from werkzeug.security import generate_password_hash

def reset_database():
    """Reset database to clean state"""
    print("\n" + "="*80)
    print("TraceFound Database Reset Utility")
    print("="*80)
    
    base_dir = os.path.dirname(__file__)
    db_path = os.path.join(base_dir, "instance", "tracefound.db")
    
    if not os.path.exists(db_path):
        print(f"\n❌ Error: Database not found at {db_path}")
        return False
    
    # Create backup first
    backup_dir = os.path.join(base_dir, "backups")
    os.makedirs(backup_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(backup_dir, f"pre_reset_backup_{timestamp}.db")
    
    try:
        shutil.copy2(db_path, backup_path)
        print(f"\n💾 Backup created: {os.path.basename(backup_path)}")
    except Exception as e:
        print(f"\n❌ Backup failed: {e}")
        return False
    
    # Show current stats
    print(f"\n📊 Current Database Statistics:")
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM lost_items")
        lost_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM found_items")
        found_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM claim_requests")
        claim_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM activity_logs")
        log_count = cursor.fetchone()[0]
        
        print(f"   Users: {user_count}")
        print(f"   Lost Items: {lost_count}")
        print(f"   Found Items: {found_count}")
        print(f"   Claims: {claim_count}")
        print(f"   Activity Logs: {log_count}")
        
        conn.close()
        
    except Exception as e:
        print(f"   Error reading stats: {e}")
    
    # Confirm reset
    print(f"\n⚠️  WARNING: This will delete ALL data except:")
    print(f"   ✓ Admin user (admin@tracefound.com)")
    print(f"   ✓ Database schema")
    print(f"   ✓ App configuration")
    print(f"\n   ✗ All other users")
    print(f"   ✗ All lost items")
    print(f"   ✗ All found items")
    print(f"   ✗ All claims")
    print(f"   ✗ All activity logs (except admin creation)")
    
    response = input("\n❓ Are you sure you want to reset? (yes/no): ")
    
    if response.lower() != "yes":
        print("\n❌ Reset cancelled.")
        return False
    
    # Perform reset
    print(f"\n🔄 Resetting database...")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Delete all data except admin
        print("   • Deleting claim requests...")
        cursor.execute("DELETE FROM claim_requests")
        
        print("   • Deleting lost items...")
        cursor.execute("DELETE FROM lost_items")
        
        print("   • Deleting found items...")
        cursor.execute("DELETE FROM found_items")
        
        print("   • Deleting activity logs...")
        cursor.execute("DELETE FROM activity_logs WHERE action != 'Admin account created'")
        
        print("   • Deleting test users (keeping admin)...")
        cursor.execute("DELETE FROM users WHERE email != 'admin@tracefound.com'")
        
        # Reset admin password to default (for fresh start)
        print("   • Resetting admin password to default...")
        # Generate fresh hash for "admin123"
        default_hash = generate_password_hash("admin123")
        cursor.execute("""
            UPDATE users 
            SET password_hash = ?, 
                failed_login_attempts = 0,
                locked_until = NULL,
                last_password_change = ?
            WHERE email = 'admin@tracefound.com'
        """, (default_hash, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        
        conn.commit()
        
        # Show new stats
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM lost_items")
        lost_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM found_items")
        found_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM claim_requests")
        claim_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM activity_logs")
        log_count = cursor.fetchone()[0]
        
        print(f"\n✅ Database Reset Complete!")
        print(f"\n📊 New Database Statistics:")
        print(f"   Users: {user_count} (admin only)")
        print(f"   Lost Items: {lost_count}")
        print(f"   Found Items: {found_count}")
        print(f"   Claims: {claim_count}")
        print(f"   Activity Logs: {log_count}")
        
        print(f"\n🔐 Admin Credentials Reset:")
        print(f"   Email: admin@tracefound.com")
        print(f"   Password: admin123")
        print(f"   ⚠️  Change this password immediately after login!")
        
        conn.close()
        
        print(f"\n💡 Your database is now clean and ready for production use.")
        print(f"   Backup saved at: {os.path.basename(backup_path)}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Reset failed: {e}")
        if conn:
            conn.rollback()
            conn.close()
        return False
    
    print("="*80 + "\n")


if __name__ == "__main__":
    reset_database()
