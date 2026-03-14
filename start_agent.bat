@echo off
chcp 65001 >nul

echo ========================================
echo   Agentic Search Server
echo ========================================
echo.

REM Activate virtual environment
call .venv-311\Scripts\activate.bat

echo Starting Agent Server on port 8000...
echo Open WebUI connection: http://localhost:8000/v1
echo.

python server.py
pause
