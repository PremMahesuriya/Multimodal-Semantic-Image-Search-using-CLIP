@echo off
echo ===================================================
echo   Starting ClipSearch (Backend + Frontend)
echo ===================================================
echo Launching Backend server in a new window...
start "ClipSearch Backend (FastAPI)" "%~dp0run_backend.bat"
timeout /t 3 /nobreak >nul
echo Launching Frontend server in a new window...
start "ClipSearch Frontend (Vite)" "%~dp0run_frontend.bat"
echo.
echo ===================================================
echo Both servers started!
echo Once Vite is ready, open your browser at:
echo http://localhost:5173/
echo ===================================================
