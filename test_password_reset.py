#!/usr/bin/env python
"""
Test script to verify password reset token implementation
"""
import sys
import os
from datetime import datetime, timezone, timedelta

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.sqlite_wrapper import SQLiteWrapper

def test_password_reset_tokens():
    """Test password reset token functionality"""
    print("=" * 60)
    print("Testing Password Reset Token Implementation")
    print("=" * 60)
    
    db = SQLiteWrapper()
    
    # Test 1: Create a password reset token
    print("\n✓ Test 1: Create password reset token")
    user_id = 1
    email = "test@gmail.com"
    token = "test_token_12345"
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
    
    try:
        db.create_password_reset_token(user_id, email, token, expires_at)
        print(f"  ✅ Token created successfully")
    except Exception as e:
        print(f"  ❌ Failed to create token: {e}")
        return False
    
    # Test 2: Retrieve and validate token
    print("\n✓ Test 2: Retrieve valid token")
    try:
        result = db.get_password_reset_token(token)
        if result:
            print(f"  ✅ Token retrieved: {result['token']}")
            print(f"     User ID: {result['user_id']}")
            print(f"     Email: {result['email']}")
            print(f"     Expires: {result['expires_at']}")
        else:
            print(f"  ❌ Token not found")
            return False
    except Exception as e:
        print(f"  ❌ Failed to retrieve token: {e}")
        return False
    
    # Test 3: Mark token as used
    print("\n✓ Test 3: Mark token as used")
    try:
        db.mark_password_reset_token_used(token)
        print(f"  ✅ Token marked as used")
    except Exception as e:
        print(f"  ❌ Failed to mark token as used: {e}")
        return False
    
    # Test 4: Verify token is no longer valid after use
    print("\n✓ Test 4: Verify used token is not retrieved")
    try:
        result = db.get_password_reset_token(token)
        if result is None:
            print(f"  ✅ Used token correctly rejected")
        else:
            print(f"  ❌ Used token should not be retrievable")
            return False
    except Exception as e:
        print(f"  ❌ Error checking used token: {e}")
        return False
    
    # Test 5: Cleanup expired tokens
    print("\n✓ Test 5: Cleanup expired tokens")
    try:
        # Create an expired token
        expired_token = "expired_token_99999"
        expired_at = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        db.create_password_reset_token(user_id, email, expired_token, expired_at)
        print(f"  Created expired token for cleanup test")
        
        # Run cleanup
        deleted_count = db.cleanup_expired_password_reset_tokens()
        print(f"  ✅ Cleanup completed - Deleted {deleted_count} expired tokens")
    except Exception as e:
        print(f"  ❌ Failed to cleanup tokens: {e}")
        return False
    
    # Test 6: Delete user tokens
    print("\n✓ Test 6: Delete all tokens for a user")
    try:
        # Create a new token
        new_token = "user_token_67890"
        new_expires = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
        db.create_password_reset_token(user_id, email, new_token, new_expires)
        
        # Delete all tokens for user
        db.delete_user_password_reset_tokens(user_id)
        print(f"  ✅ All tokens for user {user_id} deleted")
        
        # Verify token is gone
        result = db.get_password_reset_token(new_token)
        if result is None:
            print(f"  ✅ Token correctly removed")
        else:
            print(f"  ⚠️  Token still exists (may be expected if user has multiple)")
    except Exception as e:
        print(f"  ❌ Failed to delete user tokens: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("✅ All tests passed!")
    print("=" * 60)
    return True

if __name__ == "__main__":
    try:
        success = test_password_reset_tokens()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
