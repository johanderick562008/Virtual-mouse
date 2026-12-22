@echo off
rem Removes the Virtual Mouse shortcuts (runs uninstall.ps1). Delete this folder afterwards if you like.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1"
pause
