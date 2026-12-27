@echo off
setlocal
cd /d "%~dp0"
if not exist .venv (
  py -3.12 -m venv .venv
  if errorlevel 1 (
    echo Python 3.12 is required. Install Python 3.12, then run this file again.
    pause
    exit /b 1
  )
)
call .venv\Scripts\activate.bat
python -c "import sys; assert sys.version_info[:2] == (3, 12), 'This project environment must use Python 3.12'"
if errorlevel 1 (
  echo Your .venv was created with another Python version. Delete the .venv folder and run this file again.
  pause
  exit /b 1
)
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Check your internet connection and Python 3.12 installation.
  pause
  exit /b 1
)
echo Twiggy Genie is starting at http://127.0.0.1:8000
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8000"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
