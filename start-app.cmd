@echo off
title OSINT Platform
cd /d "%~dp0"
echo Starting OSINT Platform. Keep this window open while you use the app.
call npm run dev
if errorlevel 1 pause
