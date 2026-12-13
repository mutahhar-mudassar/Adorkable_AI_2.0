@echo off
REM ================================================================
REM  Adorkable AI - run on this laptop with the two demo accounts
REM  Double-click this file from the project folder.
REM ================================================================
cd /d "%~dp0"

if not exist venv (
    echo First run: creating the virtual environment and installing libraries.
    echo This takes 5-10 minutes once.
    python -m venv venv
    call venv\Scripts\activate
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate
    echo Adding the libraries Mood Match needs...
    pip install -q email-validator greenlet
)

echo Creating the demo accounts...
python seed_demo_profiles.py
if errorlevel 1 (
    echo.
    echo Could not create the demo accounts. Read the message above, then try again.
    pause
    exit /b 1
)

echo Starting the backend in a new window (port 8006)...
start "Adorkable AI backend" cmd /k "cd /d "%~dp0" && venv\Scripts\activate && python -m uvicorn backend.main:app --host 127.0.0.1 --port 8006"

echo Waiting for the backend to load...
timeout /t 20 /nobreak >nul

echo Opening the app at http://localhost:8501
cd frontend
python -m streamlit run app.py --server.port 8501
