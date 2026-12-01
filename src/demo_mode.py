"""3차 발표 시연 모드 (2026-12-01). `BUSAN_DEMO=1`일 때만 켜진다. 기본 게임은 그대로.

60초 영상 안에 이동·사격 → 좀비 전투 → 레벨업·탄 바꾸기 → 결과 화면을 다 보여 주려고
레벨업 간격을 줄이고, 할로·철갑탄을 처음부터 주고, 좀비가 몇 초 안에 다가오게 한다.
시작 화면은 그대로. 실행: tools\\시연모드_플레이.cmd. 점검: tools/checks/check_demo_mode.py.
"""
import os

# --- 시연 숫자 (기본 게임 값은 괄호) ---
XP_FIRST, XP_STEP = 2, 1        # 레벨업 필요 경험치 (growth.GUN_XP_FIRST/STEP = 6, 3)
START_KINDS = ["normal", "hollow", "ap"]   # 처음부터 가진 탄 (["normal"])
STAY_AFTER = 3.0                # s 한자리에 머물면 추가 좀비 시작 (35)
FIRST_IN = 1.0                  # s 그 뒤 첫 추가 좀비까지 (4)
EVERY = (3.0, 5.0)              # s 추가 좀비 간격 (9~15)
CHASE = True                    # 추가 좀비가 곧장 주인공에게 (False: 둘러봄)
SHOTS_CALL = 3                  # 총소리 무리 부르는 발 수 (6)
PACK_COOLDOWN = 10.0            # s 다음 무리까지 (25)


def enabled():
    return os.environ.get("BUSAN_DEMO", "") not in ("", "0")


def apply():
    """켜져 있으면 모듈 값을 시연 숫자로 바꾼다. 바꿨으면 True."""
    if not enabled():
        return False
    import growth
    import zombie_spawn
    growth.GUN_XP_FIRST, growth.GUN_XP_STEP = XP_FIRST, XP_STEP
    zombie_spawn.STAY_AFTER, zombie_spawn.FIRST_IN, zombie_spawn.EVERY = STAY_AFTER, FIRST_IN, EVERY
    zombie_spawn.CHASE = CHASE
    zombie_spawn.SHOTS_CALL, zombie_spawn.PACK_COOLDOWN = SHOTS_CALL, PACK_COOLDOWN
    if not getattr(growth.Growth, "_demo", False):
        plain_init = growth.Growth.__init__

        def demo_init(self, *a, **k):
            plain_init(self, *a, **k)
            self.kinds = list(START_KINDS)
        growth.Growth.__init__ = demo_init
        growth.Growth._demo = True
    return True
