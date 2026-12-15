@echo off
cd /d "%~dp0"
title Eatventure Bot Runner
echo ========================================================
echo               EATVENTURE BOT RUNNER
echo ========================================================
echo Memeriksa environment...

if exist ".venv\Scripts\python.exe" goto RUN_BOT
echo [ERROR] Virtual environment .venv tidak ditemukan!
pause
exit /b 1

:RUN_BOT
echo Menjalankan Eatventure Bot...
echo [KONTROL TOMBOL]
echo   Z = MULAI / JEDA BOT
echo   X = CEK POSISI KURSOR
echo   P = KELUAR DARI BOT
echo ========================================================
echo.

".\.venv\Scripts\python.exe" main.py

echo.
echo Bot telah berhenti.
pause
