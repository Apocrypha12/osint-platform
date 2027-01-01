@echo off
REM Start OSINT Platform Electron App
REM Double-click this file to launch the app

echo.
echo ============================================
echo OSINT Platform - Desktop Application
echo ============================================
echo.
echo Starting the app...
echo.

cd /d "%~dp0"

REM Start React dev server and Electron in separate processes
start cmd /k "npm run react-start"
timeout /t 5 /nobreak
start cmd /k "npm run electron"

echo.
echo ============================================
echo App launched! Check your taskbar for windows.
echo ============================================
echo.
pause
