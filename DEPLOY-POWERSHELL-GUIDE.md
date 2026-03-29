# 🚀 TraceFound Complete Deployment via PowerShell

**Last Updated:** March 2026

---

## 📋 DEPLOYMENT CHECKLIST

✅ Done on Local Machine:
- [x] `.env` file created
- [x] Project structure verified
- [x] All Python dependencies listed

Remaining (Copy-Paste Commands):
- [ ] SSH connect to Hostinger
- [ ] Upload project files
- [ ] Run server setup script
- [ ] Configure Nginx
- [ ] Setup SSL
- [ ] Configure DNS

---

## 🎯 STEP-BY-STEP DEPLOYMENT

### STEP 1: Run Local Setup (Windows PowerShell)

```powershell
cd "C:\Users\j9376\Desktop\TraceFound Project"
powershell -ExecutionPolicy Bypass -File .\deploy-local-setup.ps1
```

**Expected Output:**
```
✅ All local setup checks PASSED!
```

---

### STEP 2: Get Hostinger SSH Credentials

1. Login: https://hostinger.in/dashboard
2. Go: **Hosting** → **tracefound.in** → **SSH Access**
3. Copy:
   - **IP/Hostname**: (example: `103.45.67.89`)
   - **Username**: (example: `u987654`)
   - **Password**: (your SSH password)

---

### STEP 3: Connect to Hostinger via PowerShell

Open **Windows PowerShell** and run:

```powershell
ssh your-username@your-ip-address
```

Replace:
- `your-username` → Your SSH username
- `your-ip-address` → Your Hostinger IP

**Example:**
```powershell
ssh u987654@103.45.67.89
```

Enter your password when prompted.

---

### STEP 4: Upload Project Files (Choose One)

**Option A: File Manager (Easiest)**
1. Stay logged in to Hostinger Dashboard
2. Go: **File Manager** → **Home Directory**
3. Create folder: `tracefound`
4. ZIP your project locally
5. Upload ZIP to `tracefound` folder
6. Right-click ZIP → **Extract**
7. Delete ZIP file

**Option B: SCP from PowerShell (Fastest)**

```powershell
# From your local Windows PowerShell (NOT SSH)
scp -r "C:\Users\j9376\Desktop\TraceFound Project\*" your-username@your-ip:~/tracefound/
```

**Option C: Git (If you have GitHub)**

```bash
# On Hostinger SSH session
cd tracefound
git clone https://github.com/your-username/tracefound.git .
```

---

### STEP 5: Run Server Setup Script (On Hostinger SSH)

```bash
# Still in SSH session
cd ~/tracefound

# Make script executable
chmod +x deploy-server-setup.sh

# Run it
bash deploy-server-setup.sh
```

**Expected Output:**
```
✅ ===== DEPLOYMENT COMPLETE! =====
```

---

### STEP 6: Configure Nginx Reverse Proxy

Still in SSH session:

```bash
# Create Nginx config
sudo tee /etc/nginx/sites-available/tracefound > /dev/null << 'EOF'
server {
    listen 80;
    server_name tracefound.in www.tracefound.in;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF

# Enable it
sudo ln -s /etc/nginx/sites-available/tracefound /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

### STEP 7: Setup SSL Certificate (Let's Encrypt)

Still in SSH session:

```bash
# Install Certbot
sudo apt-get install certbot python3-certbot-nginx -y

# Get certificate
sudo certbot certonly --standalone -d tracefound.in -d www.tracefound.in

# Update Nginx with SSL
sudo tee /etc/nginx/sites-available/tracefound > /dev/null << 'EOF'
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
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF

# Test and restart
sudo nginx -t
sudo systemctl restart nginx
```

---

### STEP 8: Configure DNS

1. In Hostinger Dashboard
2. Go: **Domains** → **tracefound.in** → **Manage DNS**
3. Add/Edit DNS records:

| Type | Name | Value | TTL |
|------|------|-------|-----|
| A | @ | Your-Server-IP | 3600 |
| A | www | Your-Server-IP | 3600 |

⏳ Wait 5-30 minutes for propagation

---

### STEP 9: Test Deployment

```bash
# Test app is running
curl http://localhost:5000/

# Check app status
sudo supervisorctl status tracefound

# View logs
sudo tail -f /var/log/tracefound.out.log
```

---

### STEP 10: Visit Your Domain

Open browser and go to: **https://tracefound.in** ✨

---

## 🔧 Useful Commands

```bash
# SSH connect
ssh your-username@your-ip

# Navigate to project
cd ~/tracefound

# View app logs
sudo tail -f /var/log/tracefound.out.log

# Restart app
sudo supervisorctl restart tracefound

# Check app status
sudo supervisorctl status tracefound

# Check if running
ps aux | grep gunicorn

# Exit SSH
exit
```

---

## ✅ Deployment Summary

| Component | Status | Port |
|-----------|--------|------|
| Frontend | Served by Nginx | 443 (HTTPS) |
| Backend | Gunicorn + Flask | 5000 |
| Database | SQLite (local) | N/A |
| Email | Gmail SMTP | 587 |

---

## 🆘 Troubleshooting

**App not starting?**
```bash
sudo supervisorctl restart tracefound
sudo tail -f /var/log/tracefound.err.log
```

**Domain not working?**
```bash
nslookup tracefound.in
# Should show your server IP
```

**Database error?**
```bash
mkdir -p ~/tracefound/instance
sudo supervisorctl restart tracefound
```

**Emails not sending?**
- Confirm Gmail app password in `.env`
- Check 2-Step Verification is enabled
- View logs: `sudo tail /var/log/tracefound.err.log`

---

## 📞 Support

- **Hostinger Help:** https://support.hostinger.com
- **Flask Docs:** https://flask.palletsprojects.com
- **Gunicorn Docs:** https://gunicorn.org
- **Let's Encrypt:** https://letsencrypt.org

---

**Total Deployment Time:** 30-60 minutes  
**Your Site:** https://tracefound.in 🚀
