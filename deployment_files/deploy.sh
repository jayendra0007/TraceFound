#!/bin/bash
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
