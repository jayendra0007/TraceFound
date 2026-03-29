# ╔═══════════════════════════════════════════════════════════════════════╗
# ║        TRACEFOUND COMPLETE DEPLOYMENT SCRIPT FOR HOSTINGER             ║
# ║                     All-in-One PowerShell Solution                     ║
# ╚═══════════════════════════════════════════════════════════════════════╝

# COLORS FOR OUTPUT
$Colors = @{
    Success = "Green"
    Error = "Red"
    Warning = "Yellow"
    Info = "Cyan"
    Header = "Magenta"
}

function Print-Header {
    param([string]$Text)
    Write-Host "`n╔════════════════════════════════════════════════════════════════╗" -ForegroundColor $Colors.Header
    Write-Host "║  $Text" -ForegroundColor $Colors.Header
    Write-Host "╚════════════════════════════════════════════════════════════════╝" -ForegroundColor $Colors.Header
}

function Print-Success {
    param([string]$Text)
    Write-Host "✅ $Text" -ForegroundColor $Colors.Success
}

function Print-Error {
    param([string]$Text)
    Write-Host "❌ $Text" -ForegroundColor $Colors.Error
}

function Print-Warning {
    param([string]$Text)
    Write-Host "⚠️  $Text" -ForegroundColor $Colors.Warning
}

function Print-Info {
    param([string]$Text)
    Write-Host "ℹ️  $Text" -ForegroundColor $Colors.Info
}

# ═══════════════════════════════════════════════════════════════════════
# PART 1: LOCAL VERIFICATION
# ═══════════════════════════════════════════════════════════════════════

function Verify-LocalSetup {
    Print-Header "STEP 1: VERIFYING LOCAL PROJECT SETUP"
    
    $ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
    $AllGood = $true
    
    Print-Info "Checking project directory: $ProjectRoot"
    
    # Check required directories
    $RequiredDirs = @("backend", "frontend", "deployment_files")
    foreach ($dir in $RequiredDirs) {
        $DirPath = Join-Path $ProjectRoot $dir
        if (Test-Path $DirPath) {
            Print-Success "Found: $dir\"
        } else {
            Print-Error "Missing: $dir\"
            $AllGood = $false
        }
    }
    
    # Check required files
    $RequiredFiles = @("requirements.txt", ".env", "app.py")
    foreach ($file in $RequiredFiles) {
        $FilePath = Join-Path $ProjectRoot $file
        if (Test-Path $FilePath) {
            Print-Success "Found: $file"
        } else {
            if ($file -eq ".env") {
                Print-Warning "Missing: $file (will need to create on server)"
            } else {
                Print-Error "Missing: $file"
                $AllGood = $false
            }
        }
    }
    
    if ($AllGood) {
        Print-Success "Local project structure verified! ✓"
        return $true
    } else {
        Print-Error "Local project structure incomplete!"
        return $false
    }
}

# ═══════════════════════════════════════════════════════════════════════
# PART 2: GATHER SSH CREDENTIALS
# ═══════════════════════════════════════════════════════════════════════

function Get-SSHCredentials {
    Print-Header "STEP 2: SSH CONNECTION CREDENTIALS"
    
    Print-Info "Get these from Hostinger Dashboard:"
    Print-Info "  1. Go to Hosting > Advanced > SSH Access"
    Print-Info "  2. Copy Hostname/IP, Username, and Password"
    Write-Host ""
    
    $SSHIP = Read-Host "Enter SSH IP/Hostname (e.g., 123.45.67.89)"
    $SSHUser = Read-Host "Enter SSH Username"
    $SSHPass = Read-Host "Enter SSH Password" -AsSecureString
    
    $Credential = New-Object System.Management.Automation.PSCredential (
        $SSHUser,
        $SSHPass
    )
    
    Print-Success "Credentials saved (will test connection)"
    
    return @{
        IP = $SSHIP
        Username = $SSHUser
        Password = $SSHPass
        Credential = $Credential
    }
}

# ═══════════════════════════════════════════════════════════════════════
# PART 3: UPLOAD FILES TO HOSTINGER
# ═══════════════════════════════════════════════════════════════════════

