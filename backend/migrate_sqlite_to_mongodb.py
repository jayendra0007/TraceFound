"""
Migration Script: SQLite → MongoDB

Migrates all data from SQLite database to MongoDB.
Handles data transformation and ensures data integrity.
"""

import sqlite3
import os
import sys
import logging
from datetime import datetime
from pathlib import Path
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError
from bson import ObjectId

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SQLiteToMongoMigration:
    """Handles migration from SQLite to MongoDB"""
    
    def __init__(self, sqlite_path: str, mongodb_uri: str, db_name: str):
        """
        Initialize migration
        
        Args:
            sqlite_path: Path to SQLite database file
            mongodb_uri: MongoDB connection URI
            db_name: Target MongoDB database name
        """
        self.sqlite_path = sqlite_path
        self.mongodb_uri = mongodb_uri
        self.db_name = db_name
        
        self.sqlite_conn = None
        self.mongo_client = None
        self.mongo_db = None
        self.migration_stats = {
            'total_tables': 0,
            'total_records': 0,
            'tables_migrated': {},
            'errors': []
        }
    
    def connect(self) -> bool:
        """Establish connections to both databases"""
        try:
            # Connect to SQLite
            if not os.path.exists(self.sqlite_path):
                logger.error(f"❌ SQLite file not found: {self.sqlite_path}")
                return False
            
            self.sqlite_conn = sqlite3.connect(self.sqlite_path)
            self.sqlite_conn.row_factory = sqlite3.Row
            logger.info(f"✅ Connected to SQLite: {self.sqlite_path}")
            
            # Connect to MongoDB
            self.mongo_client = MongoClient(
                self.mongodb_uri,
                serverSelectionTimeoutMS=5000,
                retryWrites=True
            )
            # Test MongoDB connection
            self.mongo_client.admin.command('ping')
            self.mongo_db = self.mongo_client[self.db_name]
            logger.info(f"✅ Connected to MongoDB: {self.db_name}")
            
            return True
        except Exception as e:
            logger.error(f"❌ Connection error: {e}")
            return False
    
    def get_sqlite_tables(self) -> list:
        """Get all table names from SQLite"""
        try:
            cursor = self.sqlite_conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall() if row[0] != 'sqlite_sequence']
            logger.info(f"Found {len(tables)} tables: {tables}")
            return tables
        except Exception as e:
            logger.error(f"Error fetching tables: {e}")
            return []
    
    def migrate_table(self, table_name: str) -> bool:
        """
        Migrate a single table from SQLite to MongoDB
        
        Args:
            table_name: Name of the table to migrate
            
        Returns:
            True if successful, False otherwise
        """
        try:
            cursor = self.sqlite_conn.cursor()
            cursor.execute(f"SELECT * FROM {table_name}")
            rows = cursor.fetchall()
            
            if not rows:
                logger.warning(f"⚠️  Table '{table_name}' is empty")
                self.migration_stats['tables_migrated'][table_name] = 0
                return True
            
            # Get column names
            column_names = [description[0] for description in cursor.description]
            
            # Convert rows to dictionaries and insert into MongoDB
            documents = []
            for row in rows:
                doc = {}
                for i, col_name in enumerate(column_names):
                    value = row[i]
                    
                    # Convert SQLite 'id' column to MongoDB '_id'
                    if col_name == 'id':
                        doc['_id'] = ObjectId() if value is None else value
                    else:
                        doc[col_name] = value
                
                documents.append(doc)
            
            # Insert into MongoDB
            if documents:
                collection = self.mongo_db[table_name]
                
                # Drop existing collection to avoid duplicates
                collection.drop()
                
                result = collection.insert_many(documents, ordered=False)
                
                self.migration_stats['tables_migrated'][table_name] = len(result.inserted_ids)
                self.migration_stats['total_records'] += len(result.inserted_ids)
                
                logger.info(f"✅ Migrated table '{table_name}': {len(result.inserted_ids)} documents")
                return True
            
        except DuplicateKeyError as e:
            logger.warning(f"⚠️  Duplicate key error in {table_name}: {e}")
            self.migration_stats['tables_migrated'][table_name] = len(documents)
            return True  # Continue migration despite duplicates
        except Exception as e:
            error_msg = f"Error migrating table '{table_name}': {e}"
            logger.error(f"❌ {error_msg}")
            self.migration_stats['errors'].append(error_msg)
            return False
    
    def create_indexes(self):
        """Create indexes in MongoDB for performance"""
        try:
            logger.info("Creating MongoDB indexes...")
            
            # Users collection indexes
            self.mongo_db.users.create_index([("email", 1)], unique=True, sparse=True)
            self.mongo_db.users.create_index([("status", 1)])
            self.mongo_db.users.create_index([("role", 1)])
            
            # Lost items indexes
            self.mongo_db.lost_items.create_index([("claim_code", 1)], sparse=True)
            self.mongo_db.lost_items.create_index([("user_id", 1)])
            self.mongo_db.lost_items.create_index([("status", 1)])
            self.mongo_db.lost_items.create_index([("category", 1)])
            self.mongo_db.lost_items.create_index([("reported_at", -1)])
            
            # Found items indexes
            self.mongo_db.found_items.create_index([("claim_code", 1)], sparse=True)
            self.mongo_db.found_items.create_index([("user_id", 1)])
            self.mongo_db.found_items.create_index([("status", 1)])
            self.mongo_db.found_items.create_index([("category", 1)])
            self.mongo_db.found_items.create_index([("reported_at", -1)])
            
            # Claim requests indexes
            self.mongo_db.claim_requests.create_index([("claim_code", 1)], unique=True, sparse=True)
            self.mongo_db.claim_requests.create_index([("status", 1)])
            self.mongo_db.claim_requests.create_index([("submitted_at", -1)])
            self.mongo_db.claim_requests.create_index([("user_id", 1)])
            
            # Activity logs indexes
            self.mongo_db.activity_logs.create_index([("user_id", 1)])
            self.mongo_db.activity_logs.create_index([("timestamp", -1)])
            self.mongo_db.activity_logs.create_index([("action", 1)])
            
            # OTP tokens indexes
            self.mongo_db.otp_tokens.create_index([("user_id", 1)])
            self.mongo_db.otp_tokens.create_index([("token", 1)])
            self.mongo_db.otp_tokens.create_index([("expires_at", 1)], expireAfterSeconds=0)
            
            logger.info("✅ Indexes created successfully")
        except Exception as e:
            logger.warning(f"⚠️  Error creating indexes: {e}")
    
    def run(self) -> bool:
        """Execute full migration"""
        try:
            logger.info("=" * 60)
            logger.info("Starting SQLite → MongoDB Migration")
            logger.info("=" * 60)
            
            # Connect to databases
            if not self.connect():
                return False
            
            # Get tables
            tables = self.get_sqlite_tables()
            self.migration_stats['total_tables'] = len(tables)
            
            if not tables:
                logger.error("No tables found in SQLite")
                return False
            
            # Migrate each table
            successful_migrations = 0
            for table_name in tables:
                if self.migrate_table(table_name):
                    successful_migrations += 1
            
            # Create indexes
            self.create_indexes()
            
            # Print summary
            self.print_summary(successful_migrations, len(tables))
            
            return successful_migrations == len(tables)
        
        except Exception as e:
            logger.error(f"❌ Migration failed: {e}")
            return False
        
        finally:
            self.cleanup()
    
    def print_summary(self, successful: int, total: int):
        """Print migration summary"""
        logger.info("\n" + "=" * 60)
        logger.info("MIGRATION SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Total tables: {total}")
        logger.info(f"Successfully migrated: {successful}/{total}")
        logger.info(f"Total documents migrated: {self.migration_stats['total_records']}")
        
        if self.migration_stats['tables_migrated']:
            logger.info("\nTable details:")
            for table, count in self.migration_stats['tables_migrated'].items():
                logger.info(f"  - {table}: {count} documents")
        
        if self.migration_stats['errors']:
            logger.info("\nErrors encountered:")
            for error in self.migration_stats['errors']:
                logger.info(f"  - {error}")
        
        logger.info("=" * 60 + "\n")
    
    def cleanup(self):
        """Close database connections"""
        try:
            if self.sqlite_conn:
                self.sqlite_conn.close()
            if self.mongo_client:
                self.mongo_client.close()
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


def main():
    """Main migration entry point"""
    # Configuration
    sqlite_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "instance",
        "tracefound.db"
    )
    
    mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("MONGODB_DB_NAME", "tracefound")
    
    # Run migration
    migration = SQLiteToMongoMigration(sqlite_path, mongodb_uri, db_name)
    success = migration.run()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
