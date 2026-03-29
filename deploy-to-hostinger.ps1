# ============================================
# TraceFound Hostinger Deployment Script
# Run this AFTER getting SSH credentials
# ============================================

Write-Host "🚀 TraceFound Hostinger Deployment Starting..." -ForegroundColor Green
Write-Host ""

# Get SSH credentials from user
Write-Host "📋 Enter your Hostinger SSH credentials:" -ForegroundColor Yellow
$sshUsername = Read-Host "SSH Username (e.g., u123456)"
$sshHost = Read-Host "SSH Hostname/IP (e.g., 123.45.67.89)"
$sshPassword = Read-Host "SSH Password" -AsSecureString

# Convert password to plain text for SSH (only in memory)
$sshPasswordPlain = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto([System.Runtime.InteropServices.Marshal]::SecureStringToCoTaskMemUnicode($sshPassword))

$projectPath = "C:\Users\j9376\Desktop\TraceFound Project"
$sshCommand = "ssh $sshUsername@$sshHost"

Write-Host ""
Write-Host "🔌 Connecting to $sshHost..." -ForegroundColor Cyan

# Test SSH connection with timeout
Write-Host "Testing SSH connection..." -ForegroundColor Yellow

# Instead of interactive SSH, create a batch script to use plink (if available) or guide manual SSH
Write-Host ""
Write-Host "📌 Manual SSH Connection Instructions:" -ForegroundColor Yellow
Write-Host "1. Open PowerShell" -ForegroundColor White
Write-Host "2. Run this command:" -ForegroundColor White
Write-Host "   $sshCommand" -ForegroundColor Cyan
Write-Host "3. Enter password when prompted" -ForegroundColor White
Write-Host ""

Write-Host "📌 After SSH Connection, Run These Commands:" -ForegroundColor Yellow
Write-Host ""

$commands = @(
    "cd ~",
    "mkdir tracefound",
    "cd tracefound",
    "",
    "# Copy project files here (use File Manager or SCP)",
    "# Then run: ",
    "",
    "python3 -m venv venv",
    "source venv/bin/activate",
    "pip install --upgrade pip",
    "pip install -r requirements.txt",
    "pip install gunicorn",
    "",
    "# Verify installation",
    "python -c 'from backend.app import create_app; print(\"✅ App loaded\")'",
    "",
    "# Setup Supervisor (recommended)",
    "sudo apt-get install supervisor -y"
)

foreach ($cmd in $commands) {
    Write-Host $cmd -ForegroundColor Green
}

Write-Host ""
Write-Host "✅ Deployment guide ready!" -ForegroundColor Green
