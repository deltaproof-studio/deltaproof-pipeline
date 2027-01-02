@echo off
title DeltaProof weekly connection
cd /d "%~dp0.."
echo Choose @DeltaProof for both Google prompts. No videos will be uploaded.
.venv\Scripts\python.exe scheduler\youtube_scheduler.py auth
if errorlevel 1 goto failed
.venv\Scripts\python.exe scheduler\analytics_auth.py
if errorlevel 1 goto failed
.venv\Scripts\python.exe scheduler\cloud_feedback.py provision
if errorlevel 1 goto failed
gh workflow run private-feedback.yml --repo deltaproof-studio/deltaproof-pipeline --ref main
if errorlevel 1 goto failed
echo Connections verified and cloud refresh requested.
pause
exit /b 0
:failed
echo Connection or analytics check failed. Check DeltaProof status.
pause
exit /b 1
