@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Start-CareerPilot.bat first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r backend\requirements-semantic.txt
if errorlevel 1 goto failed
set "PYTHONPATH=%CD%\backend"
".venv\Scripts\python.exe" -c "from app.models.embedding_model import semantic_model; m=semantic_model(); v=m.encode(['Python software development','Python programming','gardening'],normalize_embeddings=True); assert float(v[0] @ v[1]) > float(v[0] @ v[2]); print('Semantic smoke test passed')"
if errorlevel 1 goto failed
echo ready>".venv\semantic-ready"
echo Restart CareerPilot to enable MiniLM.
pause
exit /b 0
:failed
echo Setup or model test failed.
pause
exit /b 1
