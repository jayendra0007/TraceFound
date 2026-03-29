"""
Migration script to add messaging tables to existing TraceFound database
Run this to initialize the messaging system
"""

import sqlite3
import os
from datetime import datetime, timezone

def migrate_database():
    """Add messaging tables to SQLite database"""
    db_path = "instance/tracefound.db"
    
    if not os.path.exists(db_path):
        print("❌ Database not found at", db_path)
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("🔄 Starting messaging system migration...")
        
        # Direct Messages table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS direct_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL,
                recipient_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                is_read INTEGER DEFAULT 0,
                read_at TEXT,
                deleted_by_sender INTEGER DEFAULT 0,
                deleted_by_recipient INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT,
                FOREIGN KEY(sender_id) REFERENCES users(id),
                FOREIGN KEY(recipient_id) REFERENCES users(id)
            )
        """)
        print("✅ Created direct_messages table")
        
        # Message Conversations
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS message_conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user1_id INTEGER NOT NULL,
                user2_id INTEGER NOT NULL,
                last_message_id INTEGER,
                last_message_preview TEXT,
                user1_last_seen TEXT,
                user2_last_seen TEXT,
                user1_muted INTEGER DEFAULT 0,
                user2_muted INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT,
                UNIQUE(user1_id, user2_id),
                FOREIGN KEY(user1_id) REFERENCES users(id),
                FOREIGN KEY(user2_id) REFERENCES users(id),
                FOREIGN KEY(last_message_id) REFERENCES direct_messages(id)
            )
        """)
        print("✅ Created message_conversations table")
        
        # Item Discussions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS item_discussions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_type TEXT NOT NULL CHECK(item_type IN ('lost', 'found')),
                item_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                is_edited INTEGER DEFAULT 0,
                is_moderated INTEGER DEFAULT 0,
                moderation_reason TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        print("✅ Created item_discussions table")
        
        # Discussion Replies
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS discussion_replies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discussion_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                is_edited INTEGER DEFAULT 0,
                is_moderated INTEGER DEFAULT 0,
                moderation_reason TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT,
                FOREIGN KEY(discussion_id) REFERENCES item_discussions(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        print("✅ Created discussion_replies table")
        
        # Blocked Users
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS blocked_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                blocker_id INTEGER NOT NULL,
                blocked_id INTEGER NOT NULL,
                reason TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(blocker_id, blocked_id),
                FOREIGN KEY(blocker_id) REFERENCES users(id),
                FOREIGN KEY(blocked_id) REFERENCES users(id)
            )
        """)
        print("✅ Created blocked_users table")
        
        # Moderated Messages
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS moderated_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_type TEXT NOT NULL CHECK(message_type IN ('direct', 'discussion', 'reply')),
                message_id INTEGER NOT NULL,
                reported_by INTEGER NOT NULL,
                reason TEXT NOT NULL,
                status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected', 'deleted')),
                moderator_id INTEGER,
                moderator_notes TEXT,
                created_at TEXT NOT NULL,
                reviewed_at TEXT,
                FOREIGN KEY(reported_by) REFERENCES users(id),
                FOREIGN KEY(moderator_id) REFERENCES users(id)
            )
        """)
        print("✅ Created moderated_messages table")
        
        # Message Reactions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS message_reactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_type TEXT NOT NULL CHECK(message_type IN ('direct', 'discussion', 'reply')),
                message_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                emoji TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(message_type, message_id, user_id, emoji),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        print("✅ Created message_reactions table")
        
        # Create indexes for performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_direct_messages_sender ON direct_messages(sender_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_direct_messages_recipient ON direct_messages(recipient_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_direct_messages_created ON direct_messages(created_at DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_blocked_users_blocker ON blocked_users(blocker_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_item_discussions_item ON item_discussions(item_type, item_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_moderated_messages_status ON moderated_messages(status)")
        
        print("✅ Created indexes for performance")
        
        conn.commit()
        conn.close()
        
        print("\n✅ Migration completed successfully!")
        print("📊 Messaging system is now ready to use")
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False

if __name__ == "__main__":
    migrate_database()
