@echo off
echo ===================================================
echo   Starting ClipSearch FastAPI Backend Server
echo ===================================================
cd /d "%~dp0"
call backend\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 8000 --reload
pause
