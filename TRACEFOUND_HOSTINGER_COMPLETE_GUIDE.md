# 🚀 TraceFound Deployment Guide for Hostinger
## Complete Step-by-Step Instructions for tracefound.in

**Last Updated**: March 2026  
**For Beginners with Zero Deployment Experience**

---

## 📋 WHAT YOU NEED BEFORE STARTING

- ✅ Hostinger account with **tracefound.in** domain
- ✅ SSH access enabled (ask Hostinger support if not enabled)
- ✅ Your TraceFound project files ready
- ✅ Gmail account for sending emails (free)
- ✅ That's it! ✨ SQLite is built-in, no external database needed

---

## PART 1: PREPARE YOUR FILES (DO ON YOUR COMPUTER)

### Step 1.1: Create Production Environment File

1. Open your project folder: `C:\Users\j9376\Desktop\TraceFound Project`
2. Create a new file named `.env` (just the filename, no extension before "env")
3. Copy this content and replace with YOUR details:

```
# Flask Settings
FLASK_ENV=production
DEBUG=False
SECRET_KEY=your-super-secret-random-string-min-32-chars-abcd1234567890!@#$

# SQLite Database (Local - Automatically Created)
DATABASE_URL=sqlite:///instance/tracefound.db

# Email Settings (Gmail)
TRACEFOUND_EMAIL=your-email@gmail.com
TRACEFOUND_EMAIL_PASSWORD=your-16-char-app-password
TRACEFOUND_SMTP_SERVER=smtp.gmail.com
TRACEFOUND_SMTP_PORT=587

# File Upload Limit (16MB)
MAX_CONTENT_LENGTH=16777216
```

