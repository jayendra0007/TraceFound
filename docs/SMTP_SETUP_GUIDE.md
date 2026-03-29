# 📧 SMTP Server Setup Guide - Step by Step

## What is SMTP?
**SMTP** = Simple Mail Transfer Protocol  
It allows your application to **send emails** automatically.

---

## ✅ Complete Setup Guide for Gmail SMTP

### **STEP 1: Create a Gmail Account**
If you don't have one:
1. Go to: https://accounts.google.com/signup
2. Fill in your details (name, email, password)
3. Verify your phone number
4. Done! ✓

**Example Email**: `yourproject@gmail.com`

---

### **STEP 2: Enable 2-Factor Authentication (IMPORTANT!)**

1. Go to: https://myaccount.google.com/security
2. Scroll down to **"2-Step Verification"**
3. Click on it → Click **"Get Started"**
4. Choose your Android/iPhone/Authenticator app
5. Follow the prompts and verify
6. ✓ Save backup codes somewhere safe

---

### **STEP 3: Create App Password (CRITICAL for SMTP)**

This is the PASSWORD you'll use in your code (not your Gmail password!)

1. Go to: https://myaccount.google.com/apppasswords
2. Select **"Mail"** dropdown
3. Select **"Windows PC"** (or your device)
4. Click **"Generate"**
5. ✓ Google will show a 16-character password

**Copy this password!** Example: `ktkv mcho jvjr lalp`

---

### **STEP 4: Configure Your Application**

Create a `.env` file in your project:

```env
# Email Configuration (Gmail SMTP)
TRACEFOUND_EMAIL=yourproject@gmail.com
TRACEFOUND_EMAIL_PASSWORD=ktkv mcho jvjr lalp
TRACEFOUND_SMTP_SERVER=smtp.gmail.com
TRACEFOUND_SMTP_PORT=587
TRACEFOUND_SMTP_USERNAME=yourproject@gmail.com
TRACEFOUND_SMTP_USE_SSL=false
```

---

### **STEP 5: Test Your Email**

Use this Python code to test:

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Your Gmail credentials
sender_email = "yourproject@gmail.com"
sender_password = "ktkv mcho jvjr lalp"  # App password, not Gmail password
smtp_server = "smtp.gmail.com"
smtp_port = 587

# Create message
message = MIMEMultipart()
message["From"] = sender_email
message["To"] = "friend@gmail.com"
message["Subject"] = "Test Email"
message.attach(MIMEText("Hello! This is a test email.", "plain"))

# Send email
try:
    server = smtplib.SMTP(smtp_server, smtp_port)
    server.starttls()  # Start TLS encryption
    server.login(sender_email, sender_password)
    server.send_message(message)
    server.quit()
    print("✅ Email sent successfully!")
except Exception as e:
    print(f"❌ Error: {e}")
```

---

## 📋 Configuration Values Explained

| Setting | Value | Purpose |
|---------|-------|---------|
| **TRACEFOUND_EMAIL** | yourproject@gmail.com | Your Gmail address (sender) |
| **TRACEFOUND_EMAIL_PASSWORD** | ktkv mcho jvjr lalp | 16-char App Password (NOT Gmail password) |
| **TRACEFOUND_SMTP_SERVER** | smtp.gmail.com | Gmail's SMTP server |
| **TRACEFOUND_SMTP_PORT** | 587 | TLS encryption port |
| **TRACEFOUND_SMTP_USERNAME** | yourproject@gmail.com | Same as sender email |
| **TRACEFOUND_SMTP_USE_SSL** | false | Use TLS instead (port 587) |

---

## 🔒 Security Notes

⚠️ **NEVER share your App Password!**

✅ **DO:**
- Use App Passwords (generated from Google)
- Keep `.env` file secret (add to `.gitignore`)
- Use HTTPS in production
- Store passwords in environment variables

❌ **DON'T:**
- Use your actual Gmail password
- Commit `.env` to Git
- Share passwords in chat/email
- Allow less secure apps

---

## 🧪 Common Issues & Fixes

### Issue 1: "Invalid email or password"
**Solution:**
- Use **App Password**, not Gmail password
- Make sure 2FA is enabled
- Check for spaces in password

### Issue 2: "Connection refused"
**Solution:**
- Use port **587** (TLS), not 465 (SSL)
- Make sure internet is connected
- Check firewall settings

### Issue 3: "Account not secured"
**Solution:**
- Generate new **App Password**
- Enable **2-Factor Authentication**
- Use only the new app password

### Issue 4: "Less secure app"
**Solution:**
- This won't happen with App Passwords
- Always use App Passwords method

---

## ✅ Quick Checklist

```
Setup Checklist:
☐ Gmail account created
☐ 2-Factor Authentication enabled
☐ App Password generated (copied)
☐ .env file configured
☐ Email settings filled in
☐ Test email sent successfully
☐ Emails appearing in inbox
☐ Ready for production!
```

---

## 📧 Email Types Your App Can Send

### 1. **Welcome Email**
When new user registers

### 2. **OTP Email**
One-time password for verification

### 3. **Password Reset**
When user forgets password

### 4. **Item Report Confirmation**
When lost/found item is reported

### 5. **Claim Notification**
When someone claims an item

### 6. **Activity Alert**
When important things happen

---

## 🚀 For Your TraceFound Project

Your project uses SMTP for:

```
User Registration
       ↓
Send Welcome Email
       ↓
User verifies email
       ↓
Access account
```

```
User Reports Lost Item
       ↓
Send Confirmation Email
       ↓
Include claim code
       ↓
User gets proof
```

```
Someone Claims Item
       ↓
Send Claim Notification
       ↓
Admin approves/rejects
       ↓
Send status email
```

---

## 💡 Pro Tips

1. **Use variables** - Don't hardcode emails
2. **Test first** - Always test before deployment
3. **Monitor logs** - Check if emails are sending
4. **Template emails** - Use HTML templates for nice emails
5. **Error handling** - Catch exceptions and log them
6. **Rate limiting** - Don't spam (Gmail limits: ~500/day)

---

## 🔗 Useful Links

- Gmail Settings: https://myaccount.google.com/security
- Generate App Password: https://myaccount.google.com/apppasswords
- SMTP Documentation: https://developers.google.com/gmail/imap/xoauth2-protocol
- Common SMTP Ports:
  - 587 (TLS) - Recommended
  - 465 (SSL) - Also works
  - 25 (Plain) - Not secure

---

## 📞 Need Help?

### Test Connection Script:
```python
import smtplib

try:
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login("yourproject@gmail.com", "your-app-password")
    print("✅ Connection successful!")
    server.quit()
except Exception as e:
    print(f"❌ Error: {e}")
```

Run this to verify your SMTP works!

---

## 🎓 What Your Friend Gets

After following this guide, your friend will:

✅ Have email sending working  
✅ Understand how SMTP works  
✅ Be able to troubleshoot email issues  
✅ Know security best practices  
✅ Be ready to implement emails in their app  

---

**Created**: March 29, 2026  
**Difficulty**: Beginner  
**Time Required**: 15-20 minutes  
**Troubleshooting**: 5-10 minutes  
