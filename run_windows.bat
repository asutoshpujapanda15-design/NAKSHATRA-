@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ================================================
echo   Nakshatra - Vedic Astrology App Launcher
echo ================================================
echo.

REM --- Check Python is installed ---
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python is not installed or not on PATH.
    echo Install it from https://www.python.org/downloads/
    echo IMPORTANT: check "Add python.exe to PATH" during install.
    echo.
    pause
    exit /b 1
)

REM --- Check .env exists with a real key ---
if not exist ".env" (
    echo [ERROR] No .env file found in this folder.
    echo.
    echo Please create a file named .env right here containing:
    echo   OPENAI_API_KEY=your_real_key_here
    echo   OPENAI_MODEL=gpt-5-mini
    echo.
    pause
    exit /b 1
)

findstr /C:"your_api_key_here" .env >nul
if not errorlevel 1 (
    echo [ERROR] .env still has the placeholder key.
    echo Open .env and replace your_api_key_here with your real OpenAI API key.
    echo.
    pause
    exit /b 1
)

cd backend

REM --- Create venv if missing ---
if not exist "venv\Scripts\python.exe" (
    echo Setting up Python environment for the first time, please wait...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create the virtual environment.
        pause
        exit /b 1
    )
)

REM --- Install dependencies ---
echo Installing/checking dependencies...
venv\Scripts\python.exe -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies. See errors above.
    pause
    exit /b 1
)

REM --- Load variables from ..\.env ---
for /f "usebackq eol=# tokens=1,* delims==" %%A in ("..\.env") do (
    set "%%A=%%B"
)

echo.
echo Starting the server...
echo Your browser will open automatically in a few seconds.
echo (Leave this window open while using the app. Close it to stop the server.)
echo.

start "" /min cmd /c "timeout /t 3 /nobreak >nul & start http://localhost:8000"

venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000

echo.
echo Server stopped.
pause
