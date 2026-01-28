@echo off
cd /d %~dp0

echo ========================================
echo Redactor - PDF Automation & OCR Suite
echo ========================================
echo Starting server...
echo.

python app.py
pause
