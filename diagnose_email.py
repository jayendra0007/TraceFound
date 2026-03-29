#!/usr/bin/env python3
"""
Email Configuration Diagnostic Tool for TraceFound
Helps identify and fix email sending issues
"""
import sys
import os
import smtplib
from pathlib import Path

# Add project to path
sys.path.insert(0, os.path.dirname(__file__))

def check_env_file():
    """Check if .env file exists"""
    env_path = Path('.env')
    print("\n" + "="*60)
    print("1. Checking .env File")
    print("="*60)
    
    if not env_path.exists():
        print("❌ .env file NOT found!")
        print("\n📋 Instructions:")
        print("   1. Copy .env.example to .env")
        print("   2. Edit .env with your email credentials")
        print("\n   For Gmail:")
        print("   - Generate App Password: https://myaccount.google.com/apppasswords")
        print("   - Use the 16-character password in TRACEFOUND_EMAIL_PASSWORD")
        print("\n   For Brevo/Sendinblue:")
        print("   - Get SMTP key from https://app.brevo.com/settings/smtp")
        print("   - Set TRACEFOUND_SMTP_SERVER=smtp-relay.brevo.com")
        return False
    else:
        print("✅ .env file exists")
        return True

def check_env_variables():
    """Check if required email environment variables are set"""
    print("\n" + "="*60)
    print("2. Checking Environment Variables")
    print("="*60)
    
    required_vars = {
        'TRACEFOUND_EMAIL': 'Sender email address',
        'TRACEFOUND_EMAIL_PASSWORD': 'Email password/SMTP key',
        'TRACEFOUND_SMTP_SERVER': 'SMTP server address',
        'TRACEFOUND_SMTP_PORT': 'SMTP port number',
    }
    
    from dotenv import load_dotenv
    load_dotenv(override=True)
    
    all_set = True
    for var, description in required_vars.items():
        value = os.environ.get(var, '').strip()
        if not value:
            print(f"❌ {var:35} - NOT SET ({description})")
            all_set = False
        else:
            # Mask sensitive data
            if 'PASSWORD' in var or 'KEY' in var:
                masked = value[:4] + '*' * (len(value) - 8) + value[-4:]
                print(f"✅ {var:35} - SET ({masked})")
            else:
                print(f"✅ {var:35} - SET ({value})")
    
    return all_set

