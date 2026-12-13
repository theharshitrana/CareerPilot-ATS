@echo off
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (echo Install Python and add it to PATH first. & pause & exit /b 1)
where npm >nul 2>&1
if errorlevel 1 (echo Install Node.js 22 or newer first. & pause & exit /b 1)
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
if errorlevel 1 goto failed
pushd frontend
call npm ci
if errorlevel 1 (popd & goto failed)
call npm run build
if errorlevel 1 (popd & goto failed)
popd
start "" powershell -NoProfile -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:8000/desktop'"
if exist ".venv\semantic-ready" set CAREERPILOT_SEMANTIC=1
cd backend
"..\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
exit /b
:failed
echo Setup failed. Read the error above.
pause
exit /b 1
