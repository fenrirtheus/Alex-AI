@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Please run install-windows.bat first.
  pause
  exit /b 1
)
start "Alex AI Server" cmd /k "cd /d "%~dp0" && .venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8000"
timeout /t 3 >nul
start "" http://127.0.0.1:8000
