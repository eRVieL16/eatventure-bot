@echo off
cd /d "%~dp0"
title Eatventure Bot Auto Launcher
echo ========================================================
echo           EATVENTURE BOT - AUTO LAUNCHER
echo ========================================================
echo.

echo Menjalankan Bot Automation (scrcpy akan dibuka otomatis)...
echo ========================================================
echo [KONTROL TOMBOL]
echo   Z = MULAI / JEDA BOT
echo   X = CEK POSISI KURSOR
echo   P = KELUAR
echo ========================================================
echo.

".\.venv\Scripts\python.exe" main.py

echo.
echo Bot telah ditutup.
pause
