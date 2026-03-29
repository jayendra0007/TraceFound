#!/usr/bin/env python3
"""
Generate deployment-ready files for Hostinger
"""
from pathlib import Path
import os

def create_deployment_files():
    """Create all necessary files for Hostinger deployment"""
    
    print("\n" + "="*80)
    print("🚀 TRACEFOUND HOSTINGER DEPLOYMENT FILE GENERATOR")
    print("="*80 + "\n")
    
    deployment_dir = Path("deployment_files")
    deployment_dir.mkdir(exist_ok=True)
    
    # 1. Production requirements.txt
    requirements_prod = """# TraceFound Production Dependencies
flask==3.0.3
flask-socketio==5.3.4
python-socketio==5.9.0
pillow==10.1.0
numpy==1.24.3
requests==2.31.0
python-dotenv==1.0.0
gunicorn==21.2.0
waitress==2.1.2
secure==0.3.0
"""
    
    req_file = deployment_dir / "requirements_production.txt"
    with open(req_file, 'w', encoding='utf-8') as f:
        f.write(requirements_prod)
    print(f"OK - Created: {req_file}")
    
    # 2. .env template
    env_template = """# TraceFound Production Environment Variables
FLASK_ENV=production
DEBUG=False
SECRET_KEY=change-this-to-random-64-char-string
DATABASE_URL=sqlite:///instance/tracefound.db

# Email Configuration (Gmail)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password-16-chars
FROM_EMAIL=noreply@tracefound.in

# Server Configuration
HOST=0.0.0.0
PORT=5000
WORKERS=4

# Features
ENABLE_RATE_LIMITING=True
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=3600
MAX_CONTENT_LENGTH=16777216
"""
    
    env_file = deployment_dir / ".env.example"
    with open(env_file, 'w', encoding='utf-8') as f:
        f.write(env_template)
    print(f"OK - Created: {env_file}")
    
    # 3. WSGI entry point
    wsgi_py = """'''WSGI entry point for Hostinger deployment'''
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
    app.run(debug=False, host="0.0.0.0", port=5000)
"""
    
    wsgi_file = deployment_dir / "wsgi.py"
    with open(wsgi_file, 'w', encoding='utf-8') as f:
        f.write(wsgi_py)
    print(f"OK - Created: {wsgi_file}")
    
    # 4. Supervisor configuration
    supervisor_conf = """[program:tracefound]
directory=/home/your-username/tracefound
command=/home/your-username/tracefound/venv/bin/gunicorn --workers 4 --worker-class sync --bind 0.0.0.0:5000 wsgi:app
user=your-username
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/tracefound.log
stderr_logfile=/var/log/tracefound_error.log
environment=PATH="/home/your-username/tracefound/venv/bin"
"""
    
    supervisor_file = deployment_dir / "tracefound.conf"
    with open(supervisor_file, 'w', encoding='utf-8') as f:
        f.write(supervisor_conf)
    print(f"OK - Created: {supervisor_file}")
    
    # 5. Nginx configuration
    nginx_conf = """server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    
    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;
    
    # SSL Certificates (Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    
    # SSL Configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    
    # Gzip compression
    gzip on;
    gzip_types text/plain text/css text/xml text/javascript application/x-javascript application/xml+rss;
    
    # Proxy settings
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
    
    # Static files
    location /static {
        alias /home/your-username/tracefound/frontend/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
    
    # Uploads
    location /uploads {
        alias /home/your-username/tracefound/uploads;
        expires 30d;
    }
}
"""
    
    nginx_file = deployment_dir / "nginx_config"
    with open(nginx_file, 'w', encoding='utf-8') as f:
        f.write(nginx_conf)
    print(f"OK - Created: {nginx_file}")
    
    # 6. Deploy script
    deploy_script = """#!/bin/bash
#
# TraceFound Deployment Script for Hostinger
#

set -e

PROJECT_DIR="/home/your-username/tracefound"
VENV_DIR="$PROJECT_DIR/venv"
LOG_FILE="/var/log/tracefound_deploy.log"

echo "$(date): Starting deployment..." >> $LOG_FILE

# Navigate to project
cd $PROJECT_DIR

# Update code (if using git)
echo "Pulling latest code..."
git pull origin main 2>>$LOG_FILE || echo "Git pull skipped (not a git repo)"

# Activate virtual environment
echo "Activating virtual environment..."
source $VENV_DIR/bin/activate

# Install/update dependencies
echo "Installing dependencies..."
pip install -r requirements_production.txt -q

# Restart application
echo "Restarting application..."
sudo supervisorctl restart tracefound

echo "$(date): Deployment completed successfully!" >> $LOG_FILE
echo "Deployment Complete!"
"""
    
    deploy_file = deployment_dir / "deploy.sh"
    with open(deploy_file, 'w', encoding='utf-8') as f:
        f.write(deploy_script)
    os.chmod(deploy_file, 0o755)
    print(f"✅ Created: {deploy_file}")
    
    # 7. Deployment checklist
    checklist = """===================================================================
TRACEFOUND HOSTINGER DEPLOYMENT CHECKLIST
===================================================================

PRE-DEPLOYMENT (Local):
[ ] Update requirements.txt with prod dependencies
[ ] Create .env file with production values
[ ] Set DEBUG=False in config
[ ] Generate secure SECRET_KEY (use os.urandom(16).hex())
[ ] Test app locally: python app.py
[ ] Remove debug code and print statements
[ ] Verify database initializes correctly

HOSTINGER SETUP:
[ ] Create Hostinger account and purchase domain
[ ] Enable SSH access in Hostinger
[ ] Verify SSH credentials work
[ ] Create project directory on server
[ ] Ensure Python 3.9+ available

UPLOAD & SETUP:
[ ] Upload project files to Hostinger
[ ] Create virtual environment
[ ] Install production dependencies
[ ] Create instance directory (for database)
[ ] Copy .env file to server
[ ] Initialize database on server

CONFIGURATION:
[ ] Configure Nginx reverse proxy
[ ] Setup Let's Encrypt SSL certificate
[ ] Configure Supervisor for auto-restart
[ ] Verify email SMTP credentials
[ ] Setup domain DNS records
[ ] Configure firewall rules (80, 443, 22)

TESTING:
[ ] Test app loads: curl http://localhost:5000
[ ] Test website: open browser to domain
[ ] Register test user
[ ] Report test item
[ ] Verify email sent
[ ] Test admin panel
[ ] Test on mobile
[ ] Check page load times

MONITORING:
[ ] Setup log monitoring
[ ] Setup error alerts
[ ] Monitor disk space
[ ] Monitor CPU usage
[ ] Monitor memory usage
[ ] Setup automated backups
[ ] Document access passwords

PRODUCTION:
[ ] Set DEBUG=False (verify)
[ ] Disable development mode
[ ] Enable caching
[ ] Setup rate limiting
[ ] Enable HTTPS only
[ ] Redirect HTTP to HTTPS
[ ] Setup daily backups
[ ] Monitor uptime
[ ] Keep dependencies updated

===================================================================
"""
    
    checklist_file = deployment_dir / "DEPLOYMENT_CHECKLIST.txt"
    with open(checklist_file, 'w', encoding='utf-8') as f:
        f.write(checklist)
    print(f"✅ Created: {checklist_file}\n")
    
    print("="*80)
    print(f"All deployment files created in: {deployment_dir.absolute()}")
    print("="*80 + "\n")
    
    print("""
NEXT STEPS:
===========
1. Copy these files to your project:
   - wsgi.py → root directory
   - requirements_production.txt → root directory
   - .env.example → Copy to .env and fill in values

2. Update configuration files:
   - tracefound.conf: Replace 'your-username' with actual username
   - nginx_config: Replace 'yourdomain.com' with your domain
   - deploy.sh: Update paths if needed

3. Upload to Hostinger via SSH:
   scp -r deployment_files/* user@your-ip:/home/user/tracefound/

4. Follow the main deployment guide in HOSTINGER_DEPLOYMENT_GUIDE.md

5. Questions? Check docs/ folder for detailed documentation
""")

if __name__ == "__main__":
    create_deployment_files()
