@echo off
cd /d "%~dp0"
title Quant Science Spot - Live Dashboard & Mobile LAN Server
python dashboard_server.py
if errorlevel 1 (
    python web_dashboard.py >nul 2>&1
    start "" "%~dp0reports\dashboard.html"
)
