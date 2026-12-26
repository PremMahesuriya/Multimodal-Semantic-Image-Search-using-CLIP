@echo off
echo ===================================================
echo   Starting ClipSearch Vite / React Frontend Server
echo ===================================================
cd /d "%~dp0frontend"
call npm.cmd run dev
pause
