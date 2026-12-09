@echo off
cd /d "%~dp0"

echo Starting Radio Intelligence System...

start "BACKEND" cmd /k "cd backend && py -m uvicorn app.main:app --reload --port 8000"

timeout /t 4 /nobreak >nul

start "FRONTEND" cmd /k "cd frontend && npm.cmd run dev -- --port 5173"

timeout /t 5 /nobreak >nul

start http://localhost:5173/dashboard

echo.
echo Backend and frontend launched.
echo Dashboard: http://localhost:5173/dashboard
echo.
pause