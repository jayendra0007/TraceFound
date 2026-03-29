# TraceFound Email Messaging System

## Setup

Your project now has a complete email messaging system configured with Brevo/Sendinblue SMTP relay.

### Configuration
Email settings are stored in `.env`:
```
TRACEFOUND_EMAIL=noreply@tracefound.com
TRACEFOUND_EMAIL_PASSWORD=[REDACTED_SMTP_KEY - Use your own Sendinblue key]
TRACEFOUND_SMTP_SERVER=smtp-relay.brevo.com
TRACEFOUND_SMTP_PORT=587
TRACEFOUND_SMTP_USERNAME=noreply@tracefound.com
TRACEFOUND_SMTP_USE_SSL=false
```

⚠️ **SECURITY WARNING**: Never commit SMTP keys or credentials to repository. Always use `.env` file with `.gitignore`.

## Available Email Functions

### 1. Welcome Email
Send welcome email to new users:
```python
from backend.app import _send_welcome_email

success, error = _send_welcome_email(
    recipient_email="user@example.com",
    recipient_name="John Doe"
)
if success:
    print("Welcome email sent!")
else:
    print(f"Error: {error}")
```

### 2. Lost Item Alert
Confirm when a user reports a lost item:
```python
from backend.app import _send_item_lost_alert

success, error = _send_item_lost_alert(
    recipient_email="user@example.com",
    recipient_name="John Doe",
    item_name="Silver Wedding Ring",
    item_category="Jewelry",
    location="Downtown Shopping Mall"
)
```

### 3. Item Found Notification
Notify user when their lost item is found:
```python
from backend.app import _send_item_found_notification

success, error = _send_item_found_notification(
    recipient_email="user@example.com",
    recipient_name="John Doe",
    item_name="Silver Wedding Ring",
    finder_name="Jane Smith",
    item_description="Found in parking lot - cleaned and preserved"
)
```

### 4. OTP Verification Email
Send one-time password verification code:
```python
from backend.app import _send_otp_email

success, error = _send_otp_email(
    recipient_email="user@example.com",
    recipient_name="John Doe",
    otp_code="123456"
)
```

### 5. Potential Match Notification
Alert user of potential matches between lost and found items:
```python
from backend.app import _send_match_notification

success, error = _send_match_notification(
    recipient_email="user@example.com",
    recipient_name="John Doe",
    lost_item="Silver Wedding Ring with engraving",
    found_item="Silver ring found downtown",
    match_percentage=85.5
)
```

## Integration Points

### In routes/handlers, use these functions to send emails:

**After user registration:**
```python
@app.route('/register', methods=['POST'])
def register():
    # ... registration logic ...
    _send_welcome_email(user_email, user_name)
```

**After lost item is reported:**
```python
@app.route('/report-lost-item', methods=['POST'])
def report_lost():
    # ... create lost item record ...
    _send_item_lost_alert(user_email, user_name, item_name, category, location)
```

**When someone finds an item:**
```python
@app.route('/found-item/<int:item_id>', methods=['POST'])
def mark_as_found(item_id):
    # ... match logic ...
    _send_item_found_notification(owner_email, owner_name, item_name, finder_name, description)
```

**OTP Login:**
```python
@app.route('/login', methods=['POST'])
def login():
    # ... generate OTP ...
    otp = _create_otp_token(user_id)
    _send_otp_email(user_email, user_name, otp)
```

## Testing

Test the email system:
```bash
python test_email_system.py
```

This will verify that all email functions work correctly with your SMTP configuration.

## Troubleshooting

**"SMTP authentication failed"** 
- Verify the SMTP key is correct in `.env`
- Check that `TRACEFOUND_SMTP_SERVER` is `smtp-relay.brevo.com`

**"Connection timeout"**
- Verify internet connection
- Check firewall isn't blocking port 587

**Emails not received**
- Add recipient to whitelist in Brevo dashboard
- Check spam folder
- Verify recipient email is correct

## Email Template Customization

Edit the email template functions in `backend/app.py`:
- `_email_welcome()` - Welcome message
- `_email_item_lost_alert()` - Lost item confirmation  
- `_email_item_found_notification()` - Item found alert
- `_email_otp_verification()` - OTP code email
- `_email_match_notification()` - Potential match alert

Each function returns HTML content that can be customized with logos, colors, and branding.
