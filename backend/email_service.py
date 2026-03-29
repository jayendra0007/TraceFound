import smtplib
import secrets
import os
import resend
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(override=True)

# Initialize Resend API
resend.api_key = os.environ.get("RESEND_API_KEY", "")

# Gmail configuration - read from environment variables
EMAIL_FROM = os.environ.get("TRACEFOUND_EMAIL", "tracefoundofficial@gmail.com")
EMAIL_PASS = os.environ.get("TRACEFOUND_EMAIL_PASSWORD", "").strip()
RESEND_FROM = os.environ.get("RESEND_FROM_EMAIL", "onboarding@resend.dev")
SMTP_SERVER = os.environ.get("TRACEFOUND_SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("TRACEFOUND_SMTP_PORT", "587"))

def generate_token():
    return secrets.token_hex(32)

def send_welcome_email(user_name, user_email):
    """
    Send a welcome email to a new user using Resend
    
    Args:
        user_name: Full name of the user
        user_email: Email address of the user
    
    Returns:
        dict: Response from Resend API
    """
    try:
        # Load the HTML template
        template_path = Path(__file__).parent.parent / "frontend" / "templates" / "emails" / "welcome_email.html"
        
        with open(template_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        
        # Replace {{name}} with actual user name
        html_content = html_content.replace("{{name}}", user_name)

        params = {
            "from": RESEND_FROM,
            "to": [user_email],
            "subject": f"Welcome to TraceFound, {user_name}! 🎉",
            "html": html_content,
        }

        response = resend.Emails.send(params)
        return response
    except Exception as e:
        print(f"Error sending welcome email: {e}")
        return {"error": str(e)}

def send_verification_email(to_email, token):
    link = f"http://127.0.0.1:5000/verify-email?token={token}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Verify your email - TraceFound"
    msg["From"]    = EMAIL_FROM
    msg["To"]      = to_email

    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto">
      <h2 style="color:#4F46E5">Welcome to TraceFound!</h2>
      <p>Click the button below to verify your email address.</p>
      <a href="{link}" style="display:inline-block;background:#4F46E5;color:white;
         padding:12px 28px;border-radius:8px;text-decoration:none;font-size:16px;
         margin:16px 0">Verify my email</a>
      <p style="color:#888;font-size:13px">This link expires in 24 hours.</p>
      <p style="color:#888;font-size:12px">If you didn't register, ignore this email.</p>
    </div>
    """
    msg.attach(MIMEText(html, "html"))

    try:
        if not EMAIL_FROM or not EMAIL_PASS:
            print(f"⚠️ Email not configured - skipping verification email send")
            return False
        
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as s:
            s.starttls()
            s.login(EMAIL_FROM, EMAIL_PASS)
            s.sendmail(EMAIL_FROM, to_email, msg.as_string())
        return True
    except Exception as e:
        print(f"❌ Error sending verification email: {e}")
        return False

def send_item_report_email(user_name, user_email, item_name, item_type, claim_code, location, category):
    """
    Send confirmation email when user reports a lost or found item
    
    Args:
        user_name: Full name of the user
        user_email: Email address of the user
        item_name: Name of the item
        item_type: "lost" or "found"
        claim_code: Claim code for the item
        location: Location where item was lost/found
        category: Item category
    """
    try:
        item_type_display = "Lost Item" if item_type == "lost" else "Found Item"
        
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;background:#f9fafb;padding:20px;border-radius:8px">
          <div style="background:white;padding:30px;border-radius:8px;box-shadow:0 2px 4px rgba(0,0,0,0.1)">
            <h2 style="color:#4F46E5;margin-top:0">Your {item_type_display} Report - TraceFound</h2>
            
            <p style="color:#333;font-size:16px">Hi <strong>{user_name}</strong>,</p>
            
            <p style="color:#666;font-size:14px">Thank you for reporting your {item_type_display.lower()} on TraceFound! We've received your report and will help you find it.</p>
            
            <div style="background:#F3F4F6;padding:20px;border-radius:8px;margin:20px 0;border-left:4px solid #4F46E5">
              <h3 style="color:#4F46E5;margin-top:0">Item Details</h3>
              <p style="margin:8px 0"><strong>Item Name:</strong> {item_name}</p>
              <p style="margin:8px 0"><strong>Category:</strong> {category.title()}</p>
              <p style="margin:8px 0"><strong>Location:</strong> {location}</p>
              <p style="margin:8px 0"><strong>Type:</strong> {item_type_display}</p>
              <p style="margin:8px 0"><strong>Claim Code:</strong> <span style="background:#4F46E5;color:white;padding:4px 8px;border-radius:4px;font-weight:bold">{claim_code}</span></p>
            </div>
            
            <div style="background:#FEF3C7;padding:15px;border-radius:8px;border-left:4px solid #F59E0B;margin:20px 0">
              <p style="margin:0;color:#92400E;font-size:14px"><strong>⚠️ Important:</strong> Save your claim code - you'll need it when communicating about this item.</p>
            </div>
            
            <p style="color:#666;font-size:14px;margin-top:20px">Browse other items or manage your reports on TraceFound:</p>
            <a href="http://127.0.0.1:5000/browse" style="display:inline-block;background:#4F46E5;color:white;padding:12px 28px;border-radius:8px;text-decoration:none;font-weight:bold;margin:10px 0">Browse Items</a>
            
            <p style="color:#999;font-size:12px;margin-top:30px;border-top:1px solid #E5E7EB;padding-top:20px">
              This is an automated message from TraceFound. Please do not reply to this email.
            </p>
          </div>
        </div>
        """
        
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"Your {item_type_display} Report Confirmed - TraceFound"
        msg["From"] = EMAIL_FROM
        msg["To"] = user_email
        msg.attach(MIMEText(html, "html"))
        
        # Check if email credentials are configured
        if not EMAIL_FROM or not EMAIL_PASS:
            print(f"⚠️ Email not configured - skipping email send")
            return False
        
        try:
            with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as s:
                s.starttls()
                s.login(EMAIL_FROM, EMAIL_PASS)
                s.sendmail(EMAIL_FROM, user_email, msg.as_string())
            return True
        except smtplib.SMTPAuthenticationError as auth_error:
            print(f"❌ Email authentication failed: {auth_error}")
            print(f"Check your TRACEFOUND_EMAIL and TRACEFOUND_EMAIL_PASSWORD in .env")
            return False
        except Exception as e:
            print(f"❌ Error sending item report email: {e}")
            return False
    except Exception as e:
        print(f"Error preparing item report email: {e}")
        return False