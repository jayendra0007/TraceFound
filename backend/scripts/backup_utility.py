"""
TraceFound Database Backup Utility
Automatically backs up the database with timestamp
"""
import sqlite3
import os
import shutil
from datetime import datetime

def backup_database():
    """Create a backup of the TraceFound database"""
    print("\n" + "="*80)
    print("TraceFound Database Backup Utility")
    print("="*80)
    
    # Paths
    base_dir = os.path.dirname(__file__)
    db_path = os.path.join(base_dir, "instance", "tracefound.db")
    backup_dir = os.path.join(base_dir, "backups")
    
    # Check if database exists
    if not os.path.exists(db_path):
        print(f"\n❌ Error: Database not found at {db_path}")
        return False
    
    # Create backup directory if it doesn't exist
    os.makedirs(backup_dir, exist_ok=True)
    
    # Generate backup filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"tracefound_backup_{timestamp}.db"
    backup_path = os.path.join(backup_dir, backup_filename)
    
    try:
        # Get database size
        db_size = os.path.getsize(db_path)
        size_mb = db_size / (1024 * 1024)
        
        print(f"\n📊 Database Information:")
        print(f"   Source: {db_path}")
        print(f"   Size: {size_mb:.2f} MB")
        
        # Method 1: SQLite VACUUM INTO (recommended for consistency)
        print(f"\n💾 Creating backup using SQLite VACUUM...")
        conn = sqlite3.connect(db_path)
        conn.execute(f"VACUUM INTO '{backup_path}'")
        conn.close()
        
        # Verify backup
        if os.path.exists(backup_path):
            backup_size = os.path.getsize(backup_path)
            backup_size_mb = backup_size / (1024 * 1024)
            
            print(f"\n✅ Backup Created Successfully!")
            print(f"   Location: {backup_path}")
            print(f"   Size: {backup_size_mb:.2f} MB")
            print(f"   Timestamp: {timestamp}")
            
            # Count existing backups
            backups = [f for f in os.listdir(backup_dir) if f.startswith("tracefound_backup_")]
            print(f"\n📦 Total Backups: {len(backups)}")
            
            # Show disk space info
            if len(backups) > 10:
                print(f"\n⚠️  You have {len(backups)} backups. Consider cleaning old backups to save disk space.")
            
            return True
        else:
            print(f"\n❌ Backup failed: File not created")
            return False
            
    except Exception as e:
        print(f"\n❌ Backup failed: {str(e)}")
        
        # Fallback: Try simple file copy
        print(f"\n🔄 Attempting fallback backup method...")
        try:
            shutil.copy2(db_path, backup_path)
            print(f"✅ Backup created using file copy method")
            print(f"   Location: {backup_path}")
            return True
        except Exception as e2:
            print(f"❌ Fallback backup also failed: {str(e2)}")
            return False
    
    print("="*80 + "\n")


def list_backups():
    """List all available backups"""
    print("\n" + "="*80)
    print("Available Backups")
    print("="*80)
    
    backup_dir = os.path.join(os.path.dirname(__file__), "backups")
    
    if not os.path.exists(backup_dir):
        print("\n📭 No backups found. Backup directory doesn't exist yet.")
        return
    
    backups = sorted([f for f in os.listdir(backup_dir) if f.startswith("tracefound_backup_")])
    
    if not backups:
        print("\n📭 No backups found.")
        return
    
    print(f"\nFound {len(backups)} backup(s):\n")
    
    for i, backup in enumerate(reversed(backups), 1):  # Show newest first
        backup_path = os.path.join(backup_dir, backup)
        size = os.path.getsize(backup_path) / (1024 * 1024)
        
        # Extract timestamp from filename
        timestamp_str = backup.replace("tracefound_backup_", "").replace(".db", "")
        try:
            dt = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
            date_str = dt.strftime("%Y-%m-%d %H:%M:%S")
        except:
            date_str = timestamp_str
        
        print(f"  {i}. {backup}")
        print(f"     Date: {date_str}")
        print(f"     Size: {size:.2f} MB")
        print()
    
    print("="*80 + "\n")


def restore_backup(backup_filename):
    """Restore database from a backup"""
    print("\n" + "="*80)
    print("TraceFound Database Restore")
    print("="*80)
    
    base_dir = os.path.dirname(__file__)
    backup_dir = os.path.join(base_dir, "backups")
    backup_path = os.path.join(backup_dir, backup_filename)
    db_path = os.path.join(base_dir, "instance", "tracefound.db")
    
    # Check if backup exists
    if not os.path.exists(backup_path):
        print(f"\n❌ Backup file not found: {backup_filename}")
        return False
    
    print(f"\n⚠️  WARNING: This will replace the current database!")
    print(f"   Current: {db_path}")
    print(f"   Backup: {backup_path}")
    
    response = input("\n❓ Are you sure you want to restore? (yes/no): ")
    
    if response.lower() != "yes":
        print("\n❌ Restore cancelled.")
        return False
    
    try:
        # Create a safety backup of current database first
        safety_backup = os.path.join(backup_dir, f"pre_restore_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
        shutil.copy2(db_path, safety_backup)
        print(f"\n💾 Safety backup created: {safety_backup}")
        
        # Restore from backup
        shutil.copy2(backup_path, db_path)
        
        print(f"\n✅ Database restored successfully!")
        print(f"   Restored from: {backup_filename}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Restore failed: {str(e)}")
        return False


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "backup":
            backup_database()
        elif command == "list":
            list_backups()
        elif command == "restore" and len(sys.argv) > 2:
            restore_backup(sys.argv[2])
        else:
            print("\nUsage:")
            print("  python backup_utility.py backup          - Create a new backup")
            print("  python backup_utility.py list            - List all backups")
            print("  python backup_utility.py restore <file>  - Restore from backup")
    else:
        # Default: Create backup
        backup_database()