def check_smtp_connection():
    """Test SMTP connection"""
    print("\n" + "="*60)
    print("3. Testing SMTP Connection")
    print("="*60)
    
    from dotenv import load_dotenv
    load_dotenv(override=True)
    
    sender_email = os.environ.get('TRACEFOUND_EMAIL', '').strip()
    sender_password = os.environ.get('TRACEFOUND_EMAIL_PASSWORD', '').strip()
    smtp_server = os.environ.get('TRACEFOUND_SMTP_SERVER', 'smtp.gmail.com').strip()
    smtp_port_str = os.environ.get('TRACEFOUND_SMTP_PORT', '587').strip()
    
    if not sender_email or not sender_password:
        print("⚠️  Skipping SMTP test - email credentials not configured")
        return False
    
    try:
        smtp_port = int(smtp_port_str)
    except ValueError:
        print(f"❌ Invalid SMTP port: {smtp_port_str}")
        return False
    
    print(f"Testing connection to {smtp_server}:{smtp_port}...")
    
    try:
        if smtp_port == 465:
            print("  Using SSL connection...")
            with smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=10) as server:
                print("✅ SMTP SSL connection established")
                print("  Attempting login...")
                server.login(sender_email, sender_password)
                print("✅ Authentication successful!")
                return True
        else:
            print("  Using TLS connection...")
            with smtplib.SMTP(smtp_server, smtp_port, timeout=10) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                print("✅ SMTP TLS connection established")
                print("  Attempting login...")
                server.login(sender_email, sender_password)
                print("✅ Authentication successful!")
                return True
                
    except smtplib.SMTPAuthenticationError:
        print("❌ Authentication Failed!")
        if 'gmail.com' in smtp_server.lower():
            print("   For Gmail: Use App Password, not your regular password")
            print("   Get it from: https://myaccount.google.com/apppasswords")
        else:
            print("   Check your email and password")
        return False
    except smtplib.SMTPConnectError as e:
        print(f"❌ Connection Failed: {e}")
        print("   Check SMTP server address and network connection")
        return False
    except TimeoutError:
        print(f"❌ Connection Timeout")
        print("   The server is not responding. Check firewall settings.")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def check_password_reset_token_table():
    """Check if password_reset_tokens table exists"""
    print("\n" + "="*60)
    print("4. Checking Password Reset Table")
    print("="*60)
    
    try:
        sys.path.insert(0, os.path.dirname(__file__))
        from backend.sqlite_wrapper import SQLiteWrapper
        
        db = SQLiteWrapper()
        
        # Try to get a token (will fail if table doesn't exist, that's okay)
        try:
            # Check if table exists by querying
            result = db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='password_reset_tokens'"
            ).fetchone()
            
            if result:
                print("✅ password_reset_tokens table exists")
                
                # Check schema
                columns = db.execute("PRAGMA table_info(password_reset_tokens)").fetchall()
                print("\n   Table columns:")
                for col in columns:
                    print(f"   - {col[1]} ({col[2]})")
                return True
            else:
                print("❌ password_reset_tokens table NOT found")
                print("   The password reset system may not be initialized")
                return False
        except Exception as e:
            print(f"❌ Error checking table: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

def send_test_email():
    """Send a test email"""
    print("\n" + "="*60)
    print("5. Sending Test Email")
    print("="*60)
    
    from dotenv import load_dotenv
    load_dotenv(override=True)
    
    from backend.email_utils import EmailSender
    
    test_email = input("\nEnter email address to test with (or press Enter to skip): ").strip()
    
    if not test_email:
        print("⚠️  Skipping test email")
        return
    
    print(f"\nSending test email to {test_email}...")
    
    success, error = EmailSender.send(
        to_email=test_email,
        subject='TraceFound - Email Configuration Test',
        html_body="""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <div style="max-width: 600px; margin: 20px auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
                    <h2>Email Configuration Test</h2>
                    <p>If you received this email, your TraceFound email system is working correctly!</p>
                    <p>You can now use the following features:</p>
                    <ul>
                        <li>Password reset emails</li>
                        <li>Item notifications</li>
                        <li>OTP verification</li>
                        <li>Matching alerts</li>
                    </ul>
                    <p style="margin-top: 30px; color: #999; font-size: 12px;">
                        This is an automated test email from TraceFound
                    </p>
                </div>
            </body>
        </html>
        """
    )
    
    if success:
        print("✅ Test email sent successfully!")
        print(f"   Check {test_email} for the email")
    else:
        print(f"❌ Failed to send test email: {error}")

def main():
    """Run all diagnostics"""
    print("\n" + "#"*60)
    print("# TraceFound Email Configuration Diagnostic")
    print("#"*60)
    
    results = {
        '.env file': check_env_file(),
        'Environment Variables': check_env_variables(),
        'SMTP Connection': check_smtp_connection(),
        'Password Reset Table': check_password_reset_token_table(),
    }
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    all_pass = all(results.values())
    
    for check, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {check}")
    
    if all_pass:
        print("\n✅ All checks passed! Email system is ready.")
        send_test_email()
    else:
        print("\n❌ Some checks failed. Please fix the issues above.")
        print("\nCommon fixes:")
        print("1. Create .env file (copy from .env.example)")
        print("2. Add email credentials to .env")
        print("3. For Gmail: Use 16-character App Password")
        print("4. Test SMTP connection")
    
    print("\n" + "#"*60 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nDiagnostic cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
