#!/usr/bin/env python3
"""
Quick test to verify MongoDB integration is working
"""

import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

def test_mongodb_app():
    """Test MongoDB connection from app context"""
    print("\n" + "="*60)
    print("TESTING MONGODB INTEGRATION WITH APP")
    print("="*60)
    
    try:
        from mongo_db import MongoDBConnection
        
        # Connect to MongoDB
        db = MongoDBConnection()
        
        # Test basic queries
        print(f"\n✅ MongoDB Connection: {db._db is not None}")
        
        # Count documents
        user_count = db.db.users.count_documents({})
        print(f"✅ Users in MongoDB: {user_count}")
        
        # Get first user
        user = db.db.users.find_one({})
        if user:
            print(f"✅ First user: {user.get('email', 'N/A')}")
        
        # Count items
        lost_count = db.db.lost_items.count_documents({})
        found_count = db.db.found_items.count_documents({})
        claims_count = db.db.claim_requests.count_documents({})
        
        print(f"✅ Lost Items: {lost_count}")
        print(f"✅ Found Items: {found_count}")
        print(f"✅ Claims: {claims_count}")
        
        print("\n" + "="*60)
        print("✅ ALL TESTS PASSED!")
        print("="*60)
        print("\nYour app is ready to use MongoDB!")
        print("Next: Run 'python app.py' to start the Flask app")
        return True
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_mongodb_app()
    sys.exit(0 if success else 1)
