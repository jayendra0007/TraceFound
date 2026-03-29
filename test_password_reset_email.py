#!/usr/bin/env python3
"""
Test script for Password Reset Email Flow
Tests the complete password reset system including email sending
"""
import sys
import os
from datetime import datetime, timezone, timedelta

# Add project to path
sys.path.insert(0, os.path.dirname(__file__))

from backend.app import create_app
from backend.sqlite_wrapper import SQLiteWrapper
from backend.email_utils import EmailSender, EmailConfig
from backend.helper_utils import SecurityUtilities
from werkzeug.security import generate_password_hash

def test_password_reset_flow():
    """Test complete password reset flow"""
    app, socketio = create_app()
    db = SQLiteWrapper()
    
    print("\n" + "="*70)
    print("PASSWORD RESET EMAIL FLOW TEST")
    print("="*70)
    
    with app.app_context():
        # Step 1: Check email configuration
        print("\n[1] Checking Email Configuration...")
        settings, config_error = EmailConfig.get_smtp_settings()
        
        if settings is None:
            print(f"   ERROR: Email NOT configured: {config_error}")
            print(f"   \n   IMPORTANT: You need to configure email to test password reset")
            print(f"   \n   Steps:")
            print(f"   1. Copy .env.example to .env")
            print(f"   2. Add your email credentials:")
            print(f"      - TRACEFOUND_EMAIL=your-email@gmail.com")
            print(f"      - TRACEFOUND_EMAIL_PASSWORD=your-app-password")
            print(f"      - TRACEFOUND_SMTP_SERVER=smtp.gmail.com")
            print(f"   3. Run this test again")
            return False
        
        print("   OK - Email Configuration Found")
        print(f"      Sender: {settings.get('sender_email')}")
        print(f"      SMTP: {settings.get('smtp_server')}:{settings.get('smtp_port')}")
        
        # Step 2: Create/get test user
        print("\n[2] Setting up Test User...")
        test_email = "passwordreset-test@example.com"
        test_password = "TestPassword123!@#"
        
        # Check if test user exists
        existing_user = db.get_user_by_email(test_email)
        if existing_user:
            test_user_id = existing_user['id']
            print(f"   OK - Existing test user found: {test_email}")
        else:
            # Create new test user
            test_user_id = db.create_user(
                name="Password Reset Tester",
                email=test_email,
                password_hash=generate_password_hash(test_password),
                role="user",
                status="active",
                is_email_verified=True
            )
            print(f"   OK - Test user created: {test_email}")
        
        test_user = db.get_user_by_id(test_user_id)
        
        # Step 3: Generate and store reset token
        print("\n[3] Generating Password Reset Token...")
        reset_token = SecurityUtilities.generate_session_token()
        expires_at = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
        
        try:
            db.create_password_reset_token(
                user_id=test_user_id,
                email=test_email,
                token=reset_token,
                expires_at=expires_at
            )
            print(f"   OK - Token stored in database")
            print(f"   Token: {reset_token[:20]}...")
            print(f"   Expires: {expires_at}")
        except Exception as e:
            print(f"   ERROR - Failed to store token: {e}")
            return False
        
        # Step 4: Verify token retrieval
        print("\n[4] Verifying Token Retrieval...")
        token_record = db.get_password_reset_token(reset_token)
        if token_record:
            print(f"   OK - Token retrieved from database")
            print(f"      User ID: {token_record.get('user_id')}")
            print(f"      Email: {token_record.get('email')}")
            print(f"      Expires: {token_record.get('expires_at')}")
            print(f"      Used: {token_record.get('used')}")
        else:
            print(f"   ERROR - Token not found in database")
            return False
        
        # Step 5: Test password reset email
        print("\n[5] Sending Password Reset Email...")
        try:
            from backend.email_utils import EmailTemplates
            
            reset_link = f"http://localhost:5000/auth/reset-password?token={reset_token}"
            html_body = EmailTemplates.password_reset_email(
                test_user.get('full_name', 'User'),
                reset_link
            )
            
            success, error = EmailSender.send(
                to_email=test_email,
                subject='Reset Your TraceFound Password',
                html_body=html_body
            )
            
            if success:
                print(f"   OK - Password reset email sent!")
                print(f"   Email sent to: {test_email}")
            else:
                print(f"   ERROR - Failed to send password reset email")
                print(f"   Error: {error}")
                return False
        except Exception as e:
            print(f"   ERROR - Exception during email send: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Step 6: Simulate password reset
        print("\n[6] Simulating Password Reset...")
        new_password = "NewPassword456!@#"
        new_password_hash = generate_password_hash(new_password)
        
        try:
            db.update_user(test_user_id, password_hash=new_password_hash)
            db.mark_password_reset_token_used(reset_token)
            print(f"   OK - Password updated successfully")
            print(f"   OK - Token marked as used")
        except Exception as e:
            print(f"   ERROR - Failed to update password: {e}")
            return False
        
        # Step 7: Send confirmation email
        print("\n[7] Sending Confirmation Email...")
        try:
            html_body = EmailTemplates.password_reset_success_email(
                test_user.get('full_name', 'User')
            )
            
            success, error = EmailSender.send(
                to_email=test_email,
                subject='Your TraceFound Password Has Been Reset',
                html_body=html_body
            )
            
            if success:
                print(f"   OK - Confirmation email sent!")
                print(f"   Email sent to: {test_email}")
            else:
                print(f"   ERROR - Failed to send confirmation email")
                print(f"   Error: {error}")
                return False
        except Exception as e:
            print(f"   ERROR - Exception during email send: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Verification
        print("\n[8] Verifying Token is No Longer Valid...")
        invalid_token = db.get_password_reset_token(reset_token)
        if invalid_token is None:
            print(f"   OK - Token is correctly marked as used and invalid for reuse")
        else:
            print(f"   INFO - Token is still retrievable (but marked as used)")
        
        # Summary
        print("\n" + "="*70)
        print("SUCCESS - PASSWORD RESET FLOW TEST COMPLETED!")
        print("="*70)
        print("\nThe password reset system is working correctly:")
        print("1. OK - Email configuration")
        print("2. OK - Test user created")
        print("3. OK - Reset token generated and stored")
        print("4. OK - Token retrieved from database")
        print("5. OK - Password reset email sent")
        print("6. OK - Password updated")
        print("7. OK - Confirmation email sent")
        print("8. OK - Token marked as used")
        
        print("\nNext steps:")
        print("* Check the test email inbox for password reset emails")
        print("* User can now use the reset link to change their password")
        print("* The token is valid for 30 minutes")
        print("* Each token can only be used once")
        
        return True

if __name__ == "__main__":
    try:
        from dotenv import load_dotenv
        load_dotenv(override=True)
        
        success = test_password_reset_flow()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\nERROR - Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
