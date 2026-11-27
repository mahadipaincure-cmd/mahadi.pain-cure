@echo off
cd /d "%~dp0"
echo === Pain-Cure Studio setup ===
python --version >nul 2>&1 || (
  echo Python not found. Install it from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH", then run this file again.
  pause & exit /b 1
)
where ffmpeg >nul 2>&1 || winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
python -m pip install -r requirements.txt || goto :fail
python -m playwright install chromium || goto :fail
python studio_mcp.py --install || goto :fail
pause & exit /b 0
:fail
echo Something went wrong. Copy the text above and show it to Claude.
pause & exit /b 1
