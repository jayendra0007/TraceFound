"""
MongoDB Integration Layer for TraceFound

Replaces SQLite with MongoDB while maintaining API compatibility.
Provides connection pooling, error handling, and query optimization.
"""

import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import PyMongoError, ConnectionFailure, ServerSelectionTimeoutError
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class MongoDBConnection:
    """MongoDB connection manager with pooling and error handling"""
    
    _instance = None
    _client = None
    _db = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MongoDBConnection, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        self.uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017')
        self.db_name = os.getenv('MONGODB_DB_NAME', 'tracefound')
        self.connection_timeout = 5000  # 5 seconds
        self._connect()
    
    def _connect(self):
        """Establish MongoDB connection with error handling"""
        try:
            if self._client is None:
                self._client = MongoClient(
                    self.uri,
                    serverSelectionTimeoutMS=self.connection_timeout,
                    connectTimeoutMS=self.connection_timeout,
                    retryWrites=True,
                    maxPoolSize=50
                )
                # Verify connection
                self._client.admin.command('ping')
                self._db = self._client[self.db_name]
                self._create_indexes()
                logger.info(f"✅ Connected to MongoDB: {self.db_name}")
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"❌ MongoDB connection failed: {e}")
            raise
        except PyMongoError as e:
            logger.error(f"❌ MongoDB error: {e}")
            raise
    
    @property
    def db(self):
        """Get database instance with reconnection on failure"""
        if self._db is None:
            self._connect()
        return self._db
    
    def close(self):
        """Close database connection"""
        if self._client:
            self._client.close()
            logger.info("Closed MongoDB connection")
    
    def _create_indexes(self):
        """Create necessary indexes for performance"""
        try:
            # Users collection indexes
            self._db.users.create_index([("email", ASCENDING)], unique=True)
            self._db.users.create_index([("status", ASCENDING)])
            self._db.users.create_index([("role", ASCENDING)])
            
            # Lost items indexes
            self._db.lost_items.create_index([("claim_code", ASCENDING)], sparse=True)
            self._db.lost_items.create_index([("user_id", ASCENDING)])
            self._db.lost_items.create_index([("status", ASCENDING)])
            self._db.lost_items.create_index([("category", ASCENDING)])
            self._db.lost_items.create_index([("reported_at", DESCENDING)])
            
            # Found items indexes
            self._db.found_items.create_index([("claim_code", ASCENDING)], sparse=True)
            self._db.found_items.create_index([("user_id", ASCENDING)])
            self._db.found_items.create_index([("status", ASCENDING)])
            self._db.found_items.create_index([("category", ASCENDING)])
            self._db.found_items.create_index([("reported_at", DESCENDING)])
            
            # Claim requests indexes
            self._db.claim_requests.create_index([("claim_code", ASCENDING)], unique=True)
            self._db.claim_requests.create_index([("status", ASCENDING)])
            self._db.claim_requests.create_index([("submitted_at", DESCENDING)])
            
            # Activity logs indexes
            self._db.activity_logs.create_index([("actor", ASCENDING)])
            self._db.activity_logs.create_index([("created_at", DESCENDING)])
            self._db.activity_logs.create_index([("entity_type", ASCENDING)])
            
            # OTP tokens indexes
            self._db.otp_tokens.create_index([("user_id", ASCENDING)])
            self._db.otp_tokens.create_index([("expires_at", ASCENDING)])
            
            logger.info("✅ MongoDB indexes created successfully")
        except PyMongoError as e:
            logger.warning(f"⚠️  Index creation warning: {e}")


