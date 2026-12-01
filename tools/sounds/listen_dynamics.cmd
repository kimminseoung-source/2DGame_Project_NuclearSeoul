@echo off
rem 소리 다이나믹 미리듣기 (2026-12-01). 사용자가 직접 실행할 때만 소리가 납니다.
rem 순서: 예전 총소리 -> 새 총 4버전 -> 소음기 3버전 -> 명중 3버전 -> 머리 3버전 -> 쓰러짐 3버전 -> 긴장/전투/끝 신호
cd /d "%~dp0..\..\assets\sounds"
powershell -NoProfile -Command "$l='shot','shot_0','shot_1','shot_2','shot_3','shot_sil_0','shot_sil_1','shot_sil_2','slash_hit','slash_hit__1','slash_hit__2','head','head__1','head__2','infected_down','infected_down__1','infected_down__2','sting_tense','sting_combat','sting_end'; foreach($n in $l){ Write-Host $n; (New-Object Media.SoundPlayer (Resolve-Path \"$n.wav\")).PlaySync(); Start-Sleep -Milliseconds 250 }"
pause
