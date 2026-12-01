"""3차 발표 시연 모드 점검 (2026-12-01): BUSAN_DEMO 끄면 기본 숫자 그대로, 켜면 시연 숫자.

    .venv\Scripts\python.exe tools/checks/run_all.py check_demo_mode
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import demo_mode
import growth
import zombie_spawn


def snapshot():
    g = growth.Growth()
    return (growth.GUN_XP_FIRST, growth.GUN_XP_STEP, list(g.kinds), zombie_spawn.STAY_AFTER,
            zombie_spawn.FIRST_IN, zombie_spawn.EVERY, zombie_spawn.CHASE, zombie_spawn.SHOTS_CALL)


os.environ.pop("BUSAN_DEMO", None)
before = snapshot()
assert demo_mode.apply() is False and snapshot() == before, "끄면 그대로여야 함"
assert before[2] == ["normal"], before
os.environ["BUSAN_DEMO"] = "1"
assert demo_mode.apply() is True
after = snapshot()
assert after[:2] == (demo_mode.XP_FIRST, demo_mode.XP_STEP), after
assert after[2] == demo_mode.START_KINDS, after
assert after[3:] == (demo_mode.STAY_AFTER, demo_mode.FIRST_IN, demo_mode.EVERY, demo_mode.CHASE,
                     demo_mode.SHOTS_CALL), after
growth.GUN = True
need = growth.Growth().need()
assert need < growth.GUN_XP_FIRST + 1 and need == demo_mode.XP_FIRST, need
print(f"OK 끔: 경험치 {before[0]},{before[1]} 탄 {before[2]} 머무름 {before[3]}s / "
      f"켬: 경험치 {after[0]},{after[1]} 첫 레벨업 {need} 탄 {after[2]} 머무름 {after[3]}s 추격 {after[6]}")
