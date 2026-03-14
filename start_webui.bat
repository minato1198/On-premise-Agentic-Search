@echo off
chcp 65001 >nul

echo ========================================
echo   Open WebUI 起動
echo ========================================
echo.

REM Activate virtual environment for WebUI
call .venv-webui\Scripts\activate.bat

echo Starting Open WebUI on port 3000...
echo Access at: http://localhost:3000
echo.

open-webui serve --port 3000
pause
