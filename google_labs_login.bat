@echo off
setlocal
title Google Labs Login - Amz Tube Pro
cd /d "%~dp0"

echo ============================================================
echo  Google Labs Login Helper
echo ============================================================
echo.
echo  This opens a Chrome window so you can sign in to the
echo  Google account that has your Google AI Pro subscription.
echo.
echo  You only need to do this ONCE. The session is saved and
echo  reused for every thumbnail from then on.
echo.
echo ============================================================
echo.
pause

if exist ".\python-3.13.11-embed\python.exe" (
    .\python-3.13.11-embed\python.exe app_files\google_labs_login.py
) else (
    python app_files\google_labs_login.py
)

echo.
echo ============================================================
echo  Done. Press any key to close this window.
echo ============================================================
pause >nul
