@echo off
cd /d "%~dp0.."
".venv\Scripts\python.exe" "tools\run_rifle_lr_game.py"
if errorlevel 1 pause
