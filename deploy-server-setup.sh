#!/bin/bash
# ============================================
# TraceFound Complete Server Setup Script
# Run this on Hostinger server after uploading files
# ============================================

set -e  # Exit on error

echo "🚀 TraceFound Server Setup Starting..."
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Step 1: Create project directory structure
echo -e "${YELLOW}📁 Step 1: Setting up directories...${NC}"
cd ~
if [ ! -d "tracefound" ]; then
    mkdir tracefound
    echo -e "${GREEN}✅ Created tracefound directory${NC}"
else
    echo -e "${GREEN}✅ tracefound directory already exists${NC}"
fi
cd tracefound

# Step 2: Create instance directory for database
echo -e "${YELLOW}📁 Step 2: Creating database directory...${NC}"
mkdir -p instance
echo -e "${GREEN}✅ Created instance directory${NC}"

# Step 3: Create virtual environment
echo -e "${YELLOW}⚙️  Step 3: Creating Python virtual environment...${NC}"
python3 --version
python3 -m venv venv
source venv/bin/activate
echo -e "${GREEN}✅ Virtual environment created and activated${NC}"

# Step 4: Upgrade pip
echo -e "${YELLOW}📦 Step 4: Upgrading pip...${NC}"
pip install --upgrade pip --quiet
echo -e "${GREEN}✅ Pip upgraded${NC}"

# Step 5: Install requirements
echo -e "${YELLOW}📦 Step 5: Installing Python dependencies...${NC}"
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt --quiet
    echo -e "${GREEN}✅ Dependencies installed${NC}"
else
    echo -e "${RED}❌ requirements.txt not found!${NC}"
    exit 1
fi

# Step 6: Install Gunicorn
echo -e "${YELLOW}📦 Step 6: Installing Gunicorn...${NC}"
pip install gunicorn --quiet
echo -e "${GREEN}✅ Gunicorn installed${NC}"

# Step 7: Verify .env file
echo -e "${YELLOW}🔐 Step 7: Checking .env file...${NC}"
if [ -f ".env" ]; then
    echo -e "${GREEN}✅ .env file found${NC}"
else
    echo -e "${RED}❌ .env file NOT found - Please upload it!${NC}"
    exit 1
fi

# Step 8: Test app loading
echo -e "${YELLOW}✅ Step 8: Testing app installation...${NC}"
python -c "from backend.app import create_app; print('✅ App loaded successfully')" || exit 1

# Step 9: Install Supervisor
echo -e "${YELLOW}⚙️  Step 9: Installing Supervisor...${NC}"
sudo apt-get update --quiet
sudo apt-get install supervisor -y --quiet
echo -e "${GREEN}✅ Supervisor installed${NC}"

# Step 10: Create Supervisor config
echo -e "${YELLOW}⚙️  Step 10: Creating Supervisor configuration...${NC}"
sudo tee /etc/supervisor/conf.d/tracefound.conf > /dev/null << EOF
[program:tracefound]
directory=$HOME/tracefound
command=$HOME/tracefound/venv/bin/gunicorn --workers 4 --bind 0.0.0.0:5000 wsgi:app
user=$(whoami)
autostart=true
autorestart=true
stderr_logfile=/var/log/tracefound.err.log
stdout_logfile=/var/log/tracefound.out.log
EOF
echo -e "${GREEN}✅ Supervisor config created${NC}"

# Step 11: Start Supervisor
echo -e "${YELLOW}🚀 Step 11: Starting application with Supervisor...${NC}"
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start tracefound
echo -e "${GREEN}✅ Application started${NC}"

# Step 12: Check status
echo -e "${YELLOW}📊 Step 12: Checking application status...${NC}"
sleep 2
sudo supervisorctl status tracefound

echo ""
echo -e "${GREEN}✅ ===== DEPLOYMENT COMPLETE! =====${NC}"
echo ""
echo "📋 Next Steps:"
echo "1. Configure Nginx reverse proxy"
echo "2. Setup SSL certificate with Let's Encrypt"
echo "3. Configure DNS records"
echo "4. Test: curl http://localhost:5000/"
echo ""
echo "View logs:"
echo "  sudo tail -f /var/log/tracefound.out.log"
echo ""
