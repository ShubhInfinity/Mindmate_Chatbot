@echo off
cd /d "%~dp0"
set "PATH=%LOCALAPPDATA%\Programs\nodejs;%PATH%"

echo Starting MindMate Python Backend (http://127.0.0.1:8000)...
start "MindMate Backend" cmd /k "cd /d "%~dp0" && backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload"

timeout /t 2 /nobreak >nul

echo Starting MindMate Next.js Frontend (http://localhost:3000)...
start "MindMate Frontend" cmd /k "cd /d "%~dp0" && set "PATH=%LOCALAPPDATA%\Programs\nodejs;%PATH%" && pnpm.cmd dev"

timeout /t 4 /nobreak >nul
start http://localhost:3000