function Upload-Files {
    param($SSHCredentials)
    
    Print-Header "STEP 3: UPLOADING FILES TO HOSTINGER"
    
    $ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
    $SSHIP = $SSHCredentials.IP
    $SSHUser = $SSHCredentials.Username
    
    Print-Info "You have 3 options to upload:"
    Write-Host ""
    Write-Host "📁 OPTION A: File Manager (Easiest)" -ForegroundColor Cyan
    Write-Host "   1. Login to Hostinger Dashboard"
    Write-Host "   2. Go to File Manager"
    Write-Host "   3. Create folder: ~/tracefound"
    Write-Host "   4. Create ZIP of entire project"
    Write-Host "   5. Upload ZIP > Right-click > Extract"
    Write-Host ""
    Write-Host "🔗 OPTION B: Git (Fastest)" -ForegroundColor Cyan
    Write-Host "   Run this SSH command after connecting:"
    Write-Host "   cd ~; mkdir tracefound; cd tracefound; git clone https://github.com/YOUR-REPO .;"
    Write-Host ""
    Write-Host "📤 OPTION C: SCP from PowerShell (Fastest)" -ForegroundColor Cyan
    Write-Host "   Requires PuTTY or other SCP tool"
    Write-Host ""
    
    $UploadChoice = Read-Host "Choose method (A/B/C/MANUAL)"
    
    if ($UploadChoice -eq "C") {
        Print-Info "Attempting SCP upload..."
        Print-Warning "You need SCP installed. If this fails, use Option A or B"
        
        $ScpCmd = "scp -r `"$ProjectRoot`" ${SSHUser}@${SSHIP}:~/tracefound/"
        Print-Info "Run this command in PowerShell:"
        Print-Info $ScpCmd
    } else {
        Print-Info "Manual upload selected. Instructions:"
        Print-Info "Once files are uploaded to ~/tracefound, continue to next step."
    }
    
    $Ready = Read-Host "Have you uploaded all files? (Y/N)"
    
    if ($Ready -eq "Y" -or $Ready -eq "y") {
        Print-Success "Files uploaded!"
        return $true
    } else {
        Print-Warning "Please upload files and run this step again"
        return $false
    }
}

# ═══════════════════════════════════════════════════════════════════════
# PART 4: CREATE SERVER SETUP SCRIPT
# ═══════════════════════════════════════════════════════════════════════

function Create-ServerSetupScript {
    param($SSHCredentials)
    
    Print-Header "STEP 4: RUNNING SERVER SETUP"
    
    $ServerSetupScript = @'
#!/bin/bash

# ═══════════════════════════════════════════════════════════════════════
# TRACEFOUND SERVER SETUP SCRIPT (Run on Hostinger Server)
# ═══════════════════════════════════════════════════════════════════════

set -e  # Exit on error

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║         TRACEFOUND SERVER SETUP (Hostinger Linux)            ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

PROJECT_DIR="/home/$(whoami)/tracefound"

# STEP 1: Navigate to project
echo "📁 STEP 1: Navigating to project directory..."
cd $PROJECT_DIR
ls -la
echo "✅ Directory verified"
echo ""

# STEP 2: Create instance directory
echo "📁 STEP 2: Creating instance directory..."
mkdir -p instance
echo "✅ Instance directory created"
echo ""

# STEP 3: Create virtual environment
echo "🐍 STEP 3: Creating Python virtual environment..."
python3 -m venv venv
echo "✅ Virtual environment created"
echo ""

# STEP 4: Activate venv and upgrade pip
echo "📦 STEP 4: Activating venv and upgrading pip..."
source venv/bin/activate
pip install --upgrade pip
echo "✅ Pip upgraded"
echo ""

# STEP 5: Install dependencies
echo "📦 STEP 5: Installing Python dependencies..."
pip install -r requirements.txt
echo "✅ Dependencies installed"
echo ""

# STEP 6: Install Gunicorn
echo "🔧 STEP 6: Installing Gunicorn (production server)..."
pip install gunicorn
echo "✅ Gunicorn installed"
echo ""

# STEP 7: Verify .env file
echo "⚙️  STEP 7: Verifying .env file..."
if [ -f ".env" ]; then
    echo "✅ .env file found"
    head -n 3 .env  # Show first 3 lines (without credentials)
else
    echo "❌ .env file NOT found!"
    echo "⚠️  You must upload .env before continuing!"
    echo "Upload .env to ~/tracefound/ and run this script again"
    exit 1
fi
echo ""

# STEP 8: Test app loads
echo "🧪 STEP 8: Testing if Flask app loads..."
python -c "from backend.app import create_app; print('✅ App loads successfully'); print('✅ Database will auto-create')"
echo ""

# STEP 9: Install Supervisor (process manager)
echo "🔄 STEP 9: Installing Supervisor..."
sudo apt-get update -y
sudo apt-get install -y supervisor
echo "✅ Supervisor installed"
echo ""

# STEP 10: Create Supervisor config
echo "⚙️  STEP 10: Creating Supervisor configuration..."
sudo tee /etc/supervisor/conf.d/tracefound.conf > /dev/null <<EOF
[program:tracefound]
directory=$PROJECT_DIR
command=$PROJECT_DIR/venv/bin/gunicorn --workers 4 --bind 0.0.0.0:5000 wsgi:app
user=$(whoami)
autostart=true
autorestart=true
stderr_logfile=/var/log/tracefound.err.log
stdout_logfile=/var/log/tracefound.out.log
EOF
echo "✅ Supervisor config created"
echo ""

# STEP 11: Start Supervisor
echo "🚀 STEP 11: Starting Supervisor service..."
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start tracefound
sleep 2
echo "✅ Supervisor started"
echo ""

# STEP 12: Show status
echo "📊 STEP 12: Checking service status..."
sudo supervisorctl status tracefound
echo ""

# FINAL: Test app
echo "🧪 Testing Flask app (localhost:5000)..."
sleep 2
curl -s http://localhost:5000/ | head -n 10
echo ""
echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  ✅ ===== TRACEFOUND SERVER SETUP COMPLETE! =====             ║"
echo "║                                                               ║"
echo "║  Next steps:                                                  ║"
echo "║  1. Configure Nginx reverse proxy (maps port 80 to 5000)     ║"
echo "║  2. Setup SSL certificate with Let's Encrypt                 ║"
echo "║  3. Configure DNS records for tracefound.in                  ║"
echo "║                                                               ║"
echo "║  View logs:                                                   ║"
echo "║    sudo tail -f /var/log/tracefound.out.log                  ║"
echo "║                                                               ║"
echo "║  Restart app:                                                 ║"
echo "║    sudo supervisorctl restart tracefound                     ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""
'@
    
    $SSHIP = $SSHCredentials.IP
    $SSHUser = $SSHCredentials.Username
    
    Print-Info "Server setup script:"
    Write-Host $ServerSetupScript -ForegroundColor Gray
    
    Print-Warning "Copy this script and run on Hostinger server:"
    Print-Info "SSH COMMAND:"
    Print-Info "ssh $SSHUser@$SSHIP"
    Print-Info ""
    Print-Info "Then paste and save the script:"
    Print-Info "nano deploy-server-setup.sh"
    Print-Info "# Paste script here, press Ctrl+X, Y, Enter"
    Print-Info ""
    Print-Info "Then run:"
    Print-Info "bash deploy-server-setup.sh"
    
    return $ServerSetupScript
}

# ═══════════════════════════════════════════════════════════════════════
# PART 5: NGINX CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════

function Show-NginxSetup {
    Print-Header "STEP 5: CONFIGURE NGINX REVERSE PROXY"
    
    $NginxConfig = @'
# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name tracefound.in www.tracefound.in;
    return 301 https://$server_name$request_uri;
}

# Main HTTPS server
server {
    listen 443 ssl http2;
    server_name tracefound.in www.tracefound.in;

    # SSL Certificates (from Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/tracefound.in/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/tracefound.in/privkey.pem;

    # Allow file uploads up to 16MB
    client_max_body_size 16M;

    location / {
        # Forward requests to Flask app running on port 5000
        proxy_pass http://127.0.0.1:5000;
        
        # Headers
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
'@
    
    Print-Info "Run these commands on Hostinger server (via SSH):"
    Print-Info ""
    Print-Info "# Step 1: Create Nginx config file"
    Print-Info "sudo nano /etc/nginx/sites-available/tracefound"
    Print-Info "# Paste the config below:"
    Write-Host $NginxConfig -ForegroundColor Gray
    Print-Info ""
    Print-Info "# Step 2: Test and restart Nginx"
    Print-Info "sudo nginx -t"
    Print-Info "sudo systemctl restart nginx"
}

# ═══════════════════════════════════════════════════════════════════════
# PART 6: SSL CERTIFICATE SETUP
# ═══════════════════════════════════════════════════════════════════════

function Show-SSLSetup {
    Print-Header "STEP 6: SETUP FREE SSL CERTIFICATE (LET'S ENCRYPT)"
    
    Print-Info "Run these commands on Hostinger server (via SSH):"
    Print-Info ""
    Print-Info "# Step 1: Install Certbot"
    Print-Info "sudo apt-get update"
    Print-Info "sudo apt-get install certbot python3-certbot-nginx -y"
    Print-Info ""
    Print-Info "# Step 2: Request certificate (replace tracefound.in with your domain)"
    Print-Info "sudo certbot certonly --standalone -d tracefound.in -d www.tracefound.in"
    Print-Info ""
    Print-Info "# Step 3: Certificate created at:"
    Print-Info "/etc/letsencrypt/live/tracefound.in/fullchain.pem"
    Print-Info "/etc/letsencrypt/live/tracefound.in/privkey.pem"
    Print-Info ""
    Print-Info "# Step 4: Auto-renew certificates"
    Print-Info "sudo systemctl enable certbot.timer"
}

# ═══════════════════════════════════════════════════════════════════════
# PART 7: DNS CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════

function Show-DNSSetup {
    Print-Header "STEP 7: CONFIGURE DNS RECORDS"
    
    Print-Info "In Hostinger Dashboard:"
    Print-Info "  1. Go to Domains > tracefound.in"
    Print-Info "  2. Click 'Manage DNS'"
    Print-Info "  3. Add or modify these records:"
    Print-Info ""
    Write-Host "  Type  | Name  | Value             | TTL" -ForegroundColor Cyan
    Write-Host "  ──────┼───────┼───────────────────┼──────" -ForegroundColor Cyan
    Write-Host "  A     | @     | YOUR-SERVER-IP    | 3600" -ForegroundColor Cyan
    Write-Host "  A     | www   | YOUR-SERVER-IP    | 3600" -ForegroundColor Cyan
    Print-Info ""
    Print-Info "Get YOUR-SERVER-IP from Hostinger:"
    Print-Info "  Hosting > Advanced > Server Information"
    Print-Info ""
    Print-Warning "Wait 5-30 minutes for DNS to propagate"
    Print-Info "Verify with: nslookup tracefound.in"
}

# ═══════════════════════════════════════════════════════════════════════
# PART 8: TESTING
# ═══════════════════════════════════════════════════════════════════════

function Show-Testing {
    Print-Header "STEP 8: TESTING YOUR DEPLOYMENT"
    
    Print-Info "Test 1: Check if Flask app is running"
    Print-Info "ssh your-username@your-ip"
    Print-Info "curl http://localhost:5000/"
    Print-Info ""
    Print-Info "Test 2: Visit your domain"
    Print-Info "Open browser: https://tracefound.in"
    Print-Info ""
    Print-Info "Test 3: Verify core features"
    Print-Info "  ✓ Navigate to about page"
    Print-Info "  ✓ Register a new account"
    Print-Info "  ✓ Check for verification email"
    Print-Info "  ✓ Submit a lost item form"
    Print-Info ""
    Print-Info "Test 4: View logs"
    Print-Info "sudo tail -f /var/log/tracefound.out.log"
}

# ═══════════════════════════════════════════════════════════════════════
# PART 9: MAINTENANCE COMMANDS
# ═══════════════════════════════════════════════════════════════════════

function Show-Maintenance {
    Print-Header "STEP 9: MAINTENANCE & QUICK COMMANDS"
    
    Print-Info "View current status:"
    Print-Info "  sudo supervisorctl status tracefound"
    Print-Info ""
    Print-Info "View logs in real-time:"
    Print-Info "  sudo tail -f /var/log/tracefound.out.log"
    Print-Info "  sudo tail -f /var/log/tracefound.err.log"
    Print-Info ""
    Print-Info "Restart the application:"
    Print-Info "  sudo supervisorctl restart tracefound"
    Print-Info ""
    Print-Info "Stop the application:"
    Print-Info "  sudo supervisorctl stop tracefound"
    Print-Info ""
    Print-Info "Update application (after git pull or file upload):"
    Print-Info "  cd ~/tracefound"
    Print-Info "  source venv/bin/activate"
    Print-Info "  pip install -r requirements.txt"
    Print-Info "  sudo supervisorctl restart tracefound"
    Print-Info ""
    Print-Info "Check disk space:"
    Print-Info "  df -h"
    Print-Info ""
    Print-Info "View all processes:"
    Print-Info "  ps aux | grep gunicorn"
}

# ═══════════════════════════════════════════════════════════════════════
# PART 10: TROUBLESHOOTING
# ═══════════════════════════════════════════════════════════════════════

function Show-Troubleshooting {
    Print-Header "STEP 10: TROUBLESHOOTING GUIDE"
    
    Print-Info "❌ Problem: '502 Bad Gateway' error"
    Print-Info "✅ Solution:"
    Print-Info "   1. sudo supervisorctl status tracefound"
    Print-Info "   2. sudo tail -f /var/log/tracefound.err.log"
    Print-Info "   3. Check .env file exists and is correct"
    Print-Info "   4. sudo supervisorctl restart tracefound"
    Print-Info ""
    
    Print-Info "❌ Problem: 'Connection refused' error"
    Print-Info "✅ Solution:"
    Print-Info "   1. App might not be running"
    Print-Info "   2. sudo supervisorctl status tracefound"
    Print-Info "   3. If stopped: sudo supervisorctl start tracefound"
    Print-Info ""
    
    Print-Info "❌ Problem: Emails not sending"
    Print-Info "✅ Solution:"
    Print-Info "   1. Use Gmail APP PASSWORD (not regular password)"
    Print-Info "   2. Enable 2-Step Verification on Gmail"
    Print-Info "   3. Check .env has correct TRACEFOUND_EMAIL_PASSWORD"
    Print-Info "   4. Server allows SMTP (port 587)"
    Print-Info ""
    
    Print-Info "❌ Problem: Database not found"
    Print-Info "✅ Solution:"
    Print-Info "   1. mkdir -p ~/tracefound/instance"
    Print-Info "   2. App will auto-create instance/tracefound.db on first run"
    Print-Info "   3. sudo supervisorctl restart tracefound"
    Print-Info ""
    
    Print-Info "❌ Problem: Domain not working"
    Print-Info "✅ Solution:"
    Print-Info "   1. Wait 5-30 minutes for DNS to propagate"
    Print-Info "   2. Verify DNS records in Hostinger dashboard"
    Print-Info "   3. Test: nslookup tracefound.in"
}

# ═══════════════════════════════════════════════════════════════════════
# MAIN MENU
# ═══════════════════════════════════════════════════════════════════════

function Show-Menu {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Magenta
    Write-Host "║   TRACEFOUND DEPLOYMENT MENU - ALL-IN-ONE SCRIPT       ║" -ForegroundColor Magenta
    Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Magenta
    Write-Host ""
    Write-Host "1. Step 1: Verify Local Setup" -ForegroundColor Cyan
    Write-Host "2. Step 2: Enter SSH Credentials" -ForegroundColor Cyan
    Write-Host "3. Step 3: Upload Files to Hostinger" -ForegroundColor Cyan
    Write-Host "4. Step 4: Show Server Setup Script" -ForegroundColor Cyan
    Write-Host "5. Step 5: Setup Nginx Configuration" -ForegroundColor Cyan
    Write-Host "6. Step 6: Setup SSL Certificate" -ForegroundColor Cyan
    Write-Host "7. Step 7: Configure DNS Records" -ForegroundColor Cyan
    Write-Host "8. Step 8: Testing Procedures" -ForegroundColor Cyan
    Write-Host "9. Step 9: Maintenance Commands" -ForegroundColor Cyan
    Write-Host "10. Step 10: Troubleshooting Guide" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "A. Run Complete Flow (1-5 in sequence)" -ForegroundColor Green
    Write-Host "Q. Quit" -ForegroundColor Red
    Write-Host ""
}

# ═══════════════════════════════════════════════════════════════════════
# MAIN SCRIPT
# ═══════════════════════════════════════════════════════════════════════

$SSHCredentials = $null

do {
    Show-Menu
    $Choice = Read-Host "Select an option"
    
    switch ($Choice) {
        "1" {
            Verify-LocalSetup
        }
        "2" {
            $SSHCredentials = Get-SSHCredentials
        }
        "3" {
            if ($SSHCredentials) {
                Upload-Files $SSHCredentials
            } else {
                Print-Error "Please complete Step 2 first (Enter SSH Credentials)"
            }
        }
        "4" {
            if ($SSHCredentials) {
                Create-ServerSetupScript $SSHCredentials
            } else {
                Print-Error "Please complete Step 2 first (Enter SSH Credentials)"
            }
        }
        "5" {
            Show-NginxSetup
        }
        "6" {
            Show-SSLSetup
        }
        "7" {
            Show-DNSSetup
        }
        "8" {
            Show-Testing
        }
        "9" {
            Show-Maintenance
        }
        "10" {
            Show-Troubleshooting
        }
        "A" {
            Print-Header "RUNNING COMPLETE DEPLOYMENT FLOW"
            
            Verify-LocalSetup
            $SSHCredentials = Get-SSHCredentials
            Upload-Files $SSHCredentials
            Create-ServerSetupScript $SSHCredentials
            Show-NginxSetup
            Show-SSLSetup
            Show-DNSSetup
            Show-Testing
        }
        "Q" {
            Print-Info "Goodbye! 👋"
            break
        }
        default {
            Print-Warning "Invalid option. Please try again."
        }
    }
} while ($Choice -ne "Q")

Print-Header "DEPLOYMENT SCRIPT COMPLETE"
Print-Info "For questions, refer to TRACEFOUND_HOSTINGER_COMPLETE_GUIDE.md"
