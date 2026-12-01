@echo off
cd /d %~dp0
where py >nul 2>nul
if errorlevel 1 (echo Install Python 3.11 or 3.12 first & pause & exit /b 1)
py -3.11 -m venv .venv
if errorlevel 1 py -3.12 -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env copy .env.example .env
echo.
echo SUPER AI CHIP 0 Advanced is starting at http://127.0.0.1:8000
uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