class MongoDBQuery:
    """MongoDB Query Wrapper - Converts common database operations to MongoDB"""
    
    def __init__(self):
        self.conn = MongoDBConnection()
        self.db = self.conn.db
    
    # ==================== USERS ====================
    
    def get_user_by_email(self, email: str) -> Optional[Dict]:
        """Get user by email"""
        try:
            return self.db.users.find_one({"email": email})
        except PyMongoError as e:
            logger.error(f"Error getting user by email: {e}")
            return None
    
    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        """Get user by ID"""
        try:
            return self.db.users.find_one({"_id": user_id})
        except PyMongoError as e:
            logger.error(f"Error getting user by ID: {e}")
            return None
    
    def create_user(self, user_data: Dict) -> Optional[int]:
        """Create new user, returns user ID"""
        try:
            result = self.db.users.insert_one(user_data)
            return result.inserted_id
        except PyMongoError as e:
            logger.error(f"Error creating user: {e}")
            return None
    
    def update_user(self, user_id: int, updates: Dict) -> bool:
        """Update user data"""
        try:
            result = self.db.users.update_one({"_id": user_id}, {"$set": updates})
            return result.modified_count > 0
        except PyMongoError as e:
            logger.error(f"Error updating user: {e}")
            return False
    
    def get_all_users(self, role: str = None, limit: int = None) -> List[Dict]:
        """Get all users, optionally filtered by role"""
        try:
            query = {} if role is None else {"role": role}
            cursor = self.db.users.find(query).sort("created_at", DESCENDING)
            if limit:
                cursor = cursor.limit(limit)
            return list(cursor)
        except PyMongoError as e:
            logger.error(f"Error getting users: {e}")
            return []
    
    # ==================== LOST ITEMS ====================
    
    def create_lost_item(self, item_data: Dict) -> Optional[int]:
        """Create lost item"""
        try:
            result = self.db.lost_items.insert_one(item_data)
            return result.inserted_id
        except PyMongoError as e:
            logger.error(f"Error creating lost item: {e}")
            return None
    
    def get_lost_item(self, item_id: int) -> Optional[Dict]:
        """Get lost item by ID"""
        try:
            return self.db.lost_items.find_one({"_id": item_id})
        except PyMongoError as e:
            logger.error(f"Error getting lost item: {e}")
            return None
    
    def get_lost_items(self, filters: Dict = None, skip: int = 0, limit: int = 100) -> tuple:
        """Get lost items with filters, returns (items, total_count)"""
        try:
            query = filters or {}
            total = self.db.lost_items.count_documents(query)
            items = list(
                self.db.lost_items.find(query)
                .sort("reported_at", DESCENDING)
                .skip(skip)
                .limit(limit)
            )
            return items, total
        except PyMongoError as e:
            logger.error(f"Error getting lost items: {e}")
            return [], 0
    
    def update_lost_item(self, item_id: int, updates: Dict) -> bool:
        """Update lost item"""
        try:
            result = self.db.lost_items.update_one({"_id": item_id}, {"$set": updates})
            return result.modified_count > 0
        except PyMongoError as e:
            logger.error(f"Error updating lost item: {e}")
            return False
    
    def delete_lost_item(self, item_id: int) -> bool:
        """Delete lost item"""
        try:
            result = self.db.lost_items.delete_one({"_id": item_id})
            return result.deleted_count > 0
        except PyMongoError as e:
            logger.error(f"Error deleting lost item: {e}")
            return False
    
    # ==================== FOUND ITEMS ====================
    
    def create_found_item(self, item_data: Dict) -> Optional[int]:
        """Create found item"""
        try:
            result = self.db.found_items.insert_one(item_data)
            return result.inserted_id
        except PyMongoError as e:
            logger.error(f"Error creating found item: {e}")
            return None
    
    def get_found_item(self, item_id: int) -> Optional[Dict]:
        """Get found item by ID"""
        try:
            return self.db.found_items.find_one({"_id": item_id})
        except PyMongoError as e:
            logger.error(f"Error getting found item: {e}")
            return None
    
    def get_found_items(self, filters: Dict = None, skip: int = 0, limit: int = 100) -> tuple:
        """Get found items with filters, returns (items, total_count)"""
        try:
            query = filters or {}
            total = self.db.found_items.count_documents(query)
            items = list(
                self.db.found_items.find(query)
                .sort("reported_at", DESCENDING)
                .skip(skip)
                .limit(limit)
            )
            return items, total
        except PyMongoError as e:
            logger.error(f"Error getting found items: {e}")
            return [], 0
    
    def update_found_item(self, item_id: int, updates: Dict) -> bool:
        """Update found item"""
        try:
            result = self.db.found_items.update_one({"_id": item_id}, {"$set": updates})
            return result.modified_count > 0
        except PyMongoError as e:
            logger.error(f"Error updating found item: {e}")
            return False
    
    def delete_found_item(self, item_id: int) -> bool:
        """Delete found item"""
        try:
            result = self.db.found_items.delete_one({"_id": item_id})
            return result.deleted_count > 0
        except PyMongoError as e:
            logger.error(f"Error deleting found item: {e}")
            return False
    
    # ==================== CLAIM REQUESTS ====================
    
    def create_claim(self, claim_data: Dict) -> Optional[int]:
        """Create claim request"""
        try:
            result = self.db.claim_requests.insert_one(claim_data)
            return result.inserted_id
        except PyMongoError as e:
            logger.error(f"Error creating claim: {e}")
            return None
    
    def get_claim(self, claim_id: int) -> Optional[Dict]:
        """Get claim by ID"""
        try:
            return self.db.claim_requests.find_one({"_id": claim_id})
        except PyMongoError as e:
            logger.error(f"Error getting claim: {e}")
            return None
    
    def get_claim_by_code(self, claim_code: str) -> Optional[Dict]:
        """Get claim by code"""
        try:
            return self.db.claim_requests.find_one({"claim_code": claim_code})
        except PyMongoError as e:
            logger.error(f"Error getting claim by code: {e}")
            return None
    
    def get_claims(self, filters: Dict = None, skip: int = 0, limit: int = 100) -> tuple:
        """Get claims with filters, returns (claims, total_count)"""
        try:
            query = filters or {}
            total = self.db.claim_requests.count_documents(query)
            claims = list(
                self.db.claim_requests.find(query)
                .sort("submitted_at", DESCENDING)
                .skip(skip)
                .limit(limit)
            )
            return claims, total
        except PyMongoError as e:
            logger.error(f"Error getting claims: {e}")
            return [], 0
    
    def update_claim(self, claim_id: int, updates: Dict) -> bool:
        """Update claim"""
        try:
            result = self.db.claim_requests.update_one({"_id": claim_id}, {"$set": updates})
            return result.modified_count > 0
        except PyMongoError as e:
            logger.error(f"Error updating claim: {e}")
            return False
    
    # ==================== ACTIVITY LOGS ====================
    
    def log_activity(self, log_data: Dict) -> Optional[int]:
        """Log user activity"""
        try:
            result = self.db.activity_logs.insert_one(log_data)
            return result.inserted_id
        except PyMongoError as e:
            logger.error(f"Error logging activity: {e}")
            return None
    
    def get_activity_logs(self, filters: Dict = None, limit: int = 50) -> List[Dict]:
        """Get activity logs"""
        try:
            query = filters or {}
            return list(
                self.db.activity_logs.find(query)
                .sort("created_at", DESCENDING)
                .limit(limit)
            )
        except PyMongoError as e:
            logger.error(f"Error getting activity logs: {e}")
            return []
    
    # ==================== OTP TOKENS ====================
    
    def create_otp(self, otp_data: Dict) -> Optional[int]:
        """Create OTP token"""
        try:
            result = self.db.otp_tokens.insert_one(otp_data)
            return result.inserted_id
        except PyMongoError as e:
            logger.error(f"Error creating OTP: {e}")
            return None
    
    def get_otp(self, user_id: int, token: str) -> Optional[Dict]:
        """Get OTP token"""
        try:
            return self.db.otp_tokens.find_one({"user_id": user_id, "token": token, "used": 0})
        except PyMongoError as e:
            logger.error(f"Error getting OTP: {e}")
            return None
    
    def update_otp(self, otp_id: int, updates: Dict) -> bool:
        """Update OTP"""
        try:
            result = self.db.otp_tokens.update_one({"_id": otp_id}, {"$set": updates})
            return result.modified_count > 0
        except PyMongoError as e:
            logger.error(f"Error updating OTP: {e}")
            return False
    
    def delete_expired_otps(self) -> int:
        """Delete expired OTP tokens"""
        try:
            result = self.db.otp_tokens.delete_many({
                "$or": [
                    {"used": 1},
                    {"expires_at": {"$lt": datetime.now(timezone.utc)}}
                ]
            })
            return result.deleted_count
        except PyMongoError as e:
            logger.error(f"Error deleting expired OTPs: {e}")
            return 0
    
    # ==================== STATISTICS ====================
    
    def get_statistics(self) -> Dict:
        """Get dashboard statistics"""
        try:
            return {
                "users": self.db.users.count_documents({"role": "user"}),
                "lost": self.db.lost_items.count_documents({}),
                "found": self.db.found_items.count_documents({}),
                "pending_claims": self.db.claim_requests.count_documents({"status": "pending"}),
                "approved_claims": self.db.claim_requests.count_documents({"status": "approved"}),
                "rejected_claims": self.db.claim_requests.count_documents({"status": "rejected"}),
                "total_claims": self.db.claim_requests.count_documents({}),
                "logs": self.db.activity_logs.count_documents({})
            }
        except PyMongoError as e:
            logger.error(f"Error getting statistics: {e}")
            return {}
    
    def get_category_stats(self, collection: str) -> List[Dict]:
        """Get statistics grouped by category"""
        try:
            pipeline = [
                {"$group": {"_id": "$category", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}}
            ]
            return list(self.db[collection].aggregate(pipeline))
        except PyMongoError as e:
            logger.error(f"Error getting category stats: {e}")
            return []


def get_db() -> MongoDBQuery:
    """Get database query instance"""
    return MongoDBQuery()
