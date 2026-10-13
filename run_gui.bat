@echo off
setlocal
echo ========================================
echo Amazon Video Maker (Amz Tube Pro v6.7)
echo ========================================
echo.

cd /d "%~dp0"

REM Check for Python executable (Embedded > Virtualenv > System Python)
if exist ".\python-3.13.11-embed\python.exe" (
    echo Using Embedded Python environment...
    .\python-3.13.11-embed\python.exe web_app\app.py
) else if exist ".\pyembd-3139\python.exe" (
    echo Using Embedded Python environment...
    .\pyembd-3139\python.exe web_app\app.py
) else if exist ".\venv\Scripts\python.exe" (
    echo Using Virtualenv Python...
    .\venv\Scripts\python.exe web_app\app.py
) else if exist ".\.venv\Scripts\python.exe" (
    echo Using .venv Python...
    .\.venv\Scripts\python.exe web_app\app.py
) else (
    echo Using System Python...
    python web_app\app.py
)

if %errorlevel% neq 0 (
    echo.
    echo An error occurred while running the application.
)

pause