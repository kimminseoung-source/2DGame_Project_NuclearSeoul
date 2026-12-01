@echo off
rem 3차 발표 시연 모드: 레벨업 빠름, 할로·철갑탄 보유, 좀비가 곧 다가옴 (src/demo_mode.py)
cd /d "%~dp0.."
set BUSAN_DEMO=1
".venv\Scripts\python.exe" "src\main.py"
if errorlevel 1 pause
