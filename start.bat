@echo off
setlocal
set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"
set "VENV=%BACKEND%\.venv"

where py >nul 2>nul
if not errorlevel 1 (
    set "PYTHON=py -3"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python 3 is required. Install Python 3.12 or newer and try again.
        pause
        exit /b 1
    )
    set "PYTHON=python"
)

where node >nul 2>nul
if errorlevel 1 (
    echo Node.js is required. Install Node.js 20 or newer and try again.
    pause
    exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
    echo npm is required. Install Node.js 20 or newer and try again.
    pause
    exit /b 1
)

if not exist "%ROOT%.env" (
    copy "%ROOT%.env.example" "%ROOT%.env" >nul
    if errorlevel 1 goto :error
    echo Created .env from .env.example. Review its settings before continuing.
)
if not exist "%FRONTEND%\.env" (
    copy "%FRONTEND%\.env.example" "%FRONTEND%\.env" >nul
    if errorlevel 1 goto :error
    echo Created frontend\.env from frontend\.env.example.
)

if not exist "%VENV%\Scripts\python.exe" (
    echo Creating the backend virtual environment...
    %PYTHON% -m venv "%VENV%"
    if errorlevel 1 goto :error
)

echo Installing/checking backend packages...
"%VENV%\Scripts\python.exe" -m pip install -r "%BACKEND%\requirements.txt"
if errorlevel 1 goto :error

if not exist "%FRONTEND%\node_modules\.bin\vite.cmd" (
    echo Installing frontend packages...
    call npm --prefix "%FRONTEND%" install
    if errorlevel 1 goto :error
)

echo Applying database migrations...
pushd "%BACKEND%"
"%VENV%\Scripts\alembic.exe" upgrade head
if errorlevel 1 (
    popd
    goto :error
)
echo Seeding initial data...
"%VENV%\Scripts\python.exe" -m app.scripts.seed
if errorlevel 1 (
    popd
    goto :error
)
popd

echo Starting SkillBridge AI at http://localhost:5173 (API: http://localhost:8000/docs)
start "SkillBridge AI API" /D "%BACKEND%" "%VENV%\Scripts\python.exe" -m uvicorn app.main:app --reload --port 8000
start "SkillBridge AI Frontend" /D "%FRONTEND%" cmd /k npm run dev -- --host 127.0.0.1
echo Both services are starting in separate windows. Close those windows to stop them.
exit /b 0

:error
echo.
echo Startup failed. Check the error above. Ensure PostgreSQL is running and the database in .env exists.
pause
exit /b 1