**⚠️ Important:**
- **Do NOT commit this file to GitHub** (it's already in .gitignore)
- Keep this file SECRET - never share it
- Create GMAIL APP PASSWORD (not your regular password) - [See Setup Below](#email-setup)

### Step 1.2: Verify Project Structure

Make sure you have these folders in your project:
- ✅ `backend/` - Flask backend code
- ✅ `frontend/` - HTML templates
- ✅ `deployment_files/` - Contains wsgi.py
- ✅ `requirements.txt` - Python dependencies

---

## PART 2: SQLITE DATABASE (NOTHING TO DO! ✨)

### ✅ Your Database Setup is Already Complete!

**SQLite is built-in and automatically created** when you run your app:

- **Database file**: `instance/tracefound.db` (created automatically)
- **No setup needed**: Just upload files and run!
- **Fully local**: Database stays on your Hostinger server
- **Free forever**: No costs, no external services

**That's it!** Move to Part 3 for email setup.

---

## PART 3: EMAIL SETUP (GMAIL - TOTALLY FREE)

### Get Gmail App Password

1. Go to **Google Account** → **myaccount.google.com**
2. Click **"Security"** (left menu)
3. Enable **"2-Step Verification"** if not already enabled
4. Go back to Security → **"App passwords"**
   - Select **"Mail"** and **"Windows Computer"**
   - Google will generate a **16-character password**
5. Copy this password to `.env` as `TRACEFOUND_EMAIL_PASSWORD`
6. Copy your Gmail to `.env` as `TRACEFOUND_EMAIL`

✅ **That's it! Gmail is free and works perfectly for sending verification emails.**

---

## PART 4: CONNECT TO HOSTINGER SERVER

### Step 4.1: Get SSH Credentials from Hostinger

1. Login to **hostinger.in** dashboard
2. Go to **Hosting** → Select your domain **tracefound.in**
3. Click **"SSH Access"** (or **"Advanced"** → **"SSH Access"**)
4. Note down:
   - **Hostname/IP address**: something like `123.45.67.89`
   - **Username**: your SSH username (often same as FTP)
   - **Password**: your SSH password (or use SSH key)

### Step 4.2: Connect Using Windows Terminal

**Option A: Using Password (Easier)**

1. Open **Windows PowerShell** or **Command Prompt**
2. Type:
   ```
   ssh your-username@123.45.67.89
   ```
   (Replace `your-username` and `123.45.67.89` with your actual values)
3. Enter your password when prompted
4. You're now connected! ✅

**Option B: Using SSH Key (More Secure)**

1. Download SSH key from Hostinger dashboard
2. Open PowerShell and type:
   ```
   ssh -i C:\path\to\your-key.pem your-username@123.45.67.89
   ```
3. Press Enter

---

## PART 5: UPLOAD PROJECT FILES TO HOSTINGER

You're now in the Hostinger server. Run these commands:

### Step 5.1: Create Project Directory

```bash
cd ~
mkdir tracefound
cd tracefound
```

### Step 5.2: Upload Files (Choose One Method)

**Method 1: Using File Manager (Easiest)**
1. In Hostinger Dashboard → **"File Manager"**
2. Navigate to your home directory
3. Create folder named `tracefound`
4. Upload your entire project as ZIP file
5. Right-click ZIP → **"Extract"**
6. Delete the ZIP file

**Method 2: Using Git (Fastest)**

If you have GitHub repository:
```bash
cd tracefound
git clone https://github.com/your-username/tracefound.git .
```

**Method 3: Using SCP (From Your Computer)**

From your local Windows PowerShell:
```powershell
scp -r "C:\Users\j9376\Desktop\TraceFound Project\*" your-username@123.45.67.89:~/tracefound/
```

---

## PART 6: SET UP PYTHON ENVIRONMENT ON SERVER

**Execute on Hostinger Server via SSH:**

### Step 6.1: Create Virtual Environment

```bash
cd ~/tracefound

# Check Python version
python3 --version

# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate
```

### Step 6.2: Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install all requirements
pip install -r requirements.txt

# Install Gunicorn (for production server)
pip install gunicorn
```

### Step 6.3: Upload .env File

Using SCP from your computer:
```powershell
scp "C:\Users\j9376\Desktop\TraceFound Project\.env" your-username@123.45.67.89:~/tracefound/
```

Or manually create it on server:
```bash
nano ~/.env
# Paste your content, press Ctrl+X, then Y, then Enter
```

### Step 6.4: Test Installation

```bash
cd ~/tracefound
python -c "from backend.app import create_app; print('✅ App loads successfully')"
```

If you see `✅ App loads successfully`, you're good!

---

## PART 7: CONFIGURE HOSTINGER FOR PYTHON APP

### Step 7.1: Using Hostinger's Python Application Manager (Recommended)

1. Go to **Hostinger Dashboard** → **Hosting** → **Advanced** → **Python Applications**
2. Click **"Create Application"**
3. Fill in:
   - **Application name**: `tracefound`
   - **Root**: `/home/your-username/tracefound`
   - **Application key file**: `deployment_files/wsgi:app`
   - **Python version**: Python 3.11 or newer
   - **Port**: 5000
4. Click **"Create"**

### Step 7.2: Alternative - Manual Gunicorn Setup

If Hostinger doesn't have Python app manager:

Create file: `~/tracefound/start.sh`

```bash
#!/bin/bash

PROJECT_DIR="/home/your-username/tracefound"
VENV="$PROJECT_DIR/venv"

cd $PROJECT_DIR
source $VENV/bin/activate
gunicorn --workers 4 --bind 0.0.0.0:5000 --log-file - --access-logfile - wsgi:app
```

Make it executable:
```bash
chmod +x ~/tracefound/start.sh
./start.sh
```

---

## PART 8: CONFIGURE DOMAIN DNS

### Step 8.1: Point Domain to Your Server

1. Go to **Hostinger Dashboard** → **Domains** → **tracefound.in**
2. Click **"Manage DNS"**
3. Add/Edit these DNS records:

| Type | Name | Value | TTL |
|------|------|-------|-----|
| A | @ | Your-Server-IP | 3600 |
| A | www | Your-Server-IP | 3600 |

(Get your Server IP from Hosting → Advanced → Server Information)

4. **Wait 5-30 minutes** for DNS to propagate

### Step 8.2: Verify DNS

In PowerShell:
```powershell
nslookup tracefound.in
```

You should see your server IP

---

## PART 9: ENABLE HTTPS (FREE SSL)

### Step 9.1: Install Let's Encrypt Certificate

On Hostinger Server:
```bash
sudo apt-get update
sudo apt-get install certbot python3-certbot-nginx -y
```

### Step 9.2: Request Certificate

```bash
sudo certbot certonly --standalone -d tracefound.in -d www.tracefound.in
```

Follow prompts. Certificate will be saved at:
```
/etc/letsencrypt/live/tracefound.in/fullchain.pem
/etc/letsencrypt/live/tracefound.in/privkey.pem
```

### Step 9.3: Configure Reverse Proxy (Nginx)

Create file: `/etc/nginx/sites-available/tracefound`

```nginx
server {
    listen 80;
    server_name tracefound.in www.tracefound.in;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name tracefound.in www.tracefound.in;

    ssl_certificate /etc/letsencrypt/live/tracefound.in/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/tracefound.in/privkey.pem;

    client_max_body_size 16M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

Enable it:
```bash
sudo ln -s /etc/nginx/sites-available/tracefound /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## PART 10: START YOUR APPLICATION

### Option A: Using Supervisor (Auto-Restart on Failure) ⭐ RECOMMENDED

1. Install Supervisor:
   ```bash
   sudo apt-get install supervisor -y
   ```

2. Create config file: `/etc/supervisor/conf.d/tracefound.conf`
   ```bash
   sudo nano /etc/supervisor/conf.d/tracefound.conf
   ```
   
   Paste:
   ```ini
   [program:tracefound]
   directory=/home/your-username/tracefound
   command=/home/your-username/tracefound/venv/bin/gunicorn --workers 4 --bind 0.0.0.0:5000 wsgi:app
   user=your-username
   autostart=true
   autorestart=true
   stderr_logfile=/var/log/tracefound.err.log
   stdout_logfile=/var/log/tracefound.out.log
   ```

3. Start it:
   ```bash
   sudo supervisorctl reread
   sudo supervisorctl update
   sudo supervisorctl start tracefound
   ```

4. Check status:
   ```bash
   sudo supervisorctl status tracefound
   ```

### Option B: Simple Manual Start

```bash
cd ~/tracefound
source venv/bin/activate
gunicorn --workers 4 --bind 0.0.0.0:5000 wsgi:app &
```

---

## PART 11: TEST YOUR DEPLOYMENT

### Test 1: Check if App is Running

```bash
curl http://localhost:5000/
```

You should see HTML output (home page)

### Test 2: Visit Your Domain

Open browser: **https://tracefound.in**

You should see your TraceFound homepage! 🎉

### Test 3: Test Core Features

- ✅ Navigate to login page
- ✅ Register a new account
- ✅ Check if verification email arrives
- ✅ Report a lost item
- ✅ Upload an image

---

## PART 12: MONITOR & MAINTAIN

### View Application Logs

```bash
# If using Supervisor
sudo tail -f /var/log/tracefound.out.log
sudo tail -f /var/log/tracefound.err.log

# Or if using manual start
# The logs will show in your terminal
```

### Restart Application

```bash
# If using Supervisor
sudo supervisorctl restart tracefound

# If using manual start
# Kill the process and restart
pkill -f gunicorn
cd ~/tracefound && source venv/bin/activate && gunicorn --workers 4 --bind 0.0.0.0:5000 wsgi:app &
```

### Update Application (When You Make Changes)

```bash
cd ~/tracefound
git pull origin main  # or upload new files
source venv/bin/activate
pip install -r requirements.txt
sudo supervisorctl restart tracefound
```

### Enable Auto-Renewal for SSL Certificates

```bash
sudo certbot renew --dry-run
# This will run automatically via cron
```

---

## TROUBLESHOOTING

### Problem: "Connection refused" error

**Solution:**
```bash
# Check if app is running
sudo supervisorctl status tracefound

# Restart it
sudo supervisorctl restart tracefound

# Check logs
sudo tail -f /var/log/tracefound.err.log
```

### Problem: "502 Bad Gateway" error

**Solution:**
- App crashed. Check logs to see error
- Make sure `.env` file exists with correct settings
- Check logs: `sudo tail -f /var/log/tracefound.err.log`

### Problem: Database file not found

**Solution:**
1. App will auto-create `instance/tracefound.db` on first run
2. Make sure `instance/` folder exists on server
3. If not, create it: `mkdir -p ~/tracefound/instance`
4. Restart app: `sudo supervisorctl restart tracefound`

### Problem: Emails not sending

**Solution:**
- Make sure you used Gmail **APP PASSWORD** (not regular password)
- Check `.env` for correct `TRACEFOUND_EMAIL` and `TRACEFOUND_EMAIL_PASSWORD`
- Verify 2-Step Verification is enabled on Gmail
- Check firewall allows SMTP (port 587)

### Problem: Domain not working

**Solution:**
1. Wait 30 minutes for DNS to propagate
2. Verify DNS records in Hostinger dashboard
3. Check: `nslookup tracefound.in`

---

## QUICK REFERENCE COMMANDS

```bash
# Connect to server
ssh your-username@your-ip

# Navigate to project
cd ~/tracefound

# Activate virtual environment
source venv/bin/activate

# Check app status
sudo supervisorctl status tracefound

# View logs
sudo tail -f /var/log/tracefound.out.log

# Restart app
sudo supervisorctl restart tracefound

# View running processes
ps aux | grep gunicorn

# Check disk space
df -h

# Check server RAM usage
free -h
```

---

## SECURITY CHECKLIST

- ✅ Never commit `.env` file to GitHub
- ✅ Enable HTTPS (SSL/TLS) - Done above
- ✅ Use app-specific password for Gmail (not account password)
- ✅ Disable debug mode in production (FLASK_ENV=production)
- ✅ Use strong SECRET_KEY in `.env` (min 32 characters)
- ✅ Keep `instance/tracefound.db` backed up regularly
- ✅ Never expose `.env` file in public folders

---

## NEXT STEPS (OPTIONAL OPTIMIZATIONS)

1. **Database Backups**: Download `instance/tracefound.db` regularly via FTP
2. **Email Spam**: Check Gmail sender reputation at mxtoolbox.com
3. **Analytics**: Add Google Analytics to track visitors
4. **Error Tracking**: Install Sentry for error monitoring
5. **Performance**: Use CloudFlare CDN for faster loading
6. **Monitoring**: Install Uptime monitoring to get alerts
7. **Auto-Backup Script**: Create cron job to backup database daily

---

## SUPPORT RESOURCES

- **Hostinger Help**: https://support.hostinger.com
- **Flask Docs**: https://flask.palletsprojects.com
- **MongoDB Docs**: https://docs.mongodb.com
- **Gunicorn Docs**: https://gunicorn.org
- **Let's Encrypt**: https://letsencrypt.org

---

## ESTIMATED TIME

- **Total Deployment**: 30-60 minutes
- **DNS Propagation**: 5-30 minutes
- **SSL Certificate**: 5-10 minutes

✅ **YOU CAN DO THIS!** Follow step by step and you'll have tracefound.in live. 🚀

---

**Need Help?** Message me with exact error messages and I'll debug it!
