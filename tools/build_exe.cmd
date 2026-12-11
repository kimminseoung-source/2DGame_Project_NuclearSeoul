@echo off
chcp 65001 >nul
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe (
  echo .venv가 없습니다. 먼저 게임시작.cmd를 한 번 실행하세요.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m PyInstaller --version >nul 2>&1
if errorlevel 1 .venv\Scripts\python.exe -m pip install pyinstaller
.venv\Scripts\python.exe tools\build_exe.py
if errorlevel 1 pause
