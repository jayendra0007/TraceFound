#!/usr/bin/env python3
"""
Migrate SQLite database to MongoDB
Reads from instance/tracefound.db and writes to MongoDB Atlas
"""

import os
import sqlite3
from datetime import datetime
from dotenv import load_dotenv
import sys

load_dotenv()

def migrate_to_mongodb():
    """Migrate SQLite data to MongoDB"""
    
    # MongoDB connection string from .env or hardcoded
    MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb+srv://user:password@cluster.mongodb.net/?retryWrites=true&w=majority')
    MONGODB_DB = os.getenv('MONGODB_DB_NAME', 'tracefound')
    
    print(f"🔄 MongoDB Connection String: {MONGODB_URI[:50]}...")
    print(f"📦 Database Name: {MONGODB_DB}")
    print()
    
    try:
        from pymongo import MongoClient
    except ImportError:
        print("❌ PyMongo not installed!")
        print("   Run: pip install pymongo==4.6.1")
        return False
    
    # Connect to SQLite
    print("📂 Connecting to SQLite database...")
    sqlite_db_path = 'instance/tracefound.db'
    
    if not os.path.exists(sqlite_db_path):
        print(f"❌ SQLite database not found at {sqlite_db_path}")
        return False
    
    sqlite_conn = sqlite3.connect(sqlite_db_path)
    sqlite_conn.row_factory = sqlite3.Row
    cursor = sqlite_conn.cursor()
    print("✅ Connected to SQLite")
    print()
    
    # Connect to MongoDB
    print("📡 Connecting to MongoDB Atlas...")
    try:
        mongo_client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        # Test connection
        mongo_client.admin.command('ping')
        mongo_db = mongo_client[MONGODB_DB]
        print("✅ Connected to MongoDB")
    except Exception as e:
        print(f"❌ Failed to connect to MongoDB: {e}")
        print("\n⚠️  Check your MONGODB_URI in .env file")
        print("   Format: mongodb+srv://username:password@cluster.mongodb.net/")
        return False
    
    print()
    
    # Map of SQLite tables to MongoDB collections
    tables = [
        'users',
        'lost_items',
        'found_items',
        'claim_requests',
        'activity_logs',
        'otp_tokens'
    ]
    
    total_records = 0
    
    for table in tables:
        try:
            # Check if table exists
            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
            if not cursor.fetchone():
                print(f"⏭️  Table '{table}' not found in SQLite (skipping)")
                continue
            
            # Get data from SQLite
            cursor.execute(f"SELECT * FROM {table}")
            rows = cursor.fetchall()
            
            if not rows:
                print(f"⏭️  Table '{table}' is empty (0 records)")
                continue
            
            # Convert rows to dictionaries
            col_names = [description[0] for description in cursor.description]
            documents = []
            
            for row in rows:
                doc = {}
                for i, col in enumerate(col_names):
                    value = row[i]
                    # Convert timestamps to datetime objects for proper MongoDB storage
                    if col in ['created_at', 'reported_at', 'submitted_at', 'reviewed_at', 'last_seen']:
                        if isinstance(value, str) and value:
                            try:
                                doc[col] = datetime.fromisoformat(value.replace('Z', '+00:00'))
                            except:
                                doc[col] = value
                        else:
                            doc[col] = value
                    else:
                        doc[col] = value
                documents.append(doc)
            
            # Clear existing collection (optional - comment out to append)
            mongo_collection = mongo_db[table]
            mongo_collection.delete_many({})
            
            # Insert into MongoDB
            if documents:
                result = mongo_collection.insert_many(documents)
                count = len(result.inserted_ids)
                total_records += count
                print(f"✅ '{table}': {count} records migrated")
                
                # Create indexes for better performance
                if table == 'users':
                    mongo_collection.create_index('email', unique=True)
                elif table == 'lost_items':
                    mongo_collection.create_index('status')
                    mongo_collection.create_index('category')
                elif table == 'found_items':
                    mongo_collection.create_index('status')
                    mongo_collection.create_index('category')
                elif table == 'claim_requests':
                    mongo_collection.create_index('status')
                    mongo_collection.create_index('claim_code', unique=True)
            
        except Exception as e:
            print(f"❌ Error migrating '{table}': {e}")
            continue
    
    print()
    print("=" * 60)
    print(f"✅ MIGRATION COMPLETE!")
    print(f"📊 Total records migrated: {total_records}")
    print("=" * 60)
    print()
    print("🎯 Next steps:")
    print("1. Open MongoDB Compass")
    print("2. Connect with your connection string")
    print("3. Browse to database: tracefound")
    print("4. View your collections and data")
    print()
    print("📝 To use MongoDB in your app, update backend/app.py to use MongoDB")
    print("   or set TRACEFOUND_USE_MONGODB=true in .env")
    
    sqlite_conn.close()
    mongo_client.close()
    return True

if __name__ == "__main__":
    success = migrate_to_mongodb()
    sys.exit(0 if success else 1)
