"""설정과 최고 기록을 두는 곳 (2026-12-11).

exe로 실행하면 %APPDATA%\\부산까지 (게임 폴더가 읽기 전용이어도 저장된다), 소스로 실행하면 프로젝트 폴더.
설정은 main.py가 load()를 부른 뒤에만 저장한다: 점검 스크립트가 사용자 설정을 건드리지 않게.
"""
import json
import os
import sys
from pathlib import Path

import play
import sound

FROZEN = getattr(sys, "frozen", False)
enabled = False
fullscreen = False


def folder():
    if os.environ.get("BUSAN_DATA"):
        return Path(os.environ["BUSAN_DATA"])
    if FROZEN:
        return Path(os.environ.get("APPDATA") or Path.home()) / "부산까지"
    return Path(__file__).resolve().parents[1]


def path(name):
    d = folder()
    try:
        d.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return d / name


def load():
    """저장해 둔 설정을 적용한다. 파일이 없거나 깨졌으면 처음 값 그대로."""
    global enabled, fullscreen
    enabled = True
    try:
        data = json.loads(path("settings.json").read_text(encoding="utf-8"))
        for key in sound.VOL:
            if key in data.get("volume", {}):
                sound.VOL[key] = max(0.0, min(1.0, float(data["volume"][key])))
        play.SHAKE_ON = bool(data.get("shake", play.SHAKE_ON))
        fullscreen = bool(data.get("fullscreen", False))
    except (OSError, ValueError, TypeError, AttributeError):
        pass


def save():
    if not enabled:
        return
    data = {"volume": dict(sound.VOL), "shake": play.SHAKE_ON, "fullscreen": fullscreen}
    try:
        path("settings.json").write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass
