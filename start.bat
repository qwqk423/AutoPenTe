@echo off
chcp 65001 >nul
echo Starting AutoPenTe on Windows...

:: Activate fnm Node.js environment (if available)
where fnm >nul 2>nul
if %errorlevel% == 0 (
    echo Activating fnm Node.js...
    for /f "tokens=*" %%a in ('fnm env --use-on-cd') do call %%a
)

:: Activate Conda environment
call D:\anaconda3\Scripts\activate.bat AutoPenTe

:: Start backend
cd backend
echo Starting backend server...
start "AutoPenTe Backend" cmd /k "python -m uvicorn app:app --host 0.0.0.0 --port 8002 --reload"
cd ..

:: Start frontend (only if npm is available)
where npm >nul 2>nul
if %errorlevel% == 0 (
    cd frontend
    echo Starting frontend dev server...
    start "AutoPenTe Frontend" cmd /k "npm run dev"
    cd ..
    echo.
    echo AutoPenTe started!
    echo Backend: http://localhost:8002
    echo Frontend: http://localhost:3000
) else (
    echo.
    echo Backend started!
    echo Frontend skipped - npm not found.
    echo Please ensure fnm is installed and Node.js is activated.
    echo.
    echo Backend: http://localhost:8002
)
pause
