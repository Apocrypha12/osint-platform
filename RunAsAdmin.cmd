@echo off
REM Setup OSINT Platform Task Scheduler - Run as Administrator
REM Right-click this file and select "Run as Administrator"

echo.
echo ============================================
echo OSINT Platform Task Scheduler Setup
echo ============================================
echo.
echo This script will create a Windows Task Scheduler entry
echo to automatically run the OSINT scheduler daily at 2 AM.
echo.
echo Press any key to continue (Ctrl+C to cancel)...
pause

REM Run the PowerShell script with admin privileges
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_scheduler_task.ps1"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ============================================
    echo Setup completed successfully!
    echo ============================================
    echo.
    echo The task "OSINT Platform Scheduler" has been created.
    echo It will run daily at 2:00 AM.
    echo.
    echo You can verify the task in Task Scheduler:
    echo 1. Press Win+R and type: taskschd.msc
    echo 2. Look for "OSINT Platform Scheduler"
    echo.
) else (
    echo.
    echo ============================================
    echo Setup failed - make sure to run as Administrator!
    echo ============================================
    echo.
    echo Instructions:
    echo 1. Right-click this file (RunAsAdmin.cmd)
    echo 2. Select "Run as Administrator"
    echo 3. Click "Yes" when prompted by User Account Control
    echo.
)

pause
