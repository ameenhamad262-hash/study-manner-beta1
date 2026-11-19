@echo off
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
  py -3 api\index.py
  goto done
)
python --version >nul 2>&1
if not errorlevel 1 (
  python api\index.py
  goto done
)
echo Python 3.10 or newer was not found. Install Python from https://www.python.org/downloads/ and try again.
:done
pause
