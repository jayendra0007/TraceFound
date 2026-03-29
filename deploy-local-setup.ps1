# ============================================
# TraceFound Local Setup Script
# Run this FIRST on your Windows PowerShell
# ============================================

Write-Host "🚀 TraceFound Local Setup Starting..." -ForegroundColor Green
Write-Host ""

# Set working directory
$projectPath = "C:\Users\j9376\Desktop\TraceFound Project"
Set-Location $projectPath
Write-Host "📁 Project Path: $projectPath" -ForegroundColor Cyan

# Check if .env exists
if (Test-Path ".env") {
    Write-Host "✅ .env file exists" -ForegroundColor Green
} else {
    Write-Host "❌ .env file NOT found" -ForegroundColor Red
    exit 1
}

# Verify project structure
$requiredFolders = @("backend", "frontend", "deployment_files")
foreach ($folder in $requiredFolders) {
    if (Test-Path $folder) {
        Write-Host "✅ Folder '$folder' exists" -ForegroundColor Green
    } else {
        Write-Host "❌ Folder '$folder' NOT found" -ForegroundColor Red
        exit 1
    }
}

# Check if requirements.txt exists
if (Test-Path "requirements.txt") {
    Write-Host "✅ requirements.txt exists" -ForegroundColor Green
} else {
    Write-Host "❌ requirements.txt NOT found" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "✅ All local setup checks PASSED!" -ForegroundColor Green
Write-Host ""
Write-Host "📋 Next Steps:" -ForegroundColor Yellow
Write-Host "1. Get SSH credentials from Hostinger dashboard"
Write-Host "2. Run: .\deploy-to-hostinger.ps1"
Write-Host ""
