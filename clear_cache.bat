@echo off
REM ============================================================
REM  Clear all caches for Amz Tube Pro
REM  Use this if the app shows old code after editing files.
REM ============================================================
setlocal
cd /d "%~dp0"

echo ========================================
echo  Clearing caches...
echo ========================================
echo.

REM 1. Python bytecode caches (the usual culprit: stale .pyc files
REM    compiled by a different Python version than the one that runs).
for /d /r "app_files" %%d in (__pycache__) do (
    if exist "%%d" (
        echo   Removing %%d
        rmdir /s /q "%%d"
    )
)
for /d /r "web_app" %%d in (__pycache__) do (
    if exist "%%d" (
        echo   Removing %%d
        rmdir /s /q "%%d"
    )
)

REM 2. Leftover .pyc files outside __pycache__ folders.
del /s /q "app_files\*.pyc" 2>nul
del /s /q "web_app\*.pyc" 2>nul

REM 3. Temporary render/preview leftovers.
if exist "web_app\static\previews" (
    del /q "web_app\static\previews\*.mp3" 2>nul
    echo   Cleared TTS previews
)

echo.
echo ========================================
echo  Cache cleared successfully.
echo.
echo  Next steps:
echo    1. Close the browser tab completely
echo       (or press Ctrl+Shift+R on the page)
echo    2. Restart the app with run_gui.bat
echo ========================================
echo.
pause
