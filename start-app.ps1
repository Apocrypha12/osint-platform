# Start OSINT Platform Electron App
# Right-click and select "Run with PowerShell"

Write-Host ""
Write-Host "============================================"
Write-Host "OSINT Platform - Desktop Application"
Write-Host "============================================"
Write-Host ""
Write-Host "Starting the app..." -ForegroundColor Green
Write-Host ""

cd C:\Users\djstr\osint-platform

# Start React dev server in background
Start-Process powershell -ArgumentList "-NoExit -Command `"npm run react-start`""

# Wait for React to start
Start-Sleep -Seconds 5

# Start Electron app in background
Start-Process powershell -ArgumentList "-NoExit -Command `"npm run electron`""

Write-Host "============================================"
Write-Host "App launched! Check your taskbar for windows."
Write-Host "============================================"
Write-Host ""
Write-Host "The app will open in a new window."
Write-Host "Press Ctrl+C in either window to stop."
Write-Host ""
