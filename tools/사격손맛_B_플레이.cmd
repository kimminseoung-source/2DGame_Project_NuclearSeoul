@echo off
rem 사격 손맛 B: 작은 반동 + 같은 프레임에 총 끝 작은 섬광·탄피·발사음·명중 튐·조준점 벌어짐. 시험용.
cd /d "%~dp0.."
set SHOT_FEEL=B
".venv\Scripts\python.exe" "src\main.py"
if errorlevel 1 pause
