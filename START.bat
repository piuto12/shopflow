@echo off
title ShopFlow Server
color 0A
echo.
echo  ================================================
echo    ShopFlow - Starting Server...
echo  ================================================
echo.
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  ERROR: Python not installed!
    echo  Download from https://python.org
    echo  Check "Add Python to PATH" when installing.
    pause & exit
)
python -c "from cryptography import x509" >nul 2>&1
if %errorlevel% neq 0 (
    echo  Installing cryptography for HTTPS...
    pip install cryptography -q
)
echo.
python server.py
pause
