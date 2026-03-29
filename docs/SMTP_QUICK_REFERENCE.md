# 📧 SMTP Quick Reference - Copy & Paste for Friend

## 🚀 5-Minute SMTP Setup

### **For Gmail Users:**

```
STEP 1: Enable 2FA
→ https://myaccount.google.com/security
→ Find "2-Step Verification"
→ Click "Get Started"
→ Follow prompts

STEP 2: Get App Password
→ https://myaccount.google.com/apppasswords
→ Select "Mail" and your device
→ Click "Generate"
→ COPY the 16-character password

STEP 3: Save to .env
TRACEFOUND_EMAIL=yourproject@gmail.com
TRACEFOUND_EMAIL_PASSWORD=ktkv mcho jvjr lalp
TRACEFOUND_SMTP_SERVER=smtp.gmail.com
TRACEFOUND_SMTP_PORT=587
TRACEFOUND_SMTP_USERNAME=yourproject@gmail.com
TRACEFOUND_SMTP_USE_SSL=false

STEP 4: Test it!
python test_email.py

STEP 5: Done! ✓
```

---

## 🔑 Configuration Template

Copy-paste this into your `.env` file:

```env
# Email Configuration (Gmail SMTP)
TRACEFOUND_EMAIL=your-email@gmail.com
TRACEFOUND_EMAIL_PASSWORD=your-16-char-app-password
TRACEFOUND_SMTP_SERVER=smtp.gmail.com
TRACEFOUND_SMTP_PORT=587
TRACEFOUND_SMTP_USERNAME=your-email@gmail.com
TRACEFOUND_SMTP_USE_SSL=false
```

---

## ✅ Email Test Code

Save as `test_email.py` and run:

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

load_dotenv()

sender_email = os.getenv("TRACEFOUND_EMAIL")
sender_password = os.getenv("TRACEFOUND_EMAIL_PASSWORD")
smtp_server = os.getenv("TRACEFOUND_SMTP_SERVER")
smtp_port = int(os.getenv("TRACEFOUND_SMTP_PORT"))

# Create message
message = MIMEMultipart()
message["From"] = sender_email
message["To"] = "test@gmail.com"  # Change to your friend's email
message["Subject"] = "SMTP Test - It Works!"
message.attach(MIMEText("If you got this, SMTP is configured correctly! ✓", "plain"))

# Send
try:
    server = smtplib.SMTP(smtp_server, smtp_port)
    server.starttls()
    server.login(sender_email, sender_password)
    server.send_message(message)
    server.quit()
    print("✅ SUCCESS! Email sent!")
except Exception as e:
    print(f"❌ FAILED: {e}")
```

---

## 🐛 Troubleshooting

| Error | Solution |
|-------|----------|
| "Invalid email or password" | Use **App Password** (not Gmail password) |
| "Connection refused" | Use port **587**, not 465 |
| "Account not secured" | Enable **2-Factor Authentication** |
| "Less secure app" | Generate **new App Password** |
| "SMTPAuthenticationError" | Check `.env` file for spaces/typos |

---

## 📋 Checklist

- [ ] Gmail account created
- [ ] 2FA enabled
- [ ] App Password generated
- [ ] `.env` file configured
- [ ] Test email sent
- [ ] Emails in inbox
- [ ] Ready to go! ✓

---

## 🎯 Your Gmail Credentials

```
Email:    tracefoundofficial@gmail.com
Password: ktkv mcho jvjr lalp (App Password)
Server:   smtp.gmail.com:587
```

---

Share this with your friend! ✨
