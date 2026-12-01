@echo off
rem 사격 손맛 A: 총 끝만 작게 반동 (섬광·탄피·발사음·명중 튐·조준점 벌어짐 없음). 시험용, 기본 게임은 그대로.
cd /d "%~dp0.."
set SHOT_FEEL=A
".venv\Scripts\python.exe" "src\main.py"
if errorlevel 1 pause
