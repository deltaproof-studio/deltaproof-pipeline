@echo off
title DeltaProof weekly connection
cd /d "%~dp0.."
echo Choose @DeltaProof for both Google prompts. No videos will be uploaded.
.venv\Scripts\python.exe scheduler\youtube_scheduler.py auth
if errorlevel 1 goto failed
.venv\Scripts\python.exe scheduler\analytics_auth.py
if errorlevel 1 goto failed
.venv\Scripts\python.exe scheduler\feedback.py
if errorlevel 1 goto failed
echo Connections verified and feedback refreshed.
pause
exit /b 0
:failed
echo Connection or analytics check failed. Check DeltaProof status.
pause
exit /b 1
