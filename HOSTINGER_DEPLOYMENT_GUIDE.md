#!/usr/bin/env python3
"""
TRACEFOUND DEPLOYMENT GUIDE FOR HOSTINGER
Complete step-by-step instructions to deploy your Flask app
"""

deployment_guide = """
═══════════════════════════════════════════════════════════════════════════════
🚀 TRACEFOUND DEPLOYMENT GUIDE - HOSTINGER
═══════════════════════════════════════════════════════════════════════════════

PREREQUISITES:
✓ Hostinger account with domain
✓ SSH access enabled
✓ Project ready (all files packed)
✓ Python 3.9+ available on server

═══════════════════════════════════════════════════════════════════════════════
STEP 1: PREPARE YOUR PROJECT FOR DEPLOYMENT
═══════════════════════════════════════════════════════════════════════════════

A. Create production requirements.txt (essentials only):

    flask==3.0.3
    flask-socketio==5.3.4
    python-socketio==5.9.0
    pillow==10.1.0
    numpy==1.24.3
    requests==2.31.0
    python-dotenv==1.0.0
    waitress==2.1.2
    gunicorn==21.2.0

B. Create .env file for production (DO NOT commit):

    FLASK_ENV=production
    DEBUG=False
    SECRET_KEY=your-secret-key-here-generate-random-string
    DATABASE_URL=sqlite:///instance/tracefound.db
    EMAIL_USERNAME=your-email@gmail.com
    EMAIL_PASSWORD=your-app-password
    SMTP_SERVER=smtp.gmail.com
    SMTP_PORT=587
    MAX_CONTENT_LENGTH=16777216

C. Create wsgi.py (entry point for Hostinger):

    import os
    import sys
    from dotenv import load_dotenv
    
    # Load environment variables
    load_dotenv()
    
    # Add project to path
    sys.path.insert(0, os.path.dirname(__file__))
    
    # Import Flask app
    from backend.app import create_app
    
    # Create app
    result = create_app()
    
    # Handle both app and socketio
    if isinstance(result, tuple):
        app, socketio = result
    else:
        app = result
    
    if __name__ == "__main__":
        app.run()

═══════════════════════════════════════════════════════════════════════════════
STEP 2: CONNECT TO HOSTINGER VIA SSH
═══════════════════════════════════════════════════════════════════════════════

A. Get your SSH credentials from Hostinger:
   - Go to: Hostinger Dashboard → Hosting → SSH Keys
   - Download or copy SSH credentials
   
B. Connect via SSH (Windows - use PuTTY or WSL):
   
   ssh -i your-key.pem your-username@your-ip.address
   
   Or use password:
   
   ssh your-username@your-ip.address

C. You're now in your server home directory

═══════════════════════════════════════════════════════════════════════════════
STEP 3: UPLOAD PROJECT FILES
═══════════════════════════════════════════════════════════════════════════════

Option A: Using SCP (from your local machine):

    scp -r "C:\\path\\to\\TraceFound Project" user@hostinger-ip:/home/user/tracefound

Option B: Using Git (if you have a GitHub repo):

    cd /home/user
    git clone https://github.com/your-username/tracefound.git
    cd tracefound

Option C: Manual upload via Hostinger File Manager:
    - Go to Hostinger → File Manager
    - Upload zip of your project
    - Extract it

═══════════════════════════════════════════════════════════════════════════════
STEP 4: SET UP PYTHON ENVIRONMENT ON SERVER
═══════════════════════════════════════════════════════════════════════════════

Via SSH, run these commands:

1. Navigate to project:
   
   cd /home/your-username/tracefound

2. Create virtual environment:
   
   python3.11 -m venv venv
   source venv/bin/activate

3. Install dependencies:
   
   pip install --upgrade pip
   pip install -r requirements.txt
   pip install gunicorn

4. Verify installation:
   
   python -c "from app import create_app; print('✓ App loads correctly')"

═══════════════════════════════════════════════════════════════════════════════
STEP 5: CONFIGURE HOSTINGER FOR PYTHON APP
═══════════════════════════════════════════════════════════════════════════════

A. Create Gunicorn Start Script (save as run.sh):

    #!/bin/bash
    
    PROJECT_ROOT="/home/your-username/tracefound"
    VENV_PATH="$PROJECT_ROOT/venv"
    
    cd $PROJECT_ROOT
    source $VENV_PATH/bin/activate
    
    gunicorn --workers 4 --worker-class sync --bind 0.0.0.0:5000 wsgi:app

B. Make it executable:
   
   chmod +x run.sh

C. Configure in Hostinger:
   - Go to Hosting → Python Applications
   - Click "Create Application"
   - Point to your project directory
   - Select Python version 3.11
   - Set entry point as wsgi:app
   - Port: 5000

═══════════════════════════════════════════════════════════════════════════════
STEP 6: CONFIGURE DOMAIN / SUBDOMAIN
═══════════════════════════════════════════════════════════════════════════════

A. Point domain to your app:
   - Hostinger Dashboard → Domains → Your Domain
   - Edit DNS records to point to your server IP
   - Or use subdomain: tracefound.yourdomain.com
   
B. Configure SSL (HTTPS):
   - Hostinger → SSL certificate
   - Install Let's Encrypt (free) - highly recommended
   - Auto-renew enabled by default

C. Setup reverse proxy (Nginx):
   
   Create /etc/nginx/sites-available/tracefound:
   
   server {
       listen 80;
       server_name yourdomain.com www.yourdomain.com;
       
       location / {
           proxy_pass http://127.0.0.1:5000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
       }
   }

═══════════════════════════════════════════════════════════════════════════════
STEP 7: CONFIGURE DATABASE
═══════════════════════════════════════════════════════════════════════════════

A. Create instance directory:
   
   mkdir -p instance
   chmod 755 instance

B. Initialize database:
   
   python scripts/recreate_database.py

C. Verify database created:
   
   ls -la instance/tracefound.db

═══════════════════════════════════════════════════════════════════════════════
STEP 8: CONFIGURE EMAIL SERVICE
═══════════════════════════════════════════════════════════════════════════════

For Gmail SMTP:

1. Enable 2-factor authentication on Gmail
2. Generate App Password: https://myaccount.google.com/apppasswords
3. Add to .env:
   
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USERNAME=your-email@gmail.com
   SMTP_PASSWORD=your-16-char-app-password

4. Test email:
   
   python -c "from backend.email_utils import EmailSender; EmailSender.send_test_email()"

═══════════════════════════════════════════════════════════════════════════════
STEP 9: START THE APPLICATION
═══════════════════════════════════════════════════════════════════════════════

Option A: Using Supervisor (recommended for auto-restart):

1. Install supervisor:
   
   sudo apt-get install supervisor

2. Create config (/etc/supervisor/conf.d/tracefound.conf):
   
   [program:tracefound]
   directory=/home/your-username/tracefound
   command=/home/your-username/tracefound/venv/bin/gunicorn --workers 4 --bind 0.0.0.0:5000 wsgi:app
   user=your-username
   autostart=true
   autorestart=true
   redirect_stderr=true
   stdout_logfile=/var/log/tracefound.log

3. Start service:
   
   sudo supervisorctl reread
   sudo supervisorctl update
   sudo supervisorctl start tracefound

Option B: Simple startup:
   
   cd /home/your-username/tracefound
   source venv/bin/activate
   gunicorn --workers 4 --bind 0.0.0.0:5000 wsgi:app &

═══════════════════════════════════════════════════════════════════════════════
STEP 10: TEST YOUR DEPLOYMENT
═══════════════════════════════════════════════════════════════════════════════

1. Check if app is running:
   
   curl http://localhost:5000/

2. Test from your machine:
   
   Open browser: http://your-domain.com

3. Check logs (if using supervisor):
   
   tail -f /var/log/tracefound.log

4. Test functionality:
   - Register new account
   - Report an item
   - Verify emails sending
   - Check admin panel

═══════════════════════════════════════════════════════════════════════════════
STEP 11: ENABLE FIREWALL RULES
═══════════════════════════════════════════════════════════════════════════════

Allow HTTPS/HTTP:

   sudo ufw allow 80/tcp
   sudo ufw allow 443/tcp
   sudo ufw allow 22/tcp
   sudo ufw enable

═══════════════════════════════════════════════════════════════════════════════
TROUBLESHOOTING
═══════════════════════════════════════════════════════════════════════════════

Q: "Connection refused" error
A: App not running or firewall blocking
   - Check: sudo supervisorctl status tracefound
   - Check: ps aux | grep gunicorn

Q: "Bad gateway" error
A: Nginx not forwarding correctly
   - Check: sudo nginx -t
   - Check: sudo systemctl restart nginx

Q: Email not sending
A: SMTP credentials wrong or password changed
   - Verify .env credentials
   - Test with: python scripts/send_email.py

Q: Database "no such table" error
A: Database not initialized
   - Run: python scripts/recreate_database.py

Q: Static files not loading
A: Nginx not serving static files
   - Add to nginx config:
     location /static {
         alias /home/your-username/tracefound/frontend/static;
     }

═══════════════════════════════════════════════════════════════════════════════
PRODUCTION CHECKLIST
═══════════════════════════════════════════════════════════════════════════════

Before going live:

□ Set DEBUG=False in production
□ Generate secure SECRET_KEY
□ Setup SSL certificate (HTTPS)
□ Configure email SMTP
□ Initialize database on server
□ Test user registration
□ Test item reporting
□ Test email notifications
□ Verify admin panel access
□ Setup automated backups
□ Monitor logs and errors
□ Test on mobile browser
□ Check response times

═══════════════════════════════════════════════════════════════════════════════
USEFUL COMMANDS
═══════════════════════════════════════════════════════════════════════════════

Check app status:
   sudo supervisorctl status tracefound

Restart app:
   sudo supervisorctl restart tracefound

View logs:
   tail -f /var/log/tracefound.log

SSH into server:
   ssh -i your-key.pem user@your-ip

Check disk usage:
   df -h

Check memory:
   free -h

Check processes:
   ps aux | grep gunicorn

═══════════════════════════════════════════════════════════════════════════════
SUPPORT & RESOURCES
═══════════════════════════════════════════════════════════════════════════════

Hostinger Documentation: https://www.hostinger.com/help/articles
Flask Deployment: https://flask.palletsprojects.com/deployment/
Gunicorn Docs: https://gunicorn.org/
Nginx Docs: https://nginx.org/

═══════════════════════════════════════════════════════════════════════════════
✅ DEPLOYMENT COMPLETE!
═══════════════════════════════════════════════════════════════════════════════

Your TraceFound application should now be live at:
🌐 https://your-domain.com

Monitor server health regularly and keep dependencies updated!
"""

if __name__ == "__main__":
    print(deployment_guide)
