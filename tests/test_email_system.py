#!/usr/bin/env python3
"""
Test script to verify email notifications work
"""
import sys
import os

# Add project to path
sys.path.insert(0, os.path.dirname(__file__))

from backend.app import create_app
from backend.sqlite_wrapper import SQLiteWrapper

def test_email_functionality():
    """Test email sending for item reports"""
    
    app = create_app()
    db = SQLiteWrapper()
    
    with app.app_context():
        from backend.app import _send_item_report_confirmation_email, _get_email_settings
        
        # Check if email is configured
        email_settings, config_error = _get_email_settings()
        
        if email_settings is None:
            print(f"❌ Email Configuration Error: {config_error}")
            return False
        
        print("✅ Email Configuration Found:")
        print(f"   - Sender Email: {email_settings.get('sender_email')}")
        print(f"   - SMTP Server: {email_settings.get('smtp_server')}:{email_settings.get('smtp_port')}")
        print()
        
        # Get a test user
        test_user = db.get_user_by_email("testuser@gmail.com")
        
        if not test_user:
            print("⚠️ No test user found at testuser@gmail.com")
            print("   Creating test user for demonstration...")
            from werkzeug.security import generate_password_hash
            user_id = db.create_user(
                name="Test User",
                email="testuser@gmail.com",
                password_hash=generate_password_hash("testpass123"),
                role="user",
                status="active",
                is_email_verified=True
            )
            test_user = db.get_user_by_id(user_id)
            print(f"✅ Test user created: {test_user.get('email')}")
        
        print()
        print("📧 Testing Item Report Email...")
        
        # Test the email function (won't actually send if credentials are incorrect, but will log what happens)
        result = _send_item_report_confirmation_email(
            user_email=test_user.get("email"),
            user_name=test_user.get("name"),
            item_name="Test iPhone",
            item_type="lost",
            claim_code="ABC123XYZ",
            location="Campus Library",
            category="electronics"
        )
        
        if result[0]:  # _send_email returns (success, error_message)
            print("✅ Item Report Email would be sent successfully!")
            return True
        else:
            print(f"❌ Email sending failed: {result[1]}")
            return False

if __name__ == "__main__":
    success = test_email_functionality()
    sys.exit(0 if success else 1)
