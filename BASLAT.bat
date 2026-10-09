@echo off
setlocal
cd /d "%~dp0"
set "POSTURE_PYTHON=%LocalAppData%\Programs\Python\Python312\python.exe"
if not exist "%POSTURE_PYTHON%" (
    echo Python 3.12 bulunamadi. README.md dosyasindaki calistirma adimlarini inceleyin.
    pause
    exit /b 1
)
"%POSTURE_PYTHON%" main.py
if errorlevel 1 pause
