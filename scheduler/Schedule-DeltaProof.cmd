@echo off
title DeltaProof YouTube Scheduler
cd /d "%~dp0.."
echo === DeltaProof YouTube-Only Scheduler ===
echo.
.venv\Scripts\python.exe scheduler\youtube_scheduler.py status
echo.
echo Commands:
echo   .venv\Scripts\python.exe scheduler\youtube_scheduler.py sync-r2
echo   .venv\Scripts\python.exe scheduler\youtube_scheduler.py plan
echo   .venv\Scripts\python.exe scheduler\youtube_scheduler.py publish
echo   .venv\Scripts\python.exe scheduler\youtube_scheduler.py publish --live
echo   .venv\Scripts\python.exe scheduler\youtube_scheduler.py auth
echo.
pause
