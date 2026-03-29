"""
MongoDB Database Helper Functions
Provides database operations for MongoDB with complete CRUD operations.
"""

import os
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import (
    ConnectionFailure, 
    ServerSelectionTimeoutError,
    DuplicateKeyError,
    PyMongoError
)
from dotenv import load_dotenv
from bson.objectid import ObjectId
import logging
from typing import Dict, List, Optional, Any

load_dotenv()

logger = logging.getLogger(__name__)


class MongoDB:
    """MongoDB connection and operations manager"""
    
    def __init__(self):
        self.client = None
        self.db = None
        self.connected = False
    
    def connect(self):
        """Establish MongoDB connection"""
        try:
            mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
            if not mongodb_uri:
                logger.error("MONGODB_URI not set, using default localhost")
            
            self.client = MongoClient(
                mongodb_uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                retryWrites=True,
                maxPoolSize=50
            )
            # Test connection
            self.client.admin.command('ping')
            self.db = self.client[os.getenv("MONGODB_DB_NAME", "tracefound")]
            self.connected = True
            logger.info(f"✅ Connected to MongoDB: {mongodb_uri}")
            return True
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"❌ MongoDB connection failed: {e}")
            self.connected = False
            return False
        except Exception as e:
            logger.error(f"❌ Unexpected error connecting to MongoDB: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            self.connected = False
            logger.info("Disconnected from MongoDB")
    
    # ============================================================================
    # GENERIC CRUD OPERATIONS
    # ============================================================================
    
    def get_all_documents(self, collection_name: str, query: Dict = None, 
                          sort: List[tuple] = None, limit: int = None) -> List[Dict]:
        """
        Get all documents from a collection
        
        Args:
            collection_name: Name of the collection
            query: MongoDB query filter (default: {})
            sort: List of (field, direction) tuples for sorting
            limit: Maximum number of documents to return
            
        Returns:
            List of documents
        """
        try:
            collection = self.db[collection_name]
            cursor = collection.find(query or {})
            
            if sort:
                cursor = cursor.sort(sort)
            
            if limit:
                cursor = cursor.limit(limit)
            
            return list(cursor)
        except PyMongoError as e:
            logger.error(f"Error fetching documents from {collection_name}: {e}")
            return []
    
    def get_one_document(self, collection_name: str, query: Dict) -> Optional[Dict]:
        """
        Get a single document from a collection
        
        Args:
            collection_name: Name of the collection
            query: MongoDB query filter
            
        Returns:
            Document or None if not found
        """
        try:
            collection = self.db[collection_name]
            return collection.find_one(query)
        except PyMongoError as e:
            logger.error(f"Error fetching document from {collection_name}: {e}")
            return None
    
    def insert_document(self, collection_name: str, data: Dict) -> Optional[str]:
        """
        Insert a single document
        
        Args:
            collection_name: Name of the collection
            data: Document data
            
        Returns:
            Inserted document ID or None on failure
        """
        try:
            collection = self.db[collection_name]
            result = collection.insert_one(data)
            return str(result.inserted_id)
        except DuplicateKeyError as e:
            logger.warning(f"Duplicate key error in {collection_name}: {e}")
            return None
        except PyMongoError as e:
            logger.error(f"Error inserting document into {collection_name}: {e}")
            return None
    
    def insert_many_documents(self, collection_name: str, documents: List[Dict], 
                             ordered: bool = False) -> List[str]:
        """
        Insert multiple documents
        
        Args:
            collection_name: Name of the collection
            documents: List of documents to insert
            ordered: If True, stop on first error; if False, continue inserting
            
        Returns:
            List of inserted document IDs
        """
        try:
            collection = self.db[collection_name]
            if not documents:
                return []
            result = collection.insert_many(documents, ordered=ordered)
            return [str(id) for id in result.inserted_ids]
        except PyMongoError as e:
            logger.error(f"Error inserting documents into {collection_name}: {e}")
            return []
    
    def update_document(self, collection_name: str, query: Dict, 
                       update_data: Dict, upsert: bool = False) -> bool:
        """
        Update a single document
        
        Args:
            collection_name: Name of the collection
            query: MongoDB query filter
            update_data: Update operations or replacement data
            upsert: If True, create document if not found
            
        Returns:
            True if successful, False otherwise
        """
        try:
            collection = self.db[collection_name]
            result = collection.update_one(
                query,
                {"$set": update_data} if not update_data.get("$set") else update_data,
                upsert=upsert
            )
            return result.modified_count > 0 or (upsert and result.upserted_id)
        except PyMongoError as e:
            logger.error(f"Error updating document in {collection_name}: {e}")
            return False
    
    def update_many_documents(self, collection_name: str, query: Dict, 
                             update_data: Dict) -> int:
        """
        Update multiple documents
        
        Args:
            collection_name: Name of the collection
            query: MongoDB query filter
            update_data: Update operations or replacement data
            
        Returns:
            Number of documents modified
        """
        try:
            collection = self.db[collection_name]
            result = collection.update_many(
                query,
                {"$set": update_data} if not update_data.get("$set") else update_data
            )
            return result.modified_count
        except PyMongoError as e:
            logger.error(f"Error updating documents in {collection_name}: {e}")
            return 0
    
    def delete_document(self, collection_name: str, query: Dict) -> bool:
        """
        Delete a single document
        
        Args:
            collection_name: Name of the collection
            query: MongoDB query filter
            
        Returns:
            True if a document was deleted, False otherwise
        """
        try:
            collection = self.db[collection_name]
            result = collection.delete_one(query)
            return result.deleted_count > 0
        except PyMongoError as e:
            logger.error(f"Error deleting document from {collection_name}: {e}")
            return False
    
    def delete_many_documents(self, collection_name: str, query: Dict) -> int:
        """
        Delete multiple documents
        
        Args:
            collection_name: Name of the collection
            query: MongoDB query filter
            
        Returns:
            Number of documents deleted
        """
        try:
            collection = self.db[collection_name]
            result = collection.delete_many(query)
            return result.deleted_count
        except PyMongoError as e:
            logger.error(f"Error deleting documents from {collection_name}: {e}")
            return 0
    
    def count_documents(self, collection_name: str, query: Dict = None) -> int:
        """
        Count documents in a collection
        
        Args:
            collection_name: Name of the collection
            query: MongoDB query filter (default: {})
            
        Returns:
            Number of matching documents
        """
        try:
            collection = self.db[collection_name]
            return collection.count_documents(query or {})
        except PyMongoError as e:
            logger.error(f"Error counting documents in {collection_name}: {e}")
            return 0
    
    def find_and_modify(self, collection_name: str, query: Dict, 
                       update: Dict, new: bool = True) -> Optional[Dict]:
        """
        Find and update/replace a document atomically
        
        Args:
            collection_name: Name of the collection
            query: MongoDB query filter
            update: Update operations
            new: If True, return updated document; if False, return original
            
        Returns:
            Document or None
        """
        try:
            collection = self.db[collection_name]
            return collection.find_one_and_update(
                query,
                {"$set": update},
                return_document=new
            )
        except PyMongoError as e:
            logger.error(f"Error in find_and_modify for {collection_name}: {e}")
            return None
    
    # ============================================================================
    # COLLECTION-SPECIFIC OPERATIONS
    # ============================================================================
    
    def get_user_by_email(self, email: str) -> Optional[Dict]:
        """Get user by email"""
        return self.get_one_document("users", {"email": email})
    
    def get_user_by_id(self, user_id: Any) -> Optional[Dict]:
        """Get user by ID"""
        # Handle both string ObjectId and integer IDs
        if isinstance(user_id, str):
            try:
                user_id = ObjectId(user_id)
            except:
                pass
        return self.get_one_document("users", {"_id": user_id})
    
    def create_user(self, user_data: Dict) -> Optional[str]:
        """Create a new user"""
        return self.insert_document("users", user_data)
    
    def log_activity(self, activity_data: Dict) -> Optional[str]:
        """Log an activity"""
        return self.insert_document("activity_logs", activity_data)
    
    def get_collection(self, collection_name):
        """Get a collection"""
        if not self.connected:
            raise Exception("Not connected to MongoDB")
        return self.db[collection_name]
    
    def create_indexes(self):
        """Create all necessary indexes"""
        if not self.connected:
            return False
        
        try:
            users_coll = self.get_collection("users")
            users_coll.create_index("email", unique=True)
            
            lost_items_coll = self.get_collection("lost_items")
            lost_items_coll.create_index("claim_code", unique=True, sparse=True)
            
            found_items_coll = self.get_collection("found_items")
            found_items_coll.create_index("claim_code", unique=True, sparse=True)
            
            claim_requests_coll = self.get_collection("claim_requests")
            claim_requests_coll.create_index([("claim_code", 1), ("item_id", 1)])
            
            otp_tokens_coll = self.get_collection("otp_tokens")
            otp_tokens_coll.create_index("token", unique=True)
            
            logger.info("✅ Indexes created")
            return True
        except Exception as e:
            logger.error(f"❌ Error creating indexes: {e}")
            return False
    
    # User operations
    def find_user_by_email(self, email):
        """Find user by email"""
        return self.get_collection("users").find_one({"email": email})
    
    def find_user_by_id(self, user_id):
        """Find user by ID"""
        try:
            return self.get_collection("users").find_one({"id": int(user_id)})
        except:
            return None
    
    def insert_user(self, user_data):
        """Insert new user"""
        return self.get_collection("users").insert_one(user_data).inserted_id
    
    def update_user(self, user_id, update_data):
        """Update user data"""
        return self.get_collection("users").update_one(
            {"id": int(user_id)},
            {"$set": update_data}
        )
    
    # Item operations
    def find_lost_item_by_claim_code(self, claim_code):
        """Find lost item by claim code"""
        return self.get_collection("lost_items").find_one({"claim_code": claim_code})
    
    def find_found_item_by_claim_code(self, claim_code):
        """Find found item by claim code"""
        return self.get_collection("found_items").find_one({"claim_code": claim_code})
    
    def insert_lost_item(self, item_data):
        """Insert new lost item"""
        return self.get_collection("lost_items").insert_one(item_data).inserted_id
    
    def insert_found_item(self, item_data):
        """Insert new found item"""
        return self.get_collection("found_items").insert_one(item_data).inserted_id
    
    # Claim operations
    def insert_claim_request(self, claim_data):
        """Insert new claim request"""
        return self.get_collection("claim_requests").insert_one(claim_data).inserted_id
    
    def find_claim_request(self, claim_code):
        """Find claim request by claim code"""
        return self.get_collection("claim_requests").find_one({"claim_code": claim_code})
    
    # Activity log operations
    def insert_activity_log(self, log_data):
        """Insert activity log"""
        return self.get_collection("activity_logs").insert_one(log_data).inserted_id
    
    # OTP operations
    def insert_otp_token(self, token_data):
        """Insert OTP token"""
        return self.get_collection("otp_tokens").insert_one(token_data).inserted_id
    
    def find_otp_token(self, token):
        """Find OTP token"""
        return self.get_collection("otp_tokens").find_one({"token": token})


# Global MongoDB instance
_db = MongoDB()

def get_db():
    """Get MongoDB instance"""
    return _db

def init_mongodb(app):
    """Initialize MongoDB with Flask app"""
    if not _db.connect():
        raise Exception("Failed to connect to MongoDB")
    
    _db.create_indexes()
    
    @app.teardown_appcontext
    def close_db(error):
        _db.disconnect()
    
    return _db
