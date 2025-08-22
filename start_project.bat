@echo off
echo ==========================================
echo    UPI Screenshot Detector - Quick Start
echo ==========================================
echo.

echo Starting Backend Server...
cd /d "C:\ALL\Pushti's Codes\Codes\Advanced\Projects\UPI\server"
start "UPI Backend" cmd /k "python main.py"

echo Waiting 5 seconds for backend to start...
timeout /t 5 /nobreak >nul

echo Starting Frontend...
cd /d "C:\ALL\Pushti's Codes\Codes\Advanced\Projects\UPI\client"
start "UPI Frontend" cmd /k "npm run dev"

echo.
echo ==========================================
echo Backend: http://localhost:8000
echo Frontend: http://localhost:3000
echo ==========================================
echo.
echo Press any key to close this window...
pause >nul
