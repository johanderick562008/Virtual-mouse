@echo off
rem Virtual Mouse installer for Windows: run it from Command Prompt, or double-click it.
rem It runs install.ps1 (readable in this folder) for this one run only; your PC's settings are not changed.
cd /d "%~dp0"
rem Opened from inside the ZIP (Windows runs it from a temporary folder), or files are missing:
rem download the app to your user folder and install it from there instead.
if not exist "%~dp0install.ps1" goto download
echo "%~dp0." | findstr /i /l /c:"\AppData\Local\Temp" /c:".zip" >nul && goto download
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
if errorlevel 1 (
    echo.
    echo Installation did not finish. See the messages above.
    pause
    exit /b 1
)
exit /b 0

:download
echo This was opened from inside the ZIP file, so the app will be installed in your user folder instead.
powershell -NoProfile -c "irm https://raw.githubusercontent.com/johanderick562008/Virtual-mouse/main/get.ps1 | iex"
pause
