"""
Database Migration Script - TraceFound v2.0
Fixes critical database schema issues identified in audit
"""
import sqlite3
import os
from datetime import datetime

def migrate_database():
    db_path = os.path.join(os.path.dirname(__file__), "instance", "tracefound.db")
    
    print("=" * 80)
    print("TraceFound Database Migration - v2.0")
    print("=" * 80)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Backup database first
    print("\n📦 Creating backup...")
    backup_path = db_path.replace(".db", f"_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
    cursor.execute(f"VACUUM INTO '{backup_path}'")
    print(f"✅ Backup created: {backup_path}")
    
    try:
        # Migration 1: Add missing columns to claim_requests
        print("\n🔧 Migration 1: Adding missing columns to claim_requests...")
        cursor.execute("PRAGMA table_info(claim_requests)")
        existing_columns = {row[1] for row in cursor.fetchall()}
        
        columns_to_add = [
            ("verification_answers", "TEXT"),
            ("proof_text", "TEXT"),
            ("proof_image", "TEXT"),
        ]
        
        for col_name, col_type in columns_to_add:
            if col_name not in existing_columns:
                cursor.execute(f"ALTER TABLE claim_requests ADD COLUMN {col_name} {col_type}")
                print(f"  ✅ Added column: {col_name}")
            else:
                print(f"  ⏭️  Column exists: {col_name}")
        
        # Migration 2: Add indexes for performance
        print("\n🔧 Migration 2: Adding database indexes...")
        indexes = [
            ("idx_users_email", "users", "email"),
            ("idx_users_role", "users", "role"),
            ("idx_users_status", "users", "status"),
            ("idx_lost_items_user_id", "lost_items", "user_id"),
            ("idx_lost_items_status", "lost_items", "status"),
            ("idx_lost_items_category", "lost_items", "category"),
            ("idx_lost_items_reported_at", "lost_items", "reported_at"),
            ("idx_found_items_user_id", "found_items", "user_id"),
            ("idx_found_items_status", "found_items", "status"),
            ("idx_found_items_category", "found_items", "category"),
            ("idx_found_items_reported_at", "found_items", "reported_at"),
            ("idx_claim_requests_user_id", "claim_requests", "user_id"),
            ("idx_claim_requests_status", "claim_requests", "status"),
            ("idx_claim_requests_item_id", "claim_requests", "item_id"),
            ("idx_claim_requests_risk_level", "claim_requests", "risk_level"),
            ("idx_activity_logs_actor", "activity_logs", "actor"),
            ("idx_activity_logs_entity_type", "activity_logs", "entity_type"),
            ("idx_activity_logs_created_at", "activity_logs", "created_at"),
        ]
        
        for idx_name, table, column in indexes:
            try:
                cursor.execute(f"CREATE INDEX IF NOT EXISTS {idx_name} ON {table}({column})")
                print(f"  ✅ Created index: {idx_name}")
            except sqlite3.OperationalError as e:
                print(f"  ⚠️  Index {idx_name}: {e}")
        
        # Migration 3: Add configuration table for app settings
        print("\n🔧 Migration 3: Creating configuration table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_config (
                key TEXT PRIMARY KEY,
                value TEXT,
                description TEXT,
                updated_at TEXT
            )
        """)
        print("  ✅ Configuration table created")
        
        # Insert default configurations
        default_configs = [
            ("site_url", "http://127.0.0.1:5000", "Base URL for the application"),
            ("max_file_size_mb", "5", "Maximum file upload size in MB"),
            ("min_password_length", "8", "Minimum password length"),
            ("require_password_complexity", "true", "Require uppercase, lowercase, and numbers in passwords"),
            ("claims_auto_approve_threshold", "0.8", "Auto-approve claims with verification score above this"),
            ("session_lifetime_hours", "24", "Session lifetime in hours"),
            ("enable_email_notifications", "false", "Enable email notifications"),
            ("min_proof_text_length", "20", "Minimum length for proof description"),
        ]
        
        for key, value, description in default_configs:
            cursor.execute(
                "INSERT OR IGNORE INTO app_config (key, value, description, updated_at) VALUES (?, ?, ?, ?)",
                (key, value, description, datetime.now().isoformat())
            )
        print("  ✅ Default configurations inserted")
        
        # Migration 4: Add verification_score column to claims
        print("\n🔧 Migration 4: Adding verification_score column...")
        cursor.execute("PRAGMA table_info(claim_requests)")
        existing_columns = {row[1] for row in cursor.fetchall()}
        
        if "verification_score" not in existing_columns:
            cursor.execute("ALTER TABLE claim_requests ADD COLUMN verification_score INTEGER DEFAULT 0")
            print("  ✅ Added verification_score column")
        else:
            print("  ⏭️  verification_score column exists")
        
        # Migration 5: Add color column to items (for better matching)
        print("\n🔧 Migration 5: Adding color column to items...")
        for table in ["lost_items", "found_items"]:
            cursor.execute(f"PRAGMA table_info({table})")
            existing_columns = {row[1] for row in cursor.fetchall()}
            
            if "color" not in existing_columns:
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN color TEXT")
                print(f"  ✅ Added color column to {table}")
            else:
                print(f"  ⏭️  color column exists in {table}")
        
        # Migration 6: Add email_verified column to users
        print("\n🔧 Migration 6: Adding email_verified column...")
        cursor.execute("PRAGMA table_info(users)")
        existing_columns = {row[1] for row in cursor.fetchall()}
        
        if "email_verified" not in existing_columns:
            cursor.execute("ALTER TABLE users ADD COLUMN email_verified INTEGER DEFAULT 0")
            print("  ✅ Added email_verified column")
        else:
            print("  ⏭️  email_verified column exists")
        
        # Migration 7: Add failed_login_attempts for security
        print("\n🔧 Migration 7: Adding security columns...")
        cursor.execute("PRAGMA table_info(users)")
        existing_columns = {row[1] for row in cursor.fetchall()}
        
        security_columns = [
            ("failed_login_attempts", "INTEGER DEFAULT 0"),
            ("locked_until", "TEXT"),
            ("last_password_change", "TEXT"),
        ]
        
        for col_name, col_def in security_columns:
            if col_name not in existing_columns:
                cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")
                print(f"  ✅ Added {col_name} column")
            else:
                print(f"  ⏭️  {col_name} column exists")
        
        # Commit all changes
        conn.commit()
        
        print("\n" + "=" * 80)
        print("✅ MIGRATION COMPLETED SUCCESSFULLY")
        print("=" * 80)
        
        # Show updated schema
        print("\n📊 Updated Schema Summary:")
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = cursor.fetchall()
        
        for table in tables:
            if table[0] != 'sqlite_sequence':
                cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
                count = cursor.fetchone()[0]
                print(f"  📋 {table[0]}: {count} rows")
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        conn.rollback()
        print("🔄 Rolling back changes...")
        print(f"💾 Restore from backup: {backup_path}")
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_database()
