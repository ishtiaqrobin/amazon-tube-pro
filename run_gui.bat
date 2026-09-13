@echo off
cd /d "%~dp0"
echo Starting Amazon Video Maker Web UI...
"%~dp0python-3.13.11-embed\python.exe" web_app/app.py
pause