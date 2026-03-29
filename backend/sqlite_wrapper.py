"""
SQLite Database Wrapper for TraceFound
Provides a simple interface for database operations with connection pooling and error handling.
"""

import sqlite3
import os
from contextlib import contextmanager
from datetime import datetime, timezone
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class SQLiteWrapper:
    """
    SQLite database wrapper providing high-level CRUD operations.
    Manages connection lifecycle and error handling.
    """
    
    def __init__(self, db_path: str = "instance/tracefound.db"):
        self.db_path = db_path
        self._connection = None
        self._ensure_db_exists()
        # Initialize persistent connection after schema is ready
        self._connection = sqlite3.connect(self.db_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        logger.info("✅ Database connection initialized")
        
    def _ensure_db_exists(self):
        """Ensure database file and schema exist"""
        # Create instance directory if needed
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
        
        # Initialize database tables if not present, or add missing columns
        if not os.path.exists(self.db_path):
            logger.info(f"Creating new database at {self.db_path}")
            self._create_tables()
        else:
            # Database exists - add any missing columns
            self._migrate_schema()
    
    def _migrate_schema(self):
        """Add missing columns to existing tables and create missing tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Add missing columns to users table
            columns_to_add = [
                ("last_seen", "TEXT"),
                ("is_email_verified", "INTEGER DEFAULT 0"),
                ("is_blocked", "INTEGER DEFAULT 0"),
                ("notification_preferences", "TEXT DEFAULT '{\"email_optin\": false}'"),
            ]
            
            # Get existing columns
            cursor.execute("PRAGMA table_info(users)")
            existing_columns = {row[1] for row in cursor.fetchall()}
            
            # Add missing columns
            for col_name, col_type in columns_to_add:
                if col_name not in existing_columns:
                    try:
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}")
                        logger.info(f"✅ Added column 'users.{col_name}'")
                    except Exception as e:
                        logger.warning(f"Column {col_name} may already exist: {e}")
            
            # Create password_reset_tokens table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS password_reset_tokens (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    email TEXT NOT NULL,
                    token TEXT NOT NULL UNIQUE,
                    expires_at TEXT NOT NULL,
                    used INTEGER DEFAULT 0,
                    used_at TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )
            """)
            logger.info("✅ Password reset tokens table ready")
            
            conn.commit()
        finally:
            conn.close()
    
    def _create_tables(self):
        """Create all required database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'user' CHECK(role IN ('user', 'admin')),
                status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'active', 'suspended')),
                failed_login_attempts INTEGER DEFAULT 0,
                locked_until TEXT,
                last_password_change TEXT,
                last_seen TEXT,
                is_email_verified INTEGER DEFAULT 0,
                is_blocked INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT
            )
        """)
        
        # Lost items table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS lost_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                location TEXT NOT NULL,
                status TEXT DEFAULT 'open' CHECK(status IN ('open', 'closed', 'resolved')),
                user_id INTEGER,
                image_path TEXT,
                reported_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        
        # Found items table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS found_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                location TEXT NOT NULL,
                status TEXT DEFAULT 'stored' CHECK(status IN ('stored', 'returned', 'discarded')),
                user_id INTEGER,
                image_path TEXT,
                reported_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        
        # Claim requests table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS claim_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                claim_code TEXT UNIQUE NOT NULL,
                item_type TEXT NOT NULL CHECK(item_type IN ('lost', 'found')),
                item_id INTEGER NOT NULL,
                user_id INTEGER,
                claimant_name TEXT,
                claimant_email TEXT,
                claimant_phone TEXT,
                status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected')),
                risk_level TEXT,
                ai_image_detected INTEGER DEFAULT 0,
                assigned_to TEXT,
                notes TEXT,
                submitted_at TEXT NOT NULL,
                reviewed_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT
            )
        """)
        
        # Activity logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                entity_type TEXT,
                entity_id INTEGER,
                details TEXT,
                created_at TEXT NOT NULL
            )
        """)
        
        # OTP tokens table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS otp_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        
        # Password Reset Tokens table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                email TEXT NOT NULL,
                token TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                used INTEGER DEFAULT 0,
                used_at TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        
        # App configuration table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT
            )
        """)

        # Direct Messages table (1-to-1 conversations)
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

        # Message Conversations (metadata for direct message threads)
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

        # Item Discussion Threads (comments on items)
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

        # Item Discussion Replies (threaded replies)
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

        # Blocked Users table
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

        # Moderated Messages (flagged for review)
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

        # Message Reactions (emoji reactions on messages)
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
        
        conn.commit()
        conn.close()
        logger.info("✅ Database tables initialized")
    
    @contextmanager
    def _get_connection(self):
        """Get a database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def execute(self, query: str, params: tuple = None) -> None:
        """Execute a query without returning results"""
        cursor = self._connection.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            self._connection.commit()
        except Exception as e:
            self._connection.rollback()
            raise
    
    def fetchone(self, query: str, params: tuple = None) -> dict:
        """Fetch a single row"""
        cursor = self._connection.cursor()
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def fetchall(self, query: str, params: tuple = None) -> list:
        """Fetch all rows"""
        cursor = self._connection.cursor()
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    # ========================= USER OPERATIONS =========================
    
    def get_user_by_email(self, email: str) -> dict:
        """Get user by email"""
        return self.fetchone(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        )
    
    def get_user_by_id(self, user_id: int) -> dict:
        """Get user by ID"""
        return self.fetchone(
            "SELECT * FROM users WHERE id = ?",
            (user_id,)
        )
    
    def create_user(self, name: str = None, username: str = None, email: str = None, password_hash: str = None, 
                    full_name: str = None, phone: str = None, address: str = None, city: str = None,
                    state: str = None, zip_code: str = None, country: str = "USA",
                    role: str = "user", status: str = "pending", account_type: str = "regular", **kwargs) -> int:
        """Create a new user and return the ID"""
        now = datetime.now(timezone.utc).isoformat()
        username = username or email.split('@')[0] if email else (full_name or name or "user").lower().replace(' ', '_')
        
        # Use full_name if provided, otherwise use name
        final_full_name = full_name or name or email.split('@')[0].replace('.', ' ').title()
        
        self.execute("""
            INSERT INTO users (username, email, password_hash, full_name, phone, role, status, is_email_verified, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (username, email, password_hash, final_full_name, phone, role, status, 0, now))
        
        # Get the inserted user ID
        result = self.fetchone("SELECT last_insert_rowid() as id")
        return result['id'] if result else None
    
    def update_user(self, user_id: int, **kwargs) -> None:
        """Update user fields"""
        allowed_fields = {'name', 'username', 'email', 'password_hash', 'full_name', 'phone', 
                         'phone_verified', 'address', 'city', 'state', 'zip_code', 'country',
                         'profile_image', 'bio', 'department', 'student_id',
                         'role', 'status', 'account_type',
                         'failed_login_attempts', 'locked_until', 'last_password_change',
                         'last_login', 'last_seen', 'is_email_verified', 'is_phone_verified',
                         'is_blocked', 'notification_preferences', 'preferences'}
        fields = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not fields:
            return
        
        fields['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        set_clause = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [user_id]
        
        self.execute(
            f"UPDATE users SET {set_clause} WHERE id = ?",
            tuple(values)
        )
    
    def get_all_users(self) -> list:
        """Get all users"""
        return self.fetchall("SELECT * FROM users ORDER BY created_at DESC")
    
    # ========================= LOST ITEM OPERATIONS =========================
    
    def create_lost_item(self, item_name: str = None, category: str = None, description: str = None, 
                        location: str = None, user_id: int = None, image_path: str = None, **kwargs) -> int:
        """Create a lost item and return the ID"""
        now = datetime.now(timezone.utc).isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO lost_items (item_name, category, description, location, user_id, image_path, reported_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (item_name, category, description, location, user_id, image_path, now, now))
            conn.commit()
            return cursor.lastrowid
    
    def get_lost_item(self, item_id: int) -> dict:
        """Get a lost item by ID"""
        return self.fetchone(
            "SELECT * FROM lost_items WHERE id = ?",
            (item_id,)
        )
    
    def get_lost_items(self, status: str = None, limit: int = None) -> list:
        """Get lost items"""
        if status:
            query = "SELECT * FROM lost_items WHERE status = ? ORDER BY reported_at DESC"
            rows = self.fetchall(query, (status,))
        else:
            query = "SELECT * FROM lost_items ORDER BY reported_at DESC"
            rows = self.fetchall(query)
        
        if limit:
            rows = rows[:limit]
        
        return rows
    
    def update_lost_item(self, item_id: int, **kwargs) -> None:
        """Update lost item fields"""
        allowed_fields = {'item_name', 'category', 'description', 'location', 'status', 'image_path'}
        fields = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not fields:
            return
        
        fields['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        set_clause = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [item_id]
        
        self.execute(
            f"UPDATE lost_items SET {set_clause} WHERE id = ?",
            tuple(values)
        )
    
    # ========================= FOUND ITEM OPERATIONS =========================
    
    def create_found_item(self, item_name: str = None, category: str = None, description: str = None,
                         location: str = None, user_id: int = None, image_path: str = None, **kwargs) -> int:
        """Create a found item and return the ID"""
        now = datetime.now(timezone.utc).isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO found_items (item_name, category, description, location, user_id, image_path, reported_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (item_name, category, description, location, user_id, image_path, now, now))
            conn.commit()
            return cursor.lastrowid
    
    def get_found_item(self, item_id: int) -> dict:
        """Get a found item by ID"""
        return self.fetchone(
            "SELECT * FROM found_items WHERE id = ?",
            (item_id,)
        )
    
    def get_found_items(self, status: str = None, limit: int = None) -> list:
        """Get found items"""
        if status:
            query = "SELECT * FROM found_items WHERE status = ? ORDER BY reported_at DESC"
            rows = self.fetchall(query, (status,))
        else:
            query = "SELECT * FROM found_items ORDER BY reported_at DESC"
            rows = self.fetchall(query)
        
        if limit:
            rows = rows[:limit]
        
        return rows
    
    def search_lost_items(self, query: str = None, category: str = None, status: str = None, limit: int = None, offset: int = None) -> tuple:
        """Search lost items by query/category and return (items, total_count)"""
        where_clauses = []
        params = []
        
        if status:
            where_clauses.append("status = ?")
            params.append(status)
        
        if category:
            where_clauses.append("category = ?")
            params.append(category)
        
        if query and query.strip():
            where_clauses.append("(item_name LIKE ? OR description LIKE ?)")
            search_term = f"%{query}%"
            params.extend([search_term, search_term])
        
        where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"
        
        # Get total count
        count_sql = f"SELECT COUNT(*) as cnt FROM lost_items WHERE {where_clause}"
        result = self.fetchone(count_sql, tuple(params))
        total_count = result["cnt"] if result else 0
        
        # Get paginated items
        sql = f"SELECT * FROM lost_items WHERE {where_clause} ORDER BY reported_at DESC"
        if limit:
            sql += f" LIMIT {limit}"
        if offset:
            sql += f" OFFSET {offset}"
        
        items = self.fetchall(sql, tuple(params))
        return items, total_count
    
    def search_found_items(self, query: str = None, category: str = None, status: str = None, limit: int = None, offset: int = None) -> tuple:
        """Search found items by query/category and return (items, total_count)"""
        where_clauses = []
        params = []
        
        if status:
            where_clauses.append("status = ?")
            params.append(status)
        
        if category:
            where_clauses.append("category = ?")
            params.append(category)
        
        if query and query.strip():
            where_clauses.append("(item_name LIKE ? OR description LIKE ?)")
            search_term = f"%{query}%"
            params.extend([search_term, search_term])
        
        where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"
        
        # Get total count
        count_sql = f"SELECT COUNT(*) as cnt FROM found_items WHERE {where_clause}"
        result = self.fetchone(count_sql, tuple(params))
        total_count = result["cnt"] if result else 0
        
        # Get paginated items
        sql = f"SELECT * FROM found_items WHERE {where_clause} ORDER BY reported_at DESC"
        if limit:
            sql += f" LIMIT {limit}"
        if offset:
            sql += f" OFFSET {offset}"
        
        items = self.fetchall(sql, tuple(params))
        return items, total_count
    
    def update_found_item(self, item_id: int, **kwargs) -> None:
        """Update found item fields"""
        allowed_fields = {'item_name', 'category', 'description', 'location', 'status', 'image_path'}
        fields = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not fields:
            return
        
        fields['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        set_clause = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [item_id]
        
        self.execute(
            f"UPDATE found_items SET {set_clause} WHERE id = ?",
            tuple(values)
        )
    
    def delete_lost_item(self, item_id: int) -> None:
        """Delete a lost item"""
        self.execute("DELETE FROM lost_items WHERE id = ?", (item_id,))
    
    def delete_found_item(self, item_id: int) -> None:
        """Delete a found item"""
        self.execute("DELETE FROM found_items WHERE id = ?", (item_id,))
    
    # ========================= CLAIM OPERATIONS =========================
    
    def create_claim(self, claim_code: str, item_type: str, item_id: int, 
                    claimant_name: str = None, claimant_email: str = None, claimant_phone: str = None, 
                    user_id: int = None, status: str = None, risk_level: str = None, **kwargs) -> int:
        """Create a claim request and return the ID"""
        now = datetime.now(timezone.utc).isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO claim_requests (claim_code, item_type, item_id, claimant_name, 
                                           claimant_email, claimant_phone, user_id, status, risk_level, submitted_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (claim_code, item_type, item_id, claimant_name, 
                  claimant_email, claimant_phone, user_id, status or "pending", risk_level, now, now))
            conn.commit()
            return cursor.lastrowid
    
    def get_claim_by_code(self, claim_code: str) -> dict:
        """Get claim by code"""
        return self.fetchone(
            "SELECT * FROM claim_requests WHERE claim_code = ?",
            (claim_code,)
        )
    
    def get_claim(self, claim_id: int) -> dict:
        """Get claim by ID"""
        return self.fetchone(
            "SELECT * FROM claim_requests WHERE id = ?",
            (claim_id,)
        )
    
    def update_claim(self, claim_id: int, **kwargs) -> None:
        """Update claim fields"""
        allowed_fields = {'status', 'risk_level', 'assigned_to', 'notes', 'reviewed_at', 'ai_image_detected'}
        fields = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not fields:
            return
        
        fields['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        set_clause = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [claim_id]
        
        self.execute(
            f"UPDATE claim_requests SET {set_clause} WHERE id = ?",
            tuple(values)
        )
    
    # ========================= ACTIVITY LOG OPERATIONS =========================
    
    def log_activity(self, actor: str, action: str, entity_type: str = None, 
                    entity_id: int = None, details: str = None) -> int:
        """Log an activity"""
        now = datetime.now(timezone.utc).isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO activity_logs (actor, action, entity_type, entity_id, details, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (actor, action, entity_type, entity_id, details, now))
            conn.commit()
            return cursor.lastrowid
    
    # ========================= OTP TOKEN OPERATIONS =========================
    
    def create_otp(self, user_id: int, token: str, expires_at: str) -> None:
        """Create OTP token"""
        now = datetime.now(timezone.utc).isoformat()
        self.execute(
            "INSERT INTO otp_tokens (user_id, token, expires_at, created_at) VALUES (?, ?, ?, ?)",
            (user_id, token, expires_at, now)
        )
    
    def get_otp(self, token: str) -> dict:
        """Get OTP token"""
        return self.fetchone(
            "SELECT * FROM otp_tokens WHERE token = ? AND used = 0",
            (token,)
        )
    
    def save_verify_token(self, user_id: int, token: str, expires_at: str) -> None:
        """Save verification token"""
        self.create_otp(user_id, token, expires_at)
    
    def get_verify_token(self, token: str) -> dict:
        """Get verification token"""
        return self.get_otp(token)
    
    def mark_token_used(self, token_id: int) -> None:
        """Mark token as used"""
        self.execute(
            "UPDATE otp_tokens SET used = 1 WHERE id = ?",
            (token_id,)
        )
    
    def mark_user_verified(self, user_id: int) -> None:
        """Mark user as verified"""
        self.update_user(user_id, status='active')

    # ========================= MESSAGING OPERATIONS =========================

    # Direct Messages
    def send_direct_message(self, sender_id: int, recipient_id: int, content: str) -> int:
        """Send a direct message and return message ID"""
        now = datetime.now(timezone.utc).isoformat()
        self.execute("""
            INSERT INTO direct_messages (sender_id, recipient_id, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (sender_id, recipient_id, content, now))
        
        result = self.fetchone("SELECT last_insert_rowid() as id")
        msg_id = result['id'] if result else None
        
        # Update or create conversation
        self._update_conversation(sender_id, recipient_id, msg_id, content)
        return msg_id

    def _update_conversation(self, user1_id: int, user2_id: int, msg_id: int, preview: str):
        """Update conversation metadata"""
        now = datetime.now(timezone.utc).isoformat()
        # Ensure consistent user pairing
        u1, u2 = (user1_id, user2_id) if user1_id < user2_id else (user2_id, user1_id)
        
        existing = self.fetchone("""
            SELECT id FROM message_conversations 
            WHERE user1_id = ? AND user2_id = ?
        """, (u1, u2))
        
        if existing:
            self.execute("""
                UPDATE message_conversations 
                SET last_message_id = ?, last_message_preview = ?, updated_at = ?
                WHERE user1_id = ? AND user2_id = ?
            """, (msg_id, preview[:100], now, u1, u2))
        else:
            self.execute("""
                INSERT INTO message_conversations (user1_id, user2_id, last_message_id, last_message_preview, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (u1, u2, msg_id, preview[:100], now))

    def get_direct_messages(self, user1_id: int, user2_id: int, limit: int = 50, offset: int = 0) -> list:
        """Get direct messages between two users"""
        return self.fetchall("""
            SELECT id, sender_id, recipient_id, content, is_read, read_at, created_at
            FROM direct_messages 
            WHERE (sender_id = ? AND recipient_id = ? AND deleted_by_sender = 0)
               OR (sender_id = ? AND recipient_id = ? AND deleted_by_recipient = 0)
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """, (user1_id, user2_id, user2_id, user1_id, limit, offset))

    def mark_messages_read(self, recipient_id: int, sender_id: int) -> None:
        """Mark messages as read"""
        now = datetime.now(timezone.utc).isoformat()
        self.execute("""
            UPDATE direct_messages 
            SET is_read = 1, read_at = ?
            WHERE recipient_id = ? AND sender_id = ? AND is_read = 0
        """, (now, recipient_id, sender_id))

    def get_conversations(self, user_id: int) -> list:
        """Get all conversations for a user"""
        return self.fetchall("""
            SELECT mc.*, 
                   CASE WHEN mc.user1_id = ? THEN mc.user2_id ELSE mc.user1_id END as other_user_id,
                   u.name, u.email
            FROM message_conversations mc
            JOIN users u ON u.id = CASE WHEN mc.user1_id = ? THEN mc.user2_id ELSE mc.user1_id END
            WHERE mc.user1_id = ? OR mc.user2_id = ?
            ORDER BY mc.updated_at DESC
        """, (user_id, user_id, user_id, user_id))

    def get_unread_count(self, user_id: int) -> int:
        """Get count of unread messages"""
        result = self.fetchone("""
            SELECT COUNT(*) as count FROM direct_messages
            WHERE recipient_id = ? AND is_read = 0
        """, (user_id,))
        return result['count'] if result else 0

    # User Blocking
    def block_user(self, blocker_id: int, blocked_id: int, reason: str = None) -> None:
        """Block a user"""
        now = datetime.now(timezone.utc).isoformat()
        self.execute("""
            INSERT OR IGNORE INTO blocked_users (blocker_id, blocked_id, reason, created_at)
            VALUES (?, ?, ?, ?)
        """, (blocker_id, blocked_id, reason, now))

    def unblock_user(self, blocker_id: int, blocked_id: int) -> None:
        """Unblock a user"""
        self.execute("""
            DELETE FROM blocked_users 
            WHERE blocker_id = ? AND blocked_id = ?
        """, (blocker_id, blocked_id))

    def is_blocked(self, blocker_id: int, blocked_id: int) -> bool:
        """Check if user is blocked"""
        result = self.fetchone("""
            SELECT id FROM blocked_users 
            WHERE blocker_id = ? AND blocked_id = ?
        """, (blocker_id, blocked_id))
        return result is not None

    def get_blocked_users(self, user_id: int) -> list:
        """Get list of users blocked by user"""
        return self.fetchall("""
            SELECT u.id, u.name, u.email, bu.reason, bu.created_at
            FROM blocked_users bu
            JOIN users u ON u.id = bu.blocked_id
            WHERE bu.blocker_id = ?
            ORDER BY bu.created_at DESC
        """, (user_id,))

    # Item Discussions
    def create_discussion(self, item_type: str, item_id: int, user_id: int, content: str) -> int:
        """Create a discussion thread on an item"""
        now = datetime.now(timezone.utc).isoformat()
        self.execute("""
            INSERT INTO item_discussions (item_type, item_id, user_id, content, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (item_type, item_id, user_id, content, now))
        
        result = self.fetchone("SELECT last_insert_rowid() as id")
        return result['id'] if result else None

    def get_discussions(self, item_type: str, item_id: int, limit: int = 20, offset: int = 0) -> list:
        """Get discussions for an item"""
        return self.fetchall("""
            SELECT id.id, id.user_id, id.content, id.is_moderated, id.created_at,
                   u.name as user_name, COUNT(dr.id) as reply_count
            FROM item_discussions id
            LEFT JOIN discussion_replies dr ON dr.discussion_id = id.id
            JOIN users u ON u.id = id.user_id
            WHERE id.item_type = ? AND id.item_id = ? AND id.is_moderated = 0
            GROUP BY id.id
            ORDER BY id.created_at DESC
            LIMIT ? OFFSET ?
        """, (item_type, item_id, limit, offset))

    def add_discussion_reply(self, discussion_id: int, user_id: int, content: str) -> int:
        """Add a reply to a discussion"""
        now = datetime.now(timezone.utc).isoformat()
        self.execute("""
            INSERT INTO discussion_replies (discussion_id, user_id, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (discussion_id, user_id, content, now))
        
        result = self.fetchone("SELECT last_insert_rowid() as id")
        return result['id'] if result else None

    def get_discussion_replies(self, discussion_id: int) -> list:
        """Get all replies for a discussion"""
        return self.fetchall("""
            SELECT dr.id, dr.user_id, dr.content, dr.is_moderated, dr.created_at,
                   u.name as user_name
            FROM discussion_replies dr
            JOIN users u ON u.id = dr.user_id
            WHERE dr.discussion_id = ? AND dr.is_moderated = 0
            ORDER BY dr.created_at ASC
        """, (discussion_id,))

    # Message Moderation
    def report_message(self, message_type: str, message_id: int, reported_by: int, reason: str) -> None:
        """Report a message for moderation"""
        now = datetime.now(timezone.utc).isoformat()
        self.execute("""
            INSERT INTO moderated_messages (message_type, message_id, reported_by, reason, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (message_type, message_id, reported_by, reason, now))

    def get_pending_reports(self) -> list:
        """Get pending moderation reports"""
        return self.fetchall("""
            SELECT mm.*, u1.name as reporter_name, u2.name as moderator_name
            FROM moderated_messages mm
            LEFT JOIN users u1 ON u1.id = mm.reported_by
            LEFT JOIN users u2 ON u2.id = mm.moderator_id
            WHERE mm.status = 'pending'
            ORDER BY mm.created_at ASC
        """)

    def moderate_message(self, report_id: int, moderator_id: int, action: str, notes: str = None) -> None:
        """Moderate a reported message"""
        now = datetime.now(timezone.utc).isoformat()
        self.execute("""
            UPDATE moderated_messages 
            SET status = ?, moderator_id = ?, moderator_notes = ?, reviewed_at = ?
            WHERE id = ?
        """, (action, moderator_id, notes, now, report_id))

    # Message Reactions
    def add_reaction(self, message_type: str, message_id: int, user_id: int, emoji: str) -> None:
        """Add emoji reaction to a message"""
        now = datetime.now(timezone.utc).isoformat()
        self.execute("""
            INSERT OR IGNORE INTO message_reactions (message_type, message_id, user_id, emoji, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (message_type, message_id, user_id, emoji, now))

    def remove_reaction(self, message_type: str, message_id: int, user_id: int, emoji: str) -> None:
        """Remove emoji reaction from a message"""
        self.execute("""
            DELETE FROM message_reactions 
            WHERE message_type = ? AND message_id = ? AND user_id = ? AND emoji = ?
        """, (message_type, message_id, user_id, emoji))

    def get_reactions(self, message_type: str, message_id: int) -> list:
        """Get all reactions for a message"""
        return self.fetchall("""
            SELECT emoji, COUNT(*) as count,
                   GROUP_CONCAT(DISTINCT user_id) as user_ids
            FROM message_reactions
            WHERE message_type = ? AND message_id = ?
            GROUP BY emoji
        """, (message_type, message_id))

    # ========================= PASSWORD RESET TOKENS =========================
    
    def create_password_reset_token(self, user_id: int, email: str, token: str, expires_at: str) -> None:
        """
        Store a password reset token for a user.
        
        Args:
            user_id: User ID
            email: User email
            token: Reset token
            expires_at: Expiration timestamp (ISO format)
        """
        now = datetime.now(timezone.utc).isoformat()
        self.execute("""
            INSERT INTO password_reset_tokens (user_id, email, token, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, email, token, expires_at, now))
        logger.info(f"[PASSWORD_RESET] Token created for user {user_id}")
    
    def get_password_reset_token(self, token: str) -> dict:
        """
        Retrieve password reset token if valid and not expired.
        
        Args:
            token: Reset token
            
        Returns:
            Token record dict or None if invalid/expired
        """
        now = datetime.now(timezone.utc).isoformat()
        return self.fetchone("""
            SELECT * FROM password_reset_tokens
            WHERE token = ? AND used = 0 AND expires_at > ?
        """, (token, now))
    
    def mark_password_reset_token_used(self, token: str) -> None:
        """
        Mark a password reset token as used after it's been used once.
        
        Args:
            token: Reset token
        """
        now = datetime.now(timezone.utc).isoformat()
        self.execute("""
            UPDATE password_reset_tokens
            SET used = 1, used_at = ?
            WHERE token = ?
        """, (now, token))
        logger.info(f"[PASSWORD_RESET] Token marked as used")
    
    def cleanup_expired_password_reset_tokens(self) -> int:
        """
        Delete expired password reset tokens (older than 1 hour + already used tokens).
        
        Returns:
            Number of tokens deleted
        """
        now = datetime.now(timezone.utc).isoformat()
        cursor = self._connection.cursor()
        
        # Delete expired tokens (both used and unused)
        cursor.execute("""
            DELETE FROM password_reset_tokens
            WHERE expires_at < ? OR (used = 1 AND datetime(used_at, '+1 hour') < ?)
        """, (now, now))
        
        deleted_count = cursor.rowcount
        self._connection.commit()
        
        if deleted_count > 0:
            logger.info(f"[PASSWORD_RESET] Cleaned up {deleted_count} expired tokens")
        
        return deleted_count
    
    def delete_user_password_reset_tokens(self, user_id: int) -> None:
        """
        Delete all password reset tokens for a specific user.
        
        Args:
            user_id: User ID
        """
        self.execute("""
            DELETE FROM password_reset_tokens
            WHERE user_id = ?
        """, (user_id,))
        logger.info(f"[PASSWORD_RESET] Deleted reset tokens for user {user_id}")