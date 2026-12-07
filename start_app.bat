@echo off
setlocal EnableExtensions

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

echo ==================================================
echo   InterviewGPT - Portable Launcher
echo ==================================================
echo.

REM 1. Check real Python, Node.js, and npm installations (catches Windows Store stub)
python --version >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python 3.11+ is not installed or not configured in PATH.
    echo Download Python from https://www.python.org/downloads/ and check "Add Python to PATH".
    pause
    exit /b 1
)

node --version >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Node.js 18+ is not installed or not in PATH.
    echo Download Node.js LTS from https://nodejs.org/
    pause
    exit /b 1
)

call npm --version >nul 2>nul
if errorlevel 1 (
    echo [ERROR] npm is not available in PATH.
    echo Please reinstall Node.js LTS from https://nodejs.org/
    pause
    exit /b 1
)

REM 2. Create or repair Python virtual environment (handles folders copied from another laptop or missing pip)
set "VENV_DIR=%ROOT%\backend\.venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "NEED_VENV=0"

if not exist "%VENV_PY%" (
    set "NEED_VENV=1"
) else (
    "%VENV_PY%" -c "import sys; print(sys.prefix)" >nul 2>nul
    if errorlevel 1 (
        echo [INFO] Existing backend\.venv came from another machine/path. Recreating cleanly...
        rmdir /S /Q "%VENV_DIR%" >nul 2>nul
        set "NEED_VENV=1"
    )
)

if "%NEED_VENV%"=="1" (
    echo [1/5] Creating Python virtual environment in backend\.venv...
    python -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo [ERROR] Failed to create Python virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [1/5] Python virtual environment found.
)

"%VENV_PY%" -m pip --version >nul 2>nul
if errorlevel 1 (
    echo [INFO] Restoring pip inside backend\.venv...
    "%VENV_PY%" -m ensurepip --default-pip >nul 2>nul
    "%VENV_PY%" -m pip --version >nul 2>nul
    if errorlevel 1 (
        echo [INFO] Recreating incomplete backend\.venv...
        rmdir /S /Q "%VENV_DIR%" >nul 2>nul
        python -m venv "%VENV_DIR%"
        "%VENV_PY%" -m ensurepip --default-pip >nul 2>nul
        "%VENV_PY%" -m pip --version >nul 2>nul
        if errorlevel 1 (
            echo [ERROR] Could not initialize pip inside backend\.venv.
            pause
            exit /b 1
        )
    )
)

REM 3. Install missing backend Python dependencies
echo [2/5] Checking backend Python dependencies...
"%VENV_PY%" -c "import fastapi, uvicorn, sqlalchemy, pymysql, google.genai, pymupdf, docx, olefile, reportlab, slowapi, pydantic_settings, email_validator, argon2, jwt" >nul 2>nul
if errorlevel 1 (
    echo Installing backend Python dependencies from requirements.txt...
    "%VENV_PY%" -m pip install -r "%ROOT%\backend\requirements.txt"
    if errorlevel 1 (
        echo [ERROR] Failed to install backend Python dependencies. Check your internet connection.
        pause
        exit /b 1
    )
)

REM 4. Install or repair frontend dependencies
echo [3/5] Checking frontend dependencies...
pushd "%ROOT%\frontend"
node -e "require.resolve('vite'); require.resolve('react'); require.resolve('axios'); require.resolve('recharts'); require.resolve('lucide-react')" >nul 2>nul
if errorlevel 1 (
    echo Installing frontend npm dependencies...
    call npm install
    if errorlevel 1 (
        popd
        echo [ERROR] Failed to install frontend npm packages. Check your internet connection.
        pause
        exit /b 1
    )
)
popd

REM 5. Ensure .env files exist and validate configuration + database connectivity
echo [4/5] Checking environment configuration and database...
if not exist "%ROOT%\frontend\.env" (
    copy /Y "%ROOT%\frontend\.env.example" "%ROOT%\frontend\.env" >nul
    echo Created frontend\.env from frontend\.env.example
)

if not exist "%ROOT%\backend\.env" (
    copy /Y "%ROOT%\backend\.env.example" "%ROOT%\backend\.env" >nul
    echo.
    echo [SETUP REQUIRED] Created backend\.env from template.
    echo Please edit backend\.env and fill in:
    echo   - DATABASE_URL ^(your shared Hosted MySQL or local MySQL URL^)
    echo   - JWT_SECRET_KEY ^(any random 32+ character string^)
    echo   - GEMINI_API_KEY ^(or GROQ_API_KEY if AI_PROVIDER=groq^)
    echo Then double-click start_app.bat again.
    pause
    exit /b 1
)

pushd "%ROOT%\backend"
"%VENV_PY%" -m app.core.preflight
set "PREFLIGHT_ERR=%errorlevel%"
popd
if not "%PREFLIGHT_ERR%"=="0" (
    echo.
    echo [FAILED] Startup aborted due to configuration or database error above.
    pause
    exit /b 1
)

REM 6. Start Backend and Frontend servers
echo [5/5] Starting InterviewGPT Backend and Frontend...
start "InterviewGPT Backend" /D "%ROOT%\backend" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
start "InterviewGPT Frontend" /D "%ROOT%\frontend" cmd /k "npm run dev"

echo Waiting for backend and frontend servers to become ready...
powershell -NoProfile -Command "$deadline = (Get-Date).AddSeconds(40); while ((Get-Date) -lt $deadline) { try { $b = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 2; $f = Invoke-WebRequest -Uri 'http://127.0.0.1:5173' -UseBasicParsing -TimeoutSec 2; if ($b.status -eq 'ok' -and $f.StatusCode -eq 200) { exit 0 } } catch {}; Start-Sleep -Milliseconds 700 }; exit 1"
if errorlevel 1 (
    echo [WARNING] Servers are taking longer than expected. Refresh http://localhost:5173 in a few seconds.
) else (
    echo [READY] Backend, Database, and Frontend are online!
)

start "" "http://localhost:5173"
echo.
echo InterviewGPT is running at http://localhost:5173
echo Keep the Backend and Frontend terminal windows open while using the app.
endlocal
