@echo off
cd /d "%~dp0"
title Eatventure Bot - Setup Check
".\.venv\Scripts\python.exe" check_setup.py
echo.
pause
