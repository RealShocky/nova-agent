@echo off
title Grunty Desktop Assistant
cd /d "%~dp0"
echo Starting Grunty Desktop Assistant...
call "%~dp0.venv\Scripts\activate.bat"
python run.py
pause
