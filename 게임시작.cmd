@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo 처음 실행: 필요한 것을 설치합니다. 인터넷이 필요하고 1~2분 걸립니다.
    py -3 -m venv .venv || python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)
".venv\Scripts\python.exe" src\main.py
if errorlevel 1 (
    echo.
    echo 게임을 실행하지 못했습니다. Python 3.12가 설치되어 있는지 확인해 주세요.
    pause
)
