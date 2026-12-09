@echo off
cd /d "%~dp0"
python market_scanner.py --web-dashboard >nul 2>&1
start "" "%~dp0reports\dashboard.html"
