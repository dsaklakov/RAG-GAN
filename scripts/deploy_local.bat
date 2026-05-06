@echo off
setlocal
cd /d "%~dp0.."

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.10+ from https://www.python.org/downloads/ and check "Add python.exe to PATH".
  exit /b 1
)

python -c "import pydantic" >nul 2>nul
if errorlevel 1 (
  echo Installing minimal demo dependency: pydantic
  python -m pip install "pydantic>=2.7.0"
  if errorlevel 1 exit /b 1
)

python -m backend.seed_examples
if errorlevel 1 exit /b 1

if "%PORT%"=="" set "PORT=8000"
echo.
echo Awareness RAG demo will be available at http://localhost:%PORT%
echo Press Ctrl+C to stop the server.
echo.
python -m backend.app.local_server
