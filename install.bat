@echo off
rem Virtual Mouse installer for Windows: run it from Command Prompt, or double-click it.
rem It runs install.ps1 (readable in this folder) for this one run only; your PC's settings are not changed.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
if errorlevel 1 (
    echo.
    echo Installation did not finish. See the messages above.
    pause
    exit /b 1
)
