#!/usr/bin/env python3
"""
Quick test script to verify MongoDB connection and run migration.
Usage: python test_mongodb_and_migrate.py
"""

import os
import sys
import subprocess
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))


def check_mongodb_running():
    """Check if MongoDB is running"""
    print("\n" + "="*60)
    print("CHECKING MONGODB CONNECTION...")
    print("="*60)
    
    try:
        from pymongo import MongoClient
        
        uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        client = MongoClient(uri, serverSelectionTimeoutMS=3000)
        client.admin.command('ping')
        client.close()
        print("✅ MongoDB is running and accessible")
        print(f"   URI: {uri}")
        return True
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        print("\nTo fix:")
        print("1. Install MongoDB: https://www.mongodb.com/try/download/community")
        print("2. Start MongoDB service")
        print("3. Or set MONGODB_URI environment variable for MongoDB Atlas")
        return False


def setup_env_file():
    """Create .env file if it doesn't exist"""
    env_file = Path(__file__).parent / ".env"
    
    if env_file.exists():
        print("\n✅ .env file already exists")
        return
    
    print("\n" + "="*60)
    print("CREATING .env FILE...")
    print("="*60)
    
    env_content = """# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=tracefound

# Flask Configuration
FLASK_SECRET=your-secret-key-change-this
FLASK_DEBUG=False

# Email Configuration (Optional)
TRACEFOUND_EMAIL=your_email@gmail.com
TRACEFOUND_EMAIL_PASSWORD=your_app_password
TRACEFOUND_SMTP_SERVER=smtp.gmail.com
TRACEFOUND_SMTP_PORT=587
"""
    
    with open(env_file, 'w') as f:
        f.write(env_content)
    
    print(f"✅ Created .env file at {env_file}")
    print("   Edit this file with your MongoDB and email settings")


def run_migration():
    """Run the migration script"""
    print("\n" + "="*60)
    print("RUNNING MIGRATION SCRIPT...")
    print("="*60)
    
    migration_script = Path(__file__).parent / "backend" / "migrate_sqlite_to_mongodb.py"
    
    if not migration_script.exists():
        print(f"❌ Migration script not found: {migration_script}")
        return False
    
    try:
        result = subprocess.run(
            [sys.executable, str(migration_script)],
            cwd=str(Path(__file__).parent),
            capture_output=False
        )
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Error running migration: {e}")
        return False


def test_import():
    """Test if MongoDB helpers can be imported"""
    print("\n" + "="*60)
    print("TESTING IMPORTS...")
    print("="*60)
    
    try:
        from mongo_db import MongoDBConnection
        from mongodb_helper import MongoDB
        print("✅ Successfully imported MongoDB modules")
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False


def main():
    """Main execution"""
    print("\n" + "="*80)
    print("TraceFound - SQLite to MongoDB Migration Setup & Test")
    print("="*80)
    
    # Step 1: Create .env file
    setup_env_file()
    
    # Step 2: Check MongoDB is running
    if not check_mongodb_running():
        print("\n❌ MongoDB is not running. Please start it and try again.")
        return False
    
    # Step 3: Test imports
    if not test_import():
        print("\n❌ Failed to import MongoDB modules")
        return False
    
    # Step 4: Run migration
    print("\nProceed with migration? (y/n): ", end="")
    if input().lower() != 'y':
        print("Migration cancelled")
        return False
    
    if run_migration():
        print("\n" + "="*80)
        print("✅ MIGRATION COMPLETED SUCCESSFULLY!")
        print("="*80)
        print("\nNext steps:")
        print("1. Update your app.py to use MongoDB instead of SQLite")
        print("2. Replace: from backend.sqlite_db import SQLiteConnection")
        print("   With:    from backend.mongo_db import MongoDBConnection")
        print("3. Run: python app.py")
        print("\nSee MONGODB_MIGRATION_GUIDE.md for detailed instructions")
        return True
    else:
        print("\n" + "="*80)
        print("❌ MIGRATION FAILED")
        print("="*80)
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
