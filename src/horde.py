"""뱀서 모드 (2026-12-10 사용자 확정: "뱀서류처럼 넓은 벌판" · "라이플 하나만" · "핵심 + 재미 요소",
docs/plans/2026-12-10_인디완성도_개편.md).

끝없는 벌판에서 부산행 구조 헬기가 올 때까지 버틴다. 좀비는 화면 밖 사방에서 계속 오고 시간이 갈수록
많아진다. 총은 가까운 놈을 알아서 쏜다(마우스를 누르고 있으면 직접 조준). BOSS_AT에 큰 놈이 나오고,
그놈을 쓰러뜨리면 탈출 성공.

src/main.py가 BUSAN_AREA=field(기본)일 때 이 게임을 쓴다. BUSAN_AREA=alley면 예전 골목 게임.
"""
import json
import os
from contextlib import contextmanager
import random
from math import atan2, ceil, cos, hypot, pi, sin
from pathlib import Path

import pico2d
import sdl2
from pico2d import pico2d as canvas

import fast_rects
import field_things
import growth
import hero_pop
import haze
import horde_cards
import hud
import arsenal
import juice
import map_events
import missions
import play as play_rules
import user_data
import horde_music
import powers
import rescue
import skills
import specials
import ticker
import waves
import zombie_attacks
import infected
import pixel_ui as px
import ui
from infected import Zombie
from pistol_hero import Bullet, RedJacketGame, K as PISTOL_K
from settings import CHEST, DOT, HEIGHT, ROOT, WIDTH
from slash_fx import Blood, Spark
import spitter
from character_look import SheetLook
from spitter import Spitter

# ---- 시간표 ----------------------------------------------------------------------------------
BOSS_AT = 600.0            # s: 마지막 큰 놈이 나온다
ALIVE = ((0, 14), (30, 22), (60, 32), (120, 42), (180, 48), (300, 52), (420, 60), (540, 76), (600, 85))   # 동시에 살아 있는 수 (몸 간격을 넓힌 만큼 줄임: 12-12 가독성)
GAP = ((0, 0.52), (30, 0.48), (60, 0.42), (120, 0.36), (300, 0.27), (420, 0.24), (600, 0.18))   # s: 한 마리 나오는 간격
NEAR = ((0, 7), (60, 9), (180, 13), (300, 17), (600, 22))   # 화면 둘레에 늘 이만큼은 있다 (빈 구역 없게)
NEAR_EVERY = 0.7           # s: 모자라면 이 간격으로 채운다
ALIVE_HARD = 120            # 무리가 와도 이보다 많이는 안 둔다 (속도)
RUNNER_FROM, BRUTE_FROM, SPITTER_FROM = 45.0, 120.0, 130.0      # 침 뱉는 놈은 2분 넘어서부터 (초반 1~2분은 원거리로 죽지 않게)
LATE_FROM, LATE_FULL = 420.0, 600.0     # 7분부터 엘리트·돌진·침 비중이 오른다
RUNNER_SHARE, BRUTE_SHARE, SPITTER_SHARE = 0.14, 0.06, 0.09
# 보통 좀비 대신 섞여 나오는 것: (나오는 때 s, 종류, 몫). 감염견은 주로 떼로 온다 (waves.py).
EXTRAS = ((25.0, "imp", 0.07), (90.0, "crawler", 0.09), (130.0, "dog", 0.03))
IMP_COLOURS = ("green", "brown", "pale")
SPITTERS_AT_ONCE = 6
SPIT_CAP = ((0, 1), (200, 2), (320, 3), (420, 5), (520, 6))     # 한꺼번에 침 뱉는 놈 수 (시간에 따라)
SPITTER_RANGE = 340         # world px: 이 거리에서 멈춰 뱉는다
# ---- 강해지면 따라 어려워진다 (2026-12-10 사용자 "유저의 강함에 따라 바뀌어야") ----
# 열기 heat: -0.3(밀리는 중) ~ 1.2(압도하는 중). 레벨이 시간표보다 앞서고, 체력이 넉넉하고,
# 나온 놈을 바로바로 치우면 오른다.
EXPECT_LEVEL = ((0, 0), (60, 5), (180, 10), (300, 13), (450, 17), (600, 20))
HEAT_RANGE = (-0.3, 1.2)
HEAT_SPEED = 0.12          # 1초에 움직이는 열기
HEAT_MORE = 0.4           # 열기 1이면 동시에 나오는 수 +55%
HEAT_TOUGH = 0.55           # 열기 1이면 맷집 +75%
HEAT_QUICK = 0.12          # 열기 1이면 속도 +12%
FAR = 760                  # world px: 이보다 멀어진 놈은 주인공 앞쪽으로 다시 보낸다

# 종류: soft = 받는 피해 배수 (몸통 3발·자동 0.82 기준: 4.2 → 처음엔 한 발, 갈수록 두세 발)
# scale = 그리는 크기·맞는 자리. 서 있는 그림 높이: 1.33 이 주인공의 104% (작은 놈 90% 이상, 덩치·보스만 크게)
# bulk = 몸싸움 크기(닿는 거리·접촉 피해·서로 밀기·장애물). 그림을 키워도 난이도는 그대로 두려고 따로 둔다.
KINDS = {
    "walker": {"soft": 4.2, "scale": 1.26, "bulk": 1.0, "pace": None, "tint": (222, 232, 204), "gems": 1},
    "runner": {"soft": 4.2, "scale": 1.2, "bulk": 0.88, "pace": 1.65, "tint": (238, 214, 200), "gems": 1},
    "brute":  {"soft": 0.28, "scale": 1.52, "bulk": 1.55, "pace": 0.72, "tint": (206, 232, 192), "gems": 7},
    "boss":   {"soft": 0.0117, "scale": 3.5, "bulk": 2.9, "pace": 0.85, "tint": (255, 168, 150), "gems": 30},
}
KINDS.update(specials.KINDS)           # 자폭·돌진·분열·장갑 (specials.py)
KINDS.update({
    "crawler": {"soft": 3.6, "scale": 1.34, "bulk": 0.85, "pace": 0.8, "tint": (214, 226, 190), "gems": 1},
    "imp":     {"soft": 5.0, "scale": 1.1, "bulk": 0.8, "pace": 1.18, "tint": (240, 240, 232), "gems": 1},
    "dog":     {"soft": 5.2, "scale": 1.12, "bulk": 0.78, "pace": 1.78, "tint": (240, 238, 230), "gems": 1},
})
WALKER_PACE = 0.93          # 걷는 놈은 조금 느리게: 붙기 전에 쏠 틈
CORPSE_TINT = (66, 54, 58)
CORPSE_FADE = 0.6           # 시체는 비쳐 보이게
CORPSE_STAY = 0.9          # s: 시체가 많으면 산 놈이 안 보인다
FACE_WAIT = 0.35           # s: 한 번 돌아본 뒤 이동안은 다시 안 돈다 (팔랑거리면 어지럽다)
FACE_SIDE = 26             # 겨눈 곳이 이만큼은 옆이어야 돌아본다
KEEP_TARGET = 1.2          # 새 좀비가 이 배수 넘게 가깝지 않으면 겨누던 놈을 계속
TURN_COST = 1.15           # 등 뒤의 좀비는 이만큼 먼 것으로 친다 (자꾸 돌아보지 않게)
TURN_ALWAYS = 120          # 이보다 가까우면 뒤라도 바로 쏜다
SHADES = (1.0, 0.8, 1.14, 0.9)   # 개체마다 밝기가 달라 겹쳐도 낱개로 보인다
# 소리 균형: 늘 나는 것(총·터짐)은 낮추고, 알아야 하는 것(맞음·기술·보상)은 그대로
MIX = {"shot": 0.55, "kill_thud": 0.8, "pop": 0.55, "hit_flesh": 0.8, "infected_down": 0.4, "slash_hit": 0.6, "pickup": 0.7,
       "boom": 0.9, "ai_infected_scream": 0.75, "reload": 0.8}
LEVEL_PAUSE = 0.5          # s: 레벨업 순간 느려지는 시간
SHAKE_MAX = 1.2            # 화면 흔들림의 가장 큰 폭 (캔버스 점)
WAVE_R, WAVE_PUSH = 150.0, 55.0     # world px: 강화를 고를 때의 충격파
KIND_RING = {"charger": (255, 55, 45), "splitter": (190, 110, 255),
             "armored": (110, 190, 255), "spitter": (130, 255, 90)}      # 발밑 고리: 위험한 놈 구분
HERO_PACE = 1.1              # 벌판의 걸음 (2026-12-12 "그냥 움직일 때는 이속 살짝 올리기")
AIM_MOVE = 0.7               # 직접 조준 중에 더 곱한다. 실제 걸음이 알아서 쏠 때의 0.65배가 된다
                             # (2026-12-12 "조준하면 공속이 빨라지니 이속은 느려져야")
ZOMBIE_PACE = 1.0           # 주인공이 빨라진 만큼 좀비 걸음도 (안 그러면 도망이 너무 쉽다)
NEAR_OUTLINE = 120        # 이 안의 좀비에만 선명한 외곽선
HERO_OVER = 1.0            # 좀비 위에 겹쳐 그리는 주인공의 진하기
TRAIL_LIFE = 0.28          # s: 구르기 잔상
ROLL_SPEED = 175           # world px/s: 이보다 빠르면 구르는 중
HURT_FLASH = 0.22          # s
KNOCK = 12.0               # world px: 총에 맞으면 뒤로 밀리는 거리
KILL_PUSH = 1.7            # 총에 쓰러질 때는 더 멀리 나가떨어진다
BOSS_CALL = 12.0           # s: 보스가 달리는 놈들을 부르는 간격
BOSS_CALLS = 3
BOSS_KEEP = (0.30, 0.28)     # 화면 크기의 이 몫보다 멀어지면 보스가 서둘러 따라온다
BOSS_HURRY = 2.3
BOSS_CROWD = 0.5           # 보스전 동안 잡몹 수
BOSS_FOCUS = 25.0          # s: 보스가 나온 뒤 이동안은 총이 보스를 먼저 겨눈다
BOSS_FOCUS_CLEAR = 70      # world px: 이보다 가까운 놈이 있으면 그놈부터
BOSS_LATE = 0.25             # 그 뒤에는 이 몫만
BOSS_THROUGH = 0.35        # 보스전 초반: 잡몹에 둘러싸여도 총알 하나는 보스까지 뚫고 가는 몫

HEAL_CHANCE = 0.028       # 처치 때 회복약이 떨어질 확률
BRUTE_HEAL = 0.5           # 덩치를 쓰러뜨리면
HEAL_AMOUNT = 2 * zombie_attacks.HALF      # 회복약 = 하트 1칸
TOUGHER = 70.0             # s마다 좀비 맷집이 처음만큼 더해진다 (10분: 9.6배, 보스는 따로). 12-12 총 개편 뒤 95에서 낮춤
QUICKER = 0.55             # 10분째 좀비는 이만큼 더 빠르다
HEARTS = True              # 하트 6칸 체력 (False: 예전 숫자 체력). 좀비의 공격은 zombie_attacks.py
# 레벨업에 드는 결정: XP[0] + XP[1] * n + XP[2] * n²
# 2026-12-11: 거리 전투 뒤로 결정이 멀리 떨어져 2분에 레벨 3~6에 머물렀다 -> 결정이 저절로 날아온다(GEM_FLY)
XP = (3.7, 6.0, 1.55)       # 12-12 가독성 개편: 화면 안 좀비가 줄어든 만큼 레벨업을 조금 가볍게
GEM_FLY = 1.1                # s
GOT_SHOW = 1.4               # s: 방금 고른 강화 이름을 크게 보이는 시간
AUTO_RANGE = 520           # world px: 알아서 쏘는 거리 (화면 가장자리 근처까지)
BOSS_FIRST = 90            # world px: 이보다 가까운 놈이 없으면 보스를 쏜다
HIT_NUDGE = 5.0               # world px: 총알 맞은 졸개가 밀리는 거리
APART = 50                 # world px: 좀비끼리 가로로 이만큼은 떨어진다 (그림 폭 약 45: 겹쳐 한 덩어리로 보이지 않게)
APART_Y = 1.25             # 세로 거리는 이 배수로 센다 (세로 간격 약 40)
APART_PUSH, APART_STEP = 0.6, 9.0      # 한 프레임에 겹친 만큼의 몫, 최대 world px
ON_SCREEN_CAP = 66         # 화면 안 좀비 수 상한: 넘치면 밖에서 기다린다 (가독성·속도)
DEPTH_DIM = 0.2            # 주인공보다 위(화면 뒤쪽)에 선 놈은 최대 이만큼 어둡게
CROWD_R, CROWD_MAX = 70, 6      # world px / 주인공 둘레에 겹쳐 서는 좀비 상한 (나머지는 바깥 링 대기)
BOSS_CLEAR_R = 175       # world px: 보스 둘레 이 안은 졸개를 밀어낸다
BOSS_MINIONS = 26          # 보스전 중 졸개 수 상한
GRENADE_EVERY = (7.0, 5.5, 4.0)
GRENADE_R = 70
BARREL_R = 85              # world px: 폭발통이 터지는 범위
PUMP_R = 130                # world px: 주유기가 터지는 범위
CACHE_GEMS, CACHE_HEAL = 8, 15   # 장소의 보상 상자
BARREL_HURT = 2            # 가까이 있다가 터지면 깎이는 반 칸 수 (이것으로 죽지는 않는다)
BARREL_CROWD = 3           # 둘레에 이만큼 몰려 있으면 총이 폭발통을 겨눈다
LASER_MAX = 125            # world px (화면에서 약 150px)
NUMBER_MERGE, NUMBER_MERGE_AGE = 40, 0.25      # 같은 놈, 또는 이만큼 가까운 갓 뜬 숫자는 더해서 하나로
NUMBER_CLEAR = 52           # 캔버스 점: 주인공 둘레 이 안의 숫자는 바깥으로 민다
NUMBER_LIFE, NUMBER_MAX = 0.45, 4      # 피해 숫자: 큰 놈·치명타만, 한꺼번에 4개까지
NUMBER_NEAR_MAX = 3                   # 주인공 반경(CROWD_R) 안에 동시에 보이는 숫자
NUMBER_LEAST = 10                    # 이보다 작은 피해는 모아 뒀다 보인다
NUMBER_BIG = 20                       # 이 이상이거나 머리에 맞으면 크고 노랗게
BLASTS_SHOWN = 3             # 폭발 원은 한꺼번에 이만큼만 (분홍·주황이 화면을 덮지 않게)
STAINS_MAX = 45            # 바닥에 남기는 핏자국 점 수
CRATE_GEMS = 6
CRATE_HEAL = 0.35          # 상자에서 회복약이 나올 확률
CAMP_BONUS = 2             # 보급 캠프의 상자는 결정 두 배, 회복약도 두 배 확률
CAR_HITS = 9               # 버려진 차에 총알이 이만큼 맞으면 불붙는다
CAR_BURN = 1.5             # s: 불타다가 터진다
CAR_R = 125                # world px: 차가 터지는 범위
CAR_HURT = 2               # 반 칸 수
CAR_CROWD = 5              # 둘레에 이만큼 몰려 있으면 총이 차를 겨눈다
GEM_MERGE = 26             # world px: 이보다 가까운 결정은 하나로 합친다
WARN_TIME = 1.3            # s: 무리가 오는 쪽 가장자리가 붉게 번쩍이는 시간
VICTORY_WAIT = 3.2         # s: 보스가 쓰러지고 결과 화면까지

# 총 부품 카드(growth.GUN_CARDS)에 더하는 능력 카드: 여러 번 고를 수 있다
# 화력 단계 (2026-12-11 "주인공도 강해지는 게 느껴지도록"): 공격 강화를 모은 만큼 불꽃·탄·총소리가 커진다
MIGHT_CARDS = ("power", "hands", "split", "giant", "blast", "crit", "ap", "burst", "headboom", "grenade",
               "drone", "mine", "bolt", "turret", "flash")
EVOLUTIONS = ("storm", "chain", "swarm", "thunder", "fortress")
MIGHT_STEPS = (3, 7, 11, 15)          # 이만큼 모으면 1~4단계 (진화 하나는 3으로 친다)
MIGHT_LEVELS = (4, 8, 13, 18)         # 카드 운이 없어도 이 레벨이면 그 단계
FIRE_PINK = juice.FIRE[4][1]
# 화력 단계 = 눈에 보이는 총의 진화. 단계마다 쏘는 방식이 다르다 (2026-12-12 "무기 개성이 없음,
# 총이 왜 업글이 되는지 모르겠음"): (총 이름, 왜 좋아졌나 한 줄, 발사 간격 배수, 총소리, 탄창 +)
GUNS = (("권총", "한 발씩 또박또박", 1.0, "gun", 0),
        ("쌍권총", "두 방향을 동시에 쏜다, 등 뒤도 맞힌다", 1.0, "hshot", 10),
        ("산탄총", "부채꼴 6발, 가까운 무리를 날린다", 1.4, "shotgun", 8),
        ("관통 소총", "청백 광선이 한 줄을 통째로 뚫는다", 1.1, "rail", 22),
        ("폭발 소총", "맞은 곳이 터지고 옆으로 번진다", 1.2, "launch", 30))
TWIN_SHARE = 0.3           # ② 두 번째 총알의 피해 (보통 좀비 체력의 몇 배, damage())
TWIN_REACH = 380           # world px
PELLETS = 6                # ③ 산탄: 가운데 알은 원래 총알, 나머지 다섯이 부채꼴
PELLET_SPREAD = 0.17       # radian: 알 사이 각도
PELLET_LONG = 250          # world px: 산탄이 닿는 거리 (가까운 무리용)
PELLET_SHARE = 0.26
PELLET_PUSH = 34           # world px: 맞은 놈이 밀려나는 거리
RAIL_LONG = 520            # ④ 관통선 길이
RAIL_WIDE = 26             # world px: 선에서 이만큼 안이면 맞는다
RAIL_MOST = 7              # 한 번에 뚫는 수
RAIL_SHARE = 0.34
BOOM_R, BOOM_SHARE = 72, 0.33        # ⑤ 착탄 폭발
CHAIN_BOOMS, CHAIN_GAP = 2, 0.12     # 옆으로 번지는 폭발 수와 간격 s
CHAIN_BOOM_R, CHAIN_BOOM_SHARE = 56, 0.22
CHAIN_FAR = (55, 160)

STAT_CARDS = {
    "power":   {"name": "강화 화약", "stat": True, "max": 5, "text": ("총알 피해 +25%",)},
    "hands":   {"name": "전술 장갑", "stat": True, "max": 4, "text": ("연사 +12%",)},
    "legs":    {"name": "전투화", "stat": True, "max": 3, "text": ("이동 +10%",)},
    "magnet":  {"name": "전투 기록칩", "stat": True, "max": 3, "text": ("경험치 +15%",)},
    "split":   {"name": "갈래 사격", "stat": True, "max": 3, "text": ("옆의 좀비 한 놈을 더 맞힘",)},
    "grenade": {"name": "유탄 발사기", "stat": True, "max": 3, "text": ("몇 초마다 몰린 곳에 자동 폭발",)},
    "medkit":  {"name": "응급 주사", "stat": True, "max": 99, "text": ("체력 40 회복",)},
}


# 이 모드에서 뜻이 없는 부품(소리·직접 조준·누르고 있기)은 빼고, 남는 것은 지금 총에 맞게 설명한다
DROP_CARDS = ("silencer", "laser2", "reflex", "rapid", "tactical")
CARD_TEXT = {"barrel": "사거리 +40% · 명중 +15%", "bigmag": "탄창 +5발 / 장전 +0.2초",
             "dualmag": "장전 두 번 중 한 번은 즉시", "burst": "세 발씩 훨씬 빠르게 / 탄 빨리 씀",
             "hollow": "맞은 좀비가 멈칫한다", "ap": "총알이 한 놈을 뚫고 지나간다"}


_mag = growth.Growth.mag
_reload_time = growth.Growth.reload_time
RELOAD_K = 0.85              # 벌판의 장전 시간 몫 (2026-12-12 "장전 중"이 너무 자주 보임)
IDLE_RELOAD = 0.35           # s: 쏠 상대가 이만큼 없으면 덜 찬 탄창을 갈아 끼운다


def activate():
    """카드 목록을 이 모드에 맞춘다 (게임을 만들기 전에 한 번)."""
    for key in DROP_CARDS:
        growth.GUN_CARDS.pop(key, None)
    for key, text in CARD_TEXT.items():
        growth.GUN_CARDS[key]["text"] = (text,)
    ui.UNIFIED = True                      # 틀·판 색을 하나로
    growth.PLATE, growth.PLATE_EDGE, growth.BENCH_C = ui.UNI_FILL, ui.UNI_EDGE, (52, 40, 30)
    growth.DIM = (176, 150, 120)
    infected.Zombie.show_marks = False     # 모두 달려드니 "!"는 필요 없다
    growth.Growth.need = need
    growth.Growth.reload_time = lambda grow, left=0: _reload_time(grow, left) * RELOAD_K
    growth.Growth.extra_mag = 0
    growth.Growth.mag = lambda grow: _mag(grow) + grow.extra_mag      # 진화한 총은 탄창이 크다
    STAT_CARDS.update(powers.CARDS)
    STAT_CARDS.update(skills.CARDS)
    STAT_CARDS.update(arsenal.CARDS)
    growth.Growth.deal = horde_cards.deal
    spitter.ATTACK_RANGE = SPITTER_RANGE
    growth.Growth.FLY_AFTER = GEM_FLY
    growth.Growth.XP_PER_MAGNET = 0.15
    growth.CARDS["ap"] = {**growth.CARDS["ap"], "name": "관통 저격탄"}
    growth.ICONS.update({k: f"stat_{k}" for k in STAT_CARDS})     # tools/map/stat_icons.py
    growth.Growth.card_rects = horde_cards.card_rects              # 레벨업 화면 (큰 카드 세 장)
    growth.Growth.draw_cards = horde_cards.draw
    growth.Growth.part_at = horde_cards.part_at
    # 결정은 하늘색: 초록은 좀비·웅덩이(피폭)의 색이라 주울 것이 묻힌다
    growth.GREEN_DARK, growth.GREEN, growth.GREEN_LIGHT = (28, 104, 150), (74, 200, 240), (200, 246, 255)
    zombie_attacks.ON = HEARTS
    if HEARTS:                                    # 회복 문구를 하트 단위로
        STAT_CARDS["medkit"] = {**STAT_CARDS["medkit"], "text": ("하트 2칸 회복",)}
        STAT_CARDS["regen"] = {**STAT_CARDS["regen"], "text": ("하트가 조금씩 찬다",)}
        missions.REWARD_TEXT["heal"] = "하트 2칸 회복"
        growth.Growth.vest_cut = lambda grow: 0.0      # 반 칸 단위가 깨지지 않게
    growth.GUN_CARDS.update(STAT_CARDS)
    growth.CARDS.update(STAT_CARDS)


def need(grow):
    n = grow.level
    return int(round(XP[0] + XP[1] * n + XP[2] * n * n))


def curve(table, t):
    """(시간, 값) 표를 직선으로 이은 값."""
    if t <= table[0][0]:
        return table[0][1]
    for (t0, v0), (t1, v1) in zip(table, table[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return table[-1][1]


def is_car(t):
    return t.kind == "solid" and bool(t.art) and t.art.startswith(("car_", "taxi_", "red_", "truck"))


class TintLook:
    """같은 좀비 그림에 색을 곱해 종류를 구분한다."""

    def __init__(self, base, tint, fade=1.0):
        self.base, self.tint, self.flash, self.fade = base, tint, 0.0, fade
        self.shades = {}

    def shade(self, k):
        """같은 색의 밝거나 어두운 사본 (개체별 명암)."""
        if k not in self.shades:
            self.shades[k] = TintLook(self.base, tuple(min(255, round(c * k)) for c in self.tint))
        return self.shades[k]

    def muted(self, k, mix):
        """명암 k, 채도를 mix만큼 뺀 사본 (캐시)."""
        key = ("m", k, mix)
        if key not in self.shades:
            tint = [c * k for c in self.tint]
            grey = sum(tint) / 3
            self.shades[key] = TintLook(self.base, tuple(min(255, round(c + (grey - c) * mix)) for c in tint))
        return self.shades[key]

    def __getattr__(self, name):
        return getattr(self.base, name)

    def draw(self, *args, **kwargs):
        self.base.flash = self.flash
        kwargs.setdefault("tint", self.tint)
        if self.fade < 1:
            kwargs["alpha"] = kwargs.get("alpha", 1.0) * self.fade
        try:
            return self.base.draw(*args, **kwargs)
        finally:
            self.base.flash = 0.0


class HordeZombie(Zombie):
    def __init__(self, look, x, y, kind="walker"):
        if isinstance(look, TintLook) and kind != "boss":
            look = look.shade(random.choice(SHADES))
        super().__init__(look, x, y)
        k = KINDS[kind]
        self.kind, self.soft, self.gems = kind, k["soft"], k["gems"]
        self.scale, self.bulk = k["scale"], k["bulk"]
        if k["pace"] is not None:
            self.pace = k["pace"]
        self.state, self.seen_time = "chase", 1.0

    @property
    def reach(self):
        return -1.0                    # 골목 게임의 휘두르기는 안 쓴다: 공격은 zombie_attacks

    def update(self, dt, hero, game):
        if zombie_attacks.step(self, dt, hero, game):
            return None
        return super().update(dt, hero, game)

    @property
    def heavy(self):
        return self.kind in ("brute", "boss", "armored") or getattr(self, "elite", False)

    def kill(self, dx, dy, push=1.0):
        super().kill(dx, dy, push * KILL_PUSH)
        base = getattr(self.look, "base", self.look)
        base = getattr(base, "plain", base)             # 외곽선 없는 그림으로
        self.look = TintLook(base, CORPSE_TINT, CORPSE_FADE)     # 어둡고 흐리게: 산 놈과 헷갈리지 않게

    def hurt(self, from_x, from_y, damage, part, *args, **kwargs):
        self.last_part = part
        if self.kind == "boss":                    # 어떤 피해든 번쩍이고 체력바가 반응한다
            self.flash, self.bar_hit = 0.09, 0.15
        if self.kind == "armored" and part != "head":
            damage *= specials.ARMOR_BODY
        dead = super().hurt(from_x, from_y, damage, part, *args, **kwargs)
        if not dead and self.alive:                # 맞은 놈은 하얗게 번쩍하고 총 반대로 살짝 밀린다 (화면 흔들림 아님)
            self.flash = max(getattr(self, "flash", 0.0), 0.13)
            if not self.heavy:
                dx, dy = self.x - from_x, self.y - from_y
                d = hypot(dx, dy) or 1.0
                self.x += dx / d * HIT_NUDGE; self.y += dy / d * HIT_NUDGE
        return dead

    def reel(self, from_x, from_y, push, state, time):
        if state == "flinch" and getattr(self, "atk", None) is not None:
            return                                  # 팔을 든 놈은 총알 한 발에 안 멈춘다 (충격파는 끊는다)
        if not self.heavy:                          # 큰 놈은 안 밀리고 안 멈칫한다
            super().reel(from_x, from_y, push, state, time)

    dim_from = (0.0, 0.0)           # 주인공 자리: 게임이 그리기 전에 넣어 준다 (앞줄·뒷줄 명암)
    on_top = False                  # 보스를 맨 위 층에서 그리는 중

    def depth_dim(self):
        """뒤쪽(화면 위쪽)이나 먼 놈은 살짝 어둡게: 앞줄이 또렷해 겹쳐도 낱개로 보인다. 0.05 단위."""
        hx, hy = self.dim_from
        back = max(0.0, min(1.0, (self.y - hy + 30) / 230))
        far = max(0.0, min(1.0, (hypot(self.x - hx, self.y - hy) - 200) / 260))
        return round((1.0 - DEPTH_DIM * back - 0.10 * far) * 20) / 20

    def far_mix(self):
        """멀리 있는 놈일수록 채도를 조금 뺀다 (0~0.25, 0.05 단위): 가까운 놈이 더 선명해 보이게."""
        hx, hy = self.dim_from
        return round(max(0.0, min(1.0, (hypot(self.x - hx, self.y - hy) - 200) / 260)) * 5) / 20

    def near_threat(self):
        hx, hy = self.dim_from
        return self.alive and self.kind != "boss" and hypot(self.x - hx, self.y - hy) < NEAR_OUTLINE

    def draw(self, cx, cy):
        if self.kind == "boss" and self.alive and not self.on_top:
            return                                  # 보스는 맨 위 층에서 한 번만 (draw_boss_on_top)
        atk = getattr(self, "atk", None)
        if atk is None or not self.alive or atk["phase"] != "wind" or not isinstance(self.look, TintLook):
            if self.alive and self.kind != "boss" and isinstance(self.look, TintLook):
                dim, mix = self.depth_dim(), self.far_mix()
                look = self.look
                if self.near_threat() and look.__dict__.get("rim") is None and look.base is not None:
                    look.rim = TintLook(look.base, (24, 4, 4))
                if self.near_threat():                  # 근접한 위협: 어두운 붉은 외곽선 한 줄
                    flash, rim = look.flash, look.rim
                    rim.flash = 0.0
                    self.look = rim
                    try:
                        for ox, oy in ((-1.6, 0), (1.6, 0), (0, -1.6), (0, 1.6)):
                            self.draw_sized(cx + ox, cy + oy)
                    finally:
                        self.look = look
                if dim < 1.0 or mix > 0:
                    self.look = look.muted(dim, mix)
                    try:
                        return self.draw_sized(cx, cy)
                    finally:
                        self.look = look
            return self.draw_sized(cx, cy)
        look = self.look                            # 예고 중: 몸이 붉어지며 점점 빠르게 번쩍
        if "angry" not in look.__dict__:
            look.angry = (TintLook(look.base, (255, 112, 92)), TintLook(look.base, (255, 56, 40)))
        done = 1 - max(0.0, atk["t"]) / atk["spec"]["wind"]
        self.look = look.angry[int(done * done * 7) % 2]
        try:
            self.draw_sized(cx, cy)
        finally:
            self.look = look

    def draw_top(self, cx, cy):
        """보스: 맨 위 층에서, 어두운 두꺼운 외곽선을 두르고 그린다 (무리에 묻히지 않게)."""
        look = self.look
        if self.alive and isinstance(look, TintLook):
            dark = look.__dict__.get("dark")
            if dark is None:
                dark = look.dark = TintLook(look.base, (12, 4, 4))
            flash, self.flash, self.look = getattr(self, "flash", 0.0), 0.0, dark
            try:
                for ox, oy in ((-3.4, 0), (3.4, 0), (0, -3.4), (0, 3.4), (-2.4, -2.4), (2.4, 2.4), (-2.4, 2.4), (2.4, -2.4)):
                    self.draw_sized(cx + ox, cy + oy)
            finally:
                self.flash, self.look = flash, look
        self.on_top = True
        try:
            self.draw(cx, cy)
        finally:
            self.on_top = False

    def draw_sized(self, cx, cy):
        s = self.scale
        if s == 1.0:
            return super().draw(cx, cy)
        # 크게/작게: 그리는 동안만 화면 배율을 바꾼다. 발 위치가 같게 카메라를 맞춘다.
        height = canvas.canvas_height
        sdl2.SDL_RenderSetScale(canvas.renderer, DOT * s, DOT * s)
        canvas.canvas_height = height / s
        try:
            super().draw(self.x - (self.x - cx) / s, self.y - (self.y - cy) / s)
        finally:
            canvas.canvas_height = height
            sdl2.SDL_RenderSetScale(canvas.renderer, DOT, DOT)


class OpenView:
    """벌판은 시야 가림이 없다: 모두 보인다."""
    fog = 0
    reach = 10 ** 5
    scale = 1.0

    def visible(self, *args):
        return True

    def draw(self, *args):
        pass


class Dusk:
    """해 질 녘에서 천천히 밤으로. 너무 어두워지지 않는다."""

    def __init__(self):
        self.t = 0.0
        self.light, self.fog, self.reach = 1.0, 0, 10 ** 5
        self.name, self.clock = "저녁", ""

    def update(self, dt):
        self.t += dt
        self.light = 1.0 - 0.24 * min(1.0, self.t / BOSS_AT)


class Waves:
    """좀비를 보내는 쪽 (zombie_spawn.Spawner 자리에 들어간다)."""

    def __init__(self):
        self.next_in = 0.5
        self.near_in = 0.5
        self.show = waves.Show()
        self.hard_limit = ALIVE_HARD
        self.boss = None
        self.boss_call = BOSS_CALL
        self.boss_born = 0.0
        self.heat = 0.0

    def feel_player(self, dt, game, alive):
        t = game.clock
        level = game.growth.level if game.growth is not None else 0
        want = (level - curve(EXPECT_LEVEL, t)) / 5                 # 시간표보다 센가
        share = game.hero.hp / 100
        want += 0.35 if share > 0.8 else -0.5 if share < 0.35 else 0.0
        if t > 20:                                                  # 나온 놈을 바로 치우는가
            want += 0.4 if len(alive) < curve(ALIVE, t) * 0.55 else 0.0
        want = max(HEAT_RANGE[0], min(HEAT_RANGE[1] * min(1.0, t / 220), want))   # 첫 3분은 천천히
        step = HEAT_SPEED * dt
        self.heat += max(-step, min(step, want - self.heat))

    def place(self, game):
        """시작: 가까이 몇 놈 (바로 쏠 것이 있게)."""
        out = []
        hx, hy = game.hero.x, game.hero.y
        for i in range(9):
            a = i / 9 * 2 * pi + 0.4
            far = 1.0 if i % 2 else 0.72
            out.append(HordeZombie(random.choice(game.walker_looks), hx + cos(a) * 340 * far,
                                   hy + sin(a) * 230 * far, "walker"))
        return out

    def spot(self, game, angle=None, spread=pi):
        """화면 바로 밖의 한 점."""
        w, h = getattr(game, "view_w", 720) / 2 + 40, getattr(game, "view_h", 405) / 2 + 60
        field = getattr(game, "field", None)
        for _ in range(6):                                  # 막힌 자리(건물 속)는 피한다
            a = random.uniform(-pi, pi) if angle is None else angle + random.uniform(-spread, spread)
            c, s = cos(a), sin(a)
            k = min(w / (abs(c) or 1e-6), h / (abs(s) or 1e-6))
            x, y = game.hero.x + c * k, game.hero.y + s * k
            if field is None or field.free(x, y, 18):
                break
        return x, y

    def boss_spot(self, game):
        """화면 안, 가장자리에서 안쪽: 왼쪽이나 오른쪽 (아래는 HUD, 위는 알림)."""
        w, h = getattr(game, "view_w", 720), getattr(game, "view_h", 405)
        side = random.choice((-1, 1))
        spots = [(game.hero.x + sx * w * 0.27, game.hero.y + sy * h) for sy in (0.02, 0.14, -0.1)
                 for sx in (side, -side)]
        field = getattr(game, "field", None)
        return next((p for p in spots if field is None or field.free(*p, 30)), spots[0])

    def make(self, game, x, y, kind=None):
        t = game.clock
        if kind is None and getattr(game, "specials", None) is not None:
            kind = game.specials.pick(game, t)
        if kind is None:
            roll = random.random()
            spitting = sum(1 for z in game.zombies if z.alive and getattr(z, "ranged", False))
            late = max(0.0, min(1.0, (t - LATE_FROM) / (LATE_FULL - LATE_FROM)))
            brute_share = BRUTE_SHARE * (1 + 0.8 * late)
            if t >= BRUTE_FROM and roll < brute_share:
                kind = "brute"
            elif (t >= SPITTER_FROM and roll < brute_share + SPITTER_SHARE * (1 + 1.2 * late)
                  and spitting < min(SPITTERS_AT_ONCE, curve(SPIT_CAP, t))):
                kind = "spitter"
            elif t >= RUNNER_FROM and roll > 1 - RUNNER_SHARE:
                kind = "runner"
            else:
                kind = "walker"
                roll = random.random()
                for since, extra, share in EXTRAS:
                    if t >= since:
                        if roll < share:
                            kind = extra
                            break
                        roll -= share
        if kind == "spitter":
            z = Spitter(game.spitter_look, x, y)
            z.state, z.seen_time, z.gems, z.kind = "chase", 1.0, 3, "spitter"
            z.soft = 1.0 / ((1 + t / TOUGHER) * (1 + HEAT_TOUGH * max(0.0, self.heat)))
            game.zombies.append(z)
            return z
        look = game.kind_looks.get(kind, game.zombie_look)
        if kind == "imp":
            look = random.choice(game.imp_looks)
        elif kind == "walker":
            look = random.choice(game.walker_looks)
        z = HordeZombie(look, x, y, kind)
        tough = 1 + HEAT_TOUGH * max(0.0, self.heat)
        if kind == "walker":
            z.pace *= WALKER_PACE
        if kind != "boss":
            z.pace *= ZOMBIE_PACE
            z.soft /= (1 + t / TOUGHER) * tough
            z.pace *= (1 + QUICKER * min(1.0, t / BOSS_AT)) * (1 + HEAT_QUICK * self.heat)
            z.pace *= 1 + 0.1 * max(0.0, min(1.0, (t - LATE_FROM) / (LATE_FULL - LATE_FROM)))     # 후반은 걸음도 조금 더
        else:
            z.soft /= tough
        game.zombies.append(z)
        return z

    def update(self, dt, game):
        t = game.clock
        alive = [z for z in game.zombies if z.alive]
        for z in alive:                                      # 멀리 처진 놈은 앞으로
            if hypot(z.x - game.hero.x, z.y - game.hero.y) > FAR:
                z.x, z.y = self.spot(game)
        self.feel_player(dt, game, alive)
        if self.boss is None and t >= BOSS_AT:
            self.boss = self.make(game, *self.boss_spot(game), kind="boss")
            self.boss.base_pace = self.boss.pace
            self.boss_at = (self.boss.x, self.boss.y)
            game.juice.rings.append([self.boss.x, self.boss.y + 40, 0.0, 130, (255, 80, 60), 0.6])
            self.boss_born = t
            game.clear_boss(1.0)                       # 등장 순간 졸개를 바깥으로 즉시 (모습이 드러나게)
            game.big_news("거대한 놈이 온다!", "쓰러뜨리면 헬기가 내려온다", colour=(255, 120, 96), urgent=True)
            game.sounds.play("ai_infected_scream", 1.0)
            game.juice.boss_arrives(game)
        if self.boss is not None and self.boss.alive:
            boss = self.boss
            boss.bar_hit = max(0.0, getattr(boss, "bar_hit", 0.0) - dt)
            away = (abs(boss.x - game.hero.x) > getattr(game, "view_w", 720) * BOSS_KEEP[0]
                    or abs(boss.y - game.hero.y) > getattr(game, "view_h", 405) * BOSS_KEEP[1])
            boss.pace = getattr(boss, "base_pace", boss.pace) * (BOSS_HURRY if away else 1.0)
            self.boss_call -= dt
            if self.boss_call <= 0:
                self.boss_call = BOSS_CALL
                a = random.uniform(-pi, pi)
                for _ in range(BOSS_CALLS if len(alive) <= BOSS_MINIONS else 0):
                    self.make(game, *self.spot(game, a, 0.35), kind="runner")
        self.show.update(dt, game)                           # 시간표형 웨이브 (waves.py)
        resting = self.show.rest > 0                         # 쉬는 구간: 새로 안 보낸다
        self.near_in -= dt
        if self.near_in <= 0 and self.boss is None and not resting:          # 어디를 가든 곁에 좀비가 있다
            self.near_in = NEAR_EVERY
            w, h = getattr(game, "view_w", 720) / 2 + 80, getattr(game, "view_h", 405) / 2 + 100
            far = [z for z in alive if abs(z.x - game.hero.x) > w or abs(z.y - game.hero.y) > h]
            short = curve(NEAR, t) - (len(alive) - len(far))
            if short > 0:
                for _ in range(1 if len(alive) - len(far) > 4 else 5):     # 거의 비었으면 한꺼번에
                    if len(alive) < min(ALIVE_HARD, curve(ALIVE, t) * 1.2):
                        alive.append(self.make(game, *self.spot(game)))
                    elif far:                                # 이미 많으면 멀리 처진 놈을 데려온다
                        z = max(far, key=lambda z: hypot(z.x - game.hero.x, z.y - game.hero.y))
                        far.remove(z)
                        if z is not self.boss:
                            z.x, z.y = self.spot(game)
        self.next_in -= dt
        if self.next_in <= 0 and not resting:
            more = 1 + HEAT_MORE * self.heat
            self.next_in = curve(GAP, t) / more
            if self.boss is not None and self.boss.alive:
                more *= BOSS_CROWD                           # 보스전: 잡몹을 줄여 보스가 보이게
            cap = min(ALIVE_HARD, curve(ALIVE, t) * more)
            if self.boss is not None and self.boss.alive:
                cap = min(cap, BOSS_MINIONS + 1)             # 보스전: 졸개는 이만큼까지만 (보스 + 졸개)
            if len(alive) < cap:
                self.make(game, *self.spot(game, *game.events.come_from()))


# 총의 박자 (2026-12-11 "총 쏘는 속도가 일정하지 않고"): 서 있으면 0.64초, 걸으면 0.28초에 한 발이었고
# 큰 놈이 죽거나 터질 때마다 총까지 멈췄다. 이제 발사 시점은 이 박자 하나가 정한다.
BEAT_SHARE = 0.45             # 박자 = (총의 한 동작 + 쉼) x 이것  -> 자동 약 0.28초, 직접 조준은 AIM_PACE 배
STOP_KEEP = 0.2               # 이보다 짧은 '멈칫'은 쓰지 않는다 (보스 처치의 긴 멈춤만 남음)


# 화면 넓게 (2026-12-11 "화면 축소를 더 하고"): 휠이나 +/- 로 1.5~3배, 시작은 가장 넓은 1.5배.
# 주인공은 크게 그리지 않는다(1.0). 좀비 크기는 KINDS 의 scale 이 주인공에 맞춘다.
HORDE_ZOOM = 1.5
HORDE_ZOOM_STEPS = (1.5, 2.0, 2.5, 3.0)
HERO_SCALE = 1.0
ZOOM_IN_KEYS = (sdl2.SDLK_EQUALS, sdl2.SDLK_PLUS, sdl2.SDLK_KP_PLUS)
ZOOM_OUT_KEYS = (sdl2.SDLK_MINUS, sdl2.SDLK_KP_MINUS)


@contextmanager
def enlarged():
    """이 안에서는 HERO_SCALE배로 그린다. 좌표는 (x / HERO_SCALE, y / HERO_SCALE)로 넘긴다."""
    height = canvas.canvas_height
    sdl2.SDL_RenderSetScale(canvas.renderer, DOT * HERO_SCALE, DOT * HERO_SCALE)
    canvas.canvas_height = height / HERO_SCALE
    try:
        yield
    finally:
        canvas.canvas_height = height
        sdl2.SDL_RenderSetScale(canvas.renderer, DOT, DOT)


class HordeGame(RedJacketGame):
    horde = True
    hero_choice = "pistol"          # "rifle": 이전 라이플 그림
    zoom_steps, zoom_default = HORDE_ZOOM_STEPS, HORDE_ZOOM

    @property
    def shake_on(self):
        """설정창의 "화면 흔들림"과 V 키가 같은 값을 쓴다."""
        return play_rules.SHAKE_ON

    def __init__(self):
        super().__init__()
        folder = ROOT / "assets/areas/field"
        self.hero_disc = pico2d.load_image(str(folder / "hero_disc.png"))
        self.hero_ring = pico2d.load_image(str(folder / "hero_ring.png"))
        self.ground_img = None
        self.outline_hero(self.gun_looks["rifle"])
        self.outline_hero(self.gun_looks["pistol"], pistol=True)
        self.gun_looks["pistol"].gun_shift = lambda: 0    # 총 끝 밀기는 다리까지 잘라 옮겨 왼쪽에서 끊겨 보였다
        self.gun_looks["pistol"].LINGER = 1.2             # 쏠 상대가 잠깐 없어도 총을 내리지 않게
        for look in self.gun_looks.values():
            look.STEADY = True                            # 2026-12-11 "총 쏠 때 안 흔들리면": 반동 자세 없음
        # 2026-12-11 사용자 "그게(권총) 더 완성도가 있어 보이긴 하던데": 권총 주인공이 기본. 총 성능은 그대로.
        self.hero_choice = "rifle" if os.environ.get("BUSAN_LOOK") == "rifle" else "pistol"   # 되돌리기: BUSAN_LOOK=rifle
        self.zoom, self.zoom_shown = HORDE_ZOOM, float(HORDE_ZOOM)
        self.scale_muzzle(self.gun_looks["pistol"], "muzzle")
        self.scale_muzzle(self.gun_looks["rifle"], "_at")
        self.zombie_edge = SheetLook(folder / "zombie_edge")      # 어두운 1px 외곽선 (tools/map/horde_art.py)
        self.zombie_edge.plain = self.zombie_edge                  # 시체도 같은 그림
        self.walker_sheets = [self.zombie_edge] + [SheetLook(folder / f"zombie_edge_{v}") for v in "bc"]   # 옷 색 변형
        for look in self.walker_sheets[1:]:
            look.plain = look
        self.boss_sheet = SheetLook(folder / "boss_sheet")        # 보스 전용: 두 배 해상도 + 붉은 테
        self.boss_sheet.plain = self.boss_sheet
        self.spitter_look = spitter.SpitterLook(folder / "spitter_edge")
        names = ("runner", "brute", "bomber", "splitter", "armored", "charger", "crawler", "dog")
        self.mon_looks = {name: SheetLook(folder / f"mon_{name}") for name in names}   # 종류별 실루엣
        self.mon_looks["spawnling"] = self.mon_looks["crawler"]                        # 갈라진 새끼는 기어 온다
        imps = [SheetLook(folder / f"mon_imp_{colour}") for colour in IMP_COLOURS]
        for look in (*self.mon_looks.values(), *imps):
            look.plain = look                                    # 시체도 같은 실루엣
        self.imp_sheets = imps
        self.glow_img = pico2d.load_image(str(folder / "glow.png"))
        self.reset()

    def scale_muzzle(self, look, name):
        """크게 그린 만큼 총구 위치도 몸에서 멀어진다."""
        original = getattr(look, name)

        def scaled(hero, *args):
            x, y = original(hero, *args)
            return hero.x + (x - hero.x) * HERO_SCALE, hero.y + (y - hero.y) * HERO_SCALE
        setattr(look, name, scaled)

    def outline_hero(self, look, pistol=False):
        """난전에서도 주인공이 보이게: 주인공 그림 뒤에 밝은 테두리를 깐다."""
        from rifle_look import ORIGIN
        field = ROOT / "assets/areas/field"
        if pistol:
            edges = {key: hero_pop.rim(field / "hero_outline_pistol" / f"{key}.png", look.sources[key])
                     for key in look.images if key not in ("fall", "down")}
            for key, path in look.sources.items():       # 재킷은 선명하게, 몸은 조금 밝게
                look.images[key] = hero_pop.vivid(path)
        else:
            edges = {key: pico2d.load_image(str(field / "hero_outline" / f"{key[0]}_{key[1]}_{key[2]}.png"))
                     for key in look.rifle}
        small = look.draw

        def draw(pose, time, x, feet_y, facing, *args, **kwargs):
            with enlarged():
                return small(pose, time, x / HERO_SCALE, feet_y / HERO_SCALE, facing, *args, **kwargs)

        def outlined(pose, time, x, feet_y, facing, *args, **kwargs):
            from rifle_look import FALLBACK
            self.hero_edge = None
            if look.sprite not in FALLBACK:
                if pistol:                     # 64점 그림 한 장을 좌우로 뒤집어 쓴다 (pistol_hero._blit 과 같은 자리)
                    self.hero_edge = (edges[look.sprite], "" if facing > 0 else "h",
                                      x / HERO_SCALE, feet_y / HERO_SCALE + 26 / PISTOL_K, 64 / PISTOL_K)
                else:
                    self.hero_edge = (edges[look.visual(facing)], "", x / HERO_SCALE,
                                      feet_y / HERO_SCALE + (ORIGIN[1] - 48) * look.scale, 96 * look.scale)
                img, flip, ex, ey, size = self.hero_edge
                with enlarged():
                    img.composite_draw(0, flip, ex, ey, size, size)
            if len(args) <= 2 and kwargs.get("alpha", 1.0) == 1.0:      # 좀비 위에 한 번 더 그릴 것
                self.hero_again = (draw, (pose, time, x, feet_y, facing) + args, kwargs)
                if look.sprite not in FALLBACK:
                    self.hero_image = look.images[look.sprite] if pistol else look.rifle[look.visual(facing)]
                    for gx, gy, age in self.trail:        # 구르기 잔상
                        draw(pose, time, gx - self.draw_cam[0], gy - self.draw_cam[1], facing,
                             **{"alpha": max(0.0, 0.3 * (1 - age / TRAIL_LIFE))})
            if self.blinking():                   # 맞은 뒤 무적: 깜빡인다
                kwargs = {**kwargs, "alpha": kwargs.get("alpha", 1.0) * 0.25}
            return draw(pose, time, x, feet_y, facing, *args, **kwargs)
        look.draw = outlined

    def blinking(self):
        return getattr(self, "blink", 0.0) > 0 and int(self.blink * 12) % 2 == 1

    def spit_hit(self, shot):
        zombie_attacks.hurt_hero(self, 1, shot, "침에 맞았다")

    def hero_hit_fx(self, *args, **kwargs):
        super().hero_hit_fx(*args, **kwargs)
        self.hit_red = getattr(self, "hit_red", 0.0) * 0.45          # 화면 붉어짐은 옅게: 하트와 깜빡임이 알려 준다
        self.shake_amp = min(self.shake_amp, SHAKE_MAX if self.shake_on else 0.0)
        if not self.shake_on:
            self.shake = 0.0

    def steady_facing(self):
        """걷는 방향과 쏘는 방향이 번갈아 몸이 팔랑거렸다: 겨누는 동안은 겨눈 쪽을 본다."""
        hero = self.hero
        if hero.dead or self.aim[0] is None or not (self.holding or self.auto_target is not None):
            return
        side = self.mouse_world(*self.aim)[0] - hero.x
        want = 1 if side > 0 else -1
        if abs(side) >= FACE_SIDE and want != self.face_shown and self.clock - self.face_at >= FACE_WAIT:
            self.face_shown, self.face_at = want, self.clock
        hero.facing = self.face_shown

    def feel_hero(self, dt, before):
        """걷기·구르기·맞음을 알아채서 그림 효과를 남긴다."""
        hero = self.hero
        speed = hypot(hero.x - before[0], hero.y - before[1]) / dt if dt > 0 else 0.0
        self.walking = speed > 20
        for ghost in self.trail:
            ghost[2] += dt
        self.trail = [g for g in self.trail if g[2] < TRAIL_LIFE]
        if speed > ROLL_SPEED and (not self.trail or self.trail[-1][2] > 0.045):
            self.trail.append([hero.x, hero.y, 0.0])
        if hero.hp < self.last_hp - 0.5:                  # 맞았다: 주인공이 번쩍, 붉은 조각
            self.hurt_flash = HURT_FLASH
            self.juice.burst(hero.x, hero.y + 24, 10, ((255, 90, 70), (150, 24, 20), (255, 200, 180)), 140, 1.2)
            self.juice.white, self.juice.white_colour = 0.09, (255, 30, 20)
            self.juice.shake(self, SHAKE_MAX, 0.12)
        self.last_hp = hero.hp
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        self.glow = max(0.0, self.glow - dt)

    def glow_hero(self):
        """맞았을 때는 하얗게, 레벨업 때는 하늘빛으로 겹쳐 밝힌다."""
        if self.hero_again is None or self.hero_image is None or not (self.hurt_flash > 0 or self.glow > 0):
            return
        draw, args, kwargs = self.hero_again
        tex = self.hero_image.texture
        sdl2.SDL_SetTextureBlendMode(tex, sdl2.SDL_BLENDMODE_ADD)
        if self.hurt_flash <= 0:
            sdl2.SDL_SetTextureColorMod(tex, 90, 200, 255)
        try:
            strength = self.hurt_flash / HURT_FLASH if self.hurt_flash > 0 else min(1.0, self.glow)
            draw(*args, **{**kwargs, "alpha": 0.9 * strength})
        finally:
            sdl2.SDL_SetTextureBlendMode(tex, sdl2.SDL_BLENDMODE_BLEND)
            sdl2.SDL_SetTextureColorMod(tex, 255, 255, 255)

    def reset(self):
        super().reset()
        if not hasattr(self, "zombie_edge"):           # 부모의 __init__ 이 먼저 한 번 부른다
            return
        self.gun_show = {"name": "권총", "sprite": "pistol"} if self.hero_choice == "pistol" else {}
        self.pistol_look = self.gun_looks[self.hero_choice]
        self.pistol_look.reset()
        self.kind_looks = {k: TintLook(self.boss_sheet if k == "boss" else self.mon_looks.get(k, self.zombie_edge),
                                       v["tint"])
                           for k, v in KINDS.items() if v["tint"]}
        self.imp_looks = [TintLook(sheet, KINDS["imp"]["tint"]) for sheet in self.imp_sheets]
        self.walker_looks = [TintLook(sheet, KINDS["walker"]["tint"]) for sheet in self.walker_sheets]
        spitter.EXTRA_BLOCKS = self.field_walls          # 침은 건물·차에 막힌다
        self.senses = False                  # 숨기·소리 없이 모두 달려든다
        self.vision = OpenView()
        self.daylight = Dusk()
        self.people = []
        self.bag = {k: 0 for k in self.bag}  # 라이플 하나만
        self.bag_places = []
        self.supplies = []
        self.spawner = Waves()
        self.trickle = True
        self.zombies = self.spawner.place(self)
        self.heals = []                      # [x, y, age]
        zombie_attacks.reset(self)
        self.trail = []                      # 구르기 잔상 [x, y, age]
        self.walking = False
        self.face_shown, self.face_at = 1, -9.0
        self.auto_target = None
        self.hurt_flash = self.glow = 0.0
        self.last_hp = 100.0
        self.hero_image = self.hero_again = None
        self.draw_cam = (0.0, 0.0)
        self.powers = powers.Powers()
        self.arsenal = arsenal.Arsenal()
        self.got_card = None                 # 방금 고른 강화 [키, 이름, 단계, 지난 시간]
        self.specials = specials.Specials()
        self.skills = skills.Skills()
        self.sounds.trim = MIX
        self.gun_sounds = {gun[3]: sorted(n for n in self.sounds.wavs if n.startswith(f"{gun[3]}__"))
                           for gun in GUNS}
        self.sounds.family["shot"] = self.gun_sounds["gun"]      # 낮은 '쿵'이 있는 묵직한 총소리
        self.music = horde_music.HordeMusic(self.sounds)
        self.aim_pace = 1.0
        self.picked_seen = 0
        self.juice = juice.Juice()
        self.juice.shake_on = self.shake_on
        self.last_level = 0
        self.blasts = []                     # [x, y, age]
        self.grenade_in = GRENADE_EVERY[0]
        self.field = field_things.Field((self.hero.x, self.hero.y))
        self.events = map_events.MapEvents()       # 보급 투하·생존자·구역 이름
        self.missions = missions.Missions()        # 판 중간의 작은 임무
        self.numbers = []                    # 피해 숫자 [x, y, 글자, 큰가, age]
        self.recorded = None
        self.holding = False                 # 마우스를 누르고 있다 = 직접 조준
        self.beat, self.beat_now = 0.0, False
        self.auto_target = None
        self.edge_warn = None                # [무리가 오는 각도, age]
        self.ticker = ticker.Ticker()        # 알림 띠 (화면 위 한 줄)
        self.gun_changed_at = -9.0
        self.chains = []                     # 번지는 폭발 [남은 s, x, y]
        self.won_in = None
        self.burning = []                    # 불타는 차 [Thing, 남은 s]
        self.scorches = []                   # 터진 자리의 그을음 (x, y)
        self.car_hits = {}                   # id(차) -> 맞은 수
        self.field.scorches = self.scorches
        self.big_news("10분을 버티고 거대한 놈을 잡으면 헬기 탈출")
        self.big_news("결정을 먹으면 레벨업 → 카드 → 총이 진화")

    def big_news(self, title, sub="", **how):
        """알림 한 줄을 띠에 올린다 (ticker.py: urgent·idle·colour·arrow)."""
        self.ticker.push(title, sub, **how)

    @property
    def news(self):
        """지금 띠에 뜬 알림 [제목, 덧말, 지난 s, ...] 또는 None. None을 넣으면 모두 지운다."""
        return self.ticker.now

    @news.setter
    def news(self, value):
        assert value is None
        self.ticker.clear()

    # ---- 조작 ----
    def next_weapon(self):
        return None

    def right_click(self, sx, sy):
        return                               # 우클릭에는 아무것도 없다 (2026-12-11 폭탄 뺌)

    def click(self, sx, sy):
        """누르는 것은 겨눌 곳만 바꾼다: 실제 발사는 박자(gun_beat)가 정한다."""
        if self.beat_now:
            return super().click(sx, sy)
        self.aim = (sx, sy)

    def might(self):
        """지금의 화력 단계 0..4."""
        if self.growth is None:
            return 0
        got = self.growth.taken
        n = sum(got.get(k, 0) for k in MIGHT_CARDS) + 3 * sum(1 for k in EVOLUTIONS if got.get(k))
        return max(sum(1 for step in MIGHT_STEPS if n >= step),
                   sum(1 for step in MIGHT_LEVELS if self.growth.level + 1 >= step))

    def grow_stronger(self):
        """화력 단계가 올랐으면 총이 바뀐다: 큰 알림 + 충격파 + 다른 총소리."""
        level = self.might()
        up = level > self.juice.might
        self.juice.might = level
        name, why, _, sound, extra_mag = GUNS[level]
        self.sounds.family["shot"] = self.gun_sounds[sound] or self.gun_sounds["gun"]
        if self.hero_choice == "pistol":
            self.gun_show = {"name": name, "sprite": f"horde_gun{level}" if level else "pistol"}
        if self.growth is not None:
            self.growth.extra_mag = extra_mag
        if not up:
            return
        hero = self.hero
        self.gun_changed_at = self.clock                  # 무기칸이 번쩍인다
        if self.growth is not None:                       # 새 총은 가득 채워서
            self.ammo, self.growth.reload = self.growth.mag(), None
        self.big_news(f"무기 진화: {name}", why, urgent=True)
        for delay, radius in ((0.0, 90), (-0.07, 160), (-0.14, 230)):
            self.juice.rings.append([hero.x, hero.y + 20, delay, radius, (255, 176, 60), 0.45])
        self.juice.burst(hero.x, hero.y + 30, 46, ((255, 176, 60), (255, 232, 160)), 280, 1.8)
        self.juice.white, self.juice.white_colour = 0.35, (255, 220, 130)
        for z in list(self.zombies):                      # 충격파: 가까운 놈은 크게 밀려난다
            if z.alive and getattr(z, "kind", "") != "boss" and hypot(z.x - hero.x, z.y - hero.y) < 190:
                z.reel(hero.x, hero.y, 85, "stagger", 0.7)
        self.sounds.play("evolve", 1.0)
        self.sounds.play("boom", 0.5)

    def beat_period(self):
        w = self.hero.weapon
        gun = GUNS[self.juice.might]
        return (w["time"] + w["cooldown"]) * BEAT_SHARE * gun[2]  # 빠른 손·직접 조준은 w에 이미 곱해져 있다

    def gun_info(self, tier):
        """(총 이름, 왜 좋아졌나)."""
        return GUNS[tier][0], GUNS[tier][1]

    def next_gun(self):
        """(적어도 이 레벨이면, 총 이름). 마지막 총이면 None."""
        m = self.juice.might
        return None if m >= len(GUNS) - 1 else (MIGHT_LEVELS[m], GUNS[m + 1][0])

    def evolved_shot(self, struck, ox, oy, ax, ay):
        """진화한 총이 원래 총알에 더하는 것: 단계마다 쏘는 방식이 다르다."""
        tier = self.juice.might
        angle = atan2(ay - oy, ax - ox)
        if tier == 1:
            self.twin_shot(struck, ox, oy, angle)
        elif tier == 2:
            self.shotgun_shot(struck, ox, oy, angle)
        elif tier == 3:
            self.rail_shot(struck, ox, oy, angle)
        elif tier >= 4:
            self.boom_shot(struck, ax, ay)

    def extra_hit(self, z, share, ox, oy):
        """덧붙는 총알의 피해. 보스에게는 절반."""
        self.damage(z, share * (0.5 if getattr(z, "kind", "") == "boss" else 1.0), ox, oy)

    def on_line(self, ox, oy, angle, long, wide):
        """그 줄에 걸리는 산 좀비 [(거리, 좀비)] - 가까운 것부터."""
        ux, uy = cos(angle), sin(angle)
        found = []
        for z in self.zombies:
            if not z.alive:
                continue
            s = getattr(z, "scale", 1.0)
            dx, dy = z.x - ox, z.y + CHEST * s - oy
            along = dx * ux + dy * uy
            if 0 < along < long and abs(dx * uy - dy * ux) <= wide * max(1.0, s * 0.8):
                found.append((along, id(z), z))
        return [(along, z) for along, _, z in sorted(found)]

    def twin_shot(self, struck, ox, oy, angle):
        """② 쌍권총: 두 번째 총은 다른 방향의 좀비를 따로 겨눈다."""
        hero = self.hero
        half_w, half_h = self.view_w / 2, self.view_h / 2
        best, best_score = None, None
        for z in self.zombies:
            if not z.alive or z is struck or abs(z.x - hero.x) > half_w or abs(z.y - hero.y) > half_h:
                continue
            d = hypot(z.x - hero.x, z.y - hero.y)
            if d > TWIN_REACH:
                continue
            turn = atan2(z.y + CHEST - oy, z.x - ox) - angle
            same = abs(atan2(sin(turn), cos(turn))) < 0.9           # 첫 총과 같은 쪽은 뒤로 미룬다
            score = (same, d)
            if best_score is None or score < best_score:
                best, best_score = z, score
        z = best if best is not None else struck
        if z is None or not z.alive:
            return
        tx, ty = z.x, z.y + CHEST * getattr(z, "scale", 1.0)
        sx = hero.x - (ox - hero.x) if (tx - hero.x) * (ox - hero.x) < 0 else ox      # 뒤쪽은 반대 손
        sy = oy + (7 if z is struck else -3)
        self.juice.tracers.append([sx, sy, tx, ty, 0.0])
        self.juice.side_flash.append([sx, sy, atan2(ty - sy, tx - sx), 0.0])
        self.juice.impact(tx, ty)
        self.extra_hit(z, TWIN_SHARE, sx, sy)

    def shotgun_shot(self, struck, ox, oy, angle):
        """③ 산탄총: 부채꼴로 퍼지고, 맞은 놈은 뒤로 날아간다."""
        hit = {id(struck)} if struck is not None and getattr(struck, "kind", "") != "boss" else set()
        for i in range(PELLETS):
            a = angle + (i - (PELLETS - 1) / 2) * PELLET_SPREAD
            found = next(((d, z) for d, z in self.on_line(ox, oy, a, PELLET_LONG, 20) if id(z) not in hit), None)
            d = PELLET_LONG * random.uniform(0.82, 1.0) if found is None else found[0]
            self.juice.pellets.append([ox + cos(a) * 12, oy + sin(a) * 12, ox + cos(a) * d, oy + sin(a) * d, 0.0])
            if found is None:
                continue
            z = found[1]
            if getattr(z, "kind", "") != "boss":
                hit.add(id(z))
            self.juice.impact(ox + cos(a) * d, oy + sin(a) * d)
            self.extra_hit(z, PELLET_SHARE, ox, oy)
            if not getattr(z, "heavy", False):
                z.x += cos(a) * PELLET_PUSH
                z.y += sin(a) * PELLET_PUSH
        if struck is not None and struck.alive and not getattr(struck, "heavy", False):
            struck.x += cos(angle) * PELLET_PUSH
            struck.y += sin(angle) * PELLET_PUSH

    def rail_shot(self, struck, ox, oy, angle):
        """④ 관통 소총: 굵은 선 위의 좀비를 모두 뚫는다."""
        behind = [z for _, z in self.on_line(ox, oy, angle, RAIL_LONG, RAIL_WIDE) if z is not struck]
        self.juice.beams.append([ox + cos(angle) * 10, oy + sin(angle) * 10,
                                 ox + cos(angle) * RAIL_LONG, oy + sin(angle) * RAIL_LONG, 0.0])
        for z in behind[:RAIL_MOST]:
            self.juice.impact(z.x, z.y + CHEST * getattr(z, "scale", 1.0), 1.3)
            self.extra_hit(z, RAIL_SHARE, ox, oy)

    def boom_shot(self, struck, ax, ay):
        """⑤ 폭발 소총: 착탄한 곳이 터지고, 옆의 좀비에게로 번진다."""
        x, y = (struck.x, struck.y) if struck is not None else (ax, ay - CHEST)
        self.boom(x, y, BOOM_R, BOOM_SHARE)
        near = [z for z in self.zombies if z.alive and CHAIN_FAR[0] < hypot(z.x - x, z.y - y) < CHAIN_FAR[1]]
        for i, z in enumerate(random.sample(near, min(CHAIN_BOOMS, len(near)))):
            self.chains.append([CHAIN_GAP * (i + 1), z.x, z.y])

    def boom(self, x, y, radius, share):
        self.blasts.append([x, y, 0.0, radius])
        self.juice.rings.append([x, y + 10, 0.0, radius, FIRE_PINK, 0.25])
        self.juice.burst(x, y + 14, 8, ((255, 214, 110), FIRE_PINK, (255, 244, 214)), 190, 1.2)
        self.sounds.play("boom", 0.3, at=(x, y))
        for z in [z for z in self.zombies if z.alive and hypot(z.x - x, z.y - y) < radius]:
            self.extra_hit(z, share, x, y)

    def update_chains(self, dt):
        for c in self.chains:
            c[0] -= dt
        ready = [c for c in self.chains if c[0] <= 0]
        self.chains = [c for c in self.chains if c[0] > 0]
        for _, x, y in ready:
            self.boom(x, y, CHAIN_BOOM_R, CHAIN_BOOM_SHARE)

    def idle_reload(self, dt):
        grow = self.growth
        if grow is None or grow.reload is not None or self.holding or self.auto_target is not None or self.hero.dead:
            self.idle_for = 0.0
            return
        self.idle_for = getattr(self, "idle_for", 0.0) + dt
        if self.idle_for >= IDLE_RELOAD and 0 < self.ammo < grow.mag():
            grow.start_reload(self, left=self.ammo)
            self.idle_for = 0.0

    def gun_beat(self, dt):
        """시간을 모아 박자마다 한 발. 남은 시간은 다음 박자로 넘겨서 프레임 속도와 상관없이 일정하다."""
        hero = self.hero
        period = self.beat_period()
        self.beat += dt
        ready = (self.aim[0] is not None and (self.holding or self.auto_target is not None)
                 and self.ammo > 0 and not hero.dead and hero.roll <= 0 and hero.pickup <= 0
                 and (self.growth is None or self.growth.reload is None))
        if not ready or self.beat < period:
            self.beat = min(self.beat, period)              # 쉬는 동안에는 '다음 발 준비됨'까지만 쌓인다
            return
        self.beat -= period
        if self.beat > period * 0.5:
            self.beat = 0.0
        hero.slash, hero.slash_cooldown = None, 0.0         # 앞 발의 뒷동작은 끊는다
        stunned, hero.reeling, hero.grabbed = (hero.reeling, hero.grabbed), 0.0, 0.0
        self.beat_now = True
        self.click(*self.aim)
        self.beat_now = False
        hero.reeling, hero.grabbed = stunned
        if hero.slash is not None:
            hero.slash["time"] = hero.slash["hit_at"]       # 이번 프레임에 바로 나간다

    def press(self, sx, sy):
        if self.growth is not None and self.growth.paused:
            button = horde_cards.button_at(sx, sy) if self.growth.choice else None
            if button is not None and not self.growth.skip_intro():
                (horde_cards.reroll if button == "reroll" else horde_cards.skip)(self.growth, self)
                return
            return super().press(sx, sy)
        self.set_aiming(True)
        self.aim = (sx, sy)
        super().press(sx, sy)

    def release(self, sx, sy):
        self.set_aiming(False)
        super().release(sx, sy)

    def set_aiming(self, on):
        """직접 조준을 켜고 끈다: 발사 간격이 달라진다."""
        self.holding = on
        self.aim_pace = skills.AIM_PACE if on else 1.0
        if self.growth is not None:
            self.growth.apply(self)

    def key_down(self, key, keys):
        if key in ZOOM_IN_KEYS + ZOOM_OUT_KEYS and self.dev.editing is None:    # 개발 창에 숫자 치는 중이 아니면
            self.wheel(1 if key in ZOOM_IN_KEYS else -1)
            return
        if key == sdl2.SDLK_v:
            play_rules.SHAKE_ON = self.juice.shake_on = not play_rules.SHAKE_ON
            user_data.save()
            self.big_news("화면 흔들림 " + ("켬" if self.shake_on else "끔"), urgent=True)
            return
        if self.growth is not None and self.growth.paused:
            if key == sdl2.SDLK_t:
                horde_cards.reroll(self.growth, self)
                return
            if key == sdl2.SDLK_x:
                horde_cards.skip(self.growth, self)
                return
        if not (self.growth is not None and self.growth.paused):
            if key in (sdl2.SDLK_TAB, sdl2.SDLK_f, sdl2.SDLK_1, sdl2.SDLK_q):
                return                       # 배낭·무기 바꾸기·줍기·붕대는 이 모드에 없다
        kind = self.growth.kind if self.growth is not None else None
        super().key_down(key, keys)
        if self.growth is not None and self.growth.kind != kind:
            self.big_news(f"탄 바꿈: {growth.AMMO[self.growth.kind][0]}", urgent=True)

    def nearest_target(self):
        hero = self.hero
        if self.won_in is not None:
            return None
        best, best_d = None, AUTO_RANGE
        half_w, half_h = self.view_w / 2 - 8, self.view_h / 2 - 8
        for z in self.zombies:
            if not z.alive or abs(z.x - hero.x) > half_w or abs(z.y - hero.y) > half_h:
                continue
            d = hypot(z.x - hero.x, z.y - hero.y)
            if d > TURN_ALWAYS and (z.x - hero.x) * self.face_shown < -FACE_SIDE:
                d *= TURN_COST
            if d < best_d:
                best, best_d = z, d
        if best_d > 80:                          # 급하지 않으면: 좀비가 몰린 폭발통
            for t in self.field.near(hero.x, hero.y, min(half_w, AUTO_RANGE), half_h):
                if t.kind in ("barrel", "pump") and hypot(t.x - hero.x, t.y - hero.y) > BARREL_R and sum(
                        z.alive and hypot(z.x - t.x, z.y - t.y) < BARREL_R * 0.8 for z in self.zombies) >= BARREL_CROWD:
                    return t
        boss = self.spawner.boss                 # 코앞에 다른 놈이 없으면 보스부터
        if (boss is not None and boss.alive and best_d > BOSS_FOCUS_CLEAR
                and abs(boss.x - hero.x) <= half_w and abs(boss.y - hero.y) <= half_h):
            return boss
        if best_d > 110:                         # 급하지 않으면: 좀비가 몰린 차를 쏴서 터뜨린다
            for t in self.field.near(hero.x, hero.y, min(half_w, AUTO_RANGE), half_h):
                if is_car(t) and hypot(t.x - hero.x, t.y - hero.y) > CAR_R and sum(
                        z.alive and hypot(z.x - t.x, z.y - t.y) < CAR_R * 0.85 for z in self.zombies) >= CAR_CROWD:
                    return t
        return best

    def boss_focus(self):
        boss = self.spawner.boss
        return boss is not None and boss.alive and self.clock - self.spawner.boss_born < BOSS_FOCUS

    def screen_at(self, x, y):
        k = self.zoom * DOT
        return (x - self.cam[0]) * k, HEIGHT - 1 - (y - self.cam[1]) * k

    def auto_fire(self):
        hero = self.hero
        if hero.dead or self.left or (self.growth is not None and self.growth.paused):
            return
        if not self.holding:
            target = self.nearest_target()
            old = self.auto_target
            if (target is not None and target is not self.spawner.boss and old is not None and old is not target and old in self.zombies and old.alive
                    and hypot(old.x - hero.x, old.y - hero.y) < AUTO_RANGE
                    and hypot(old.x - hero.x, old.y - hero.y) < hypot(target.x - hero.x, target.y - hero.y) * KEEP_TARGET
                    and not (hypot(target.x - hero.x, target.y - hero.y) < TURN_ALWAYS)):
                target = old                      # 비슷한 거리면 겨누던 놈을 계속
            self.auto_target = target
            if target is None:
                return
            self.aim = self.screen_at(target.x, target.y + CHEST * getattr(target, "scale", 1.0))

    # ---- 진행 ----
    def update(self, dt, keys):
        paused = self.growth is not None and self.growth.paused
        if self.juice.slow > 0 and not paused:           # 보스 등장·처치: 잠깐 느리게
            self.juice.slow -= dt
            dt *= self.juice.slow_share
        if not (paused or self.left):
            self.auto_fire()
            if self.hitstop < STOP_KEEP:
                self.hitstop = 0.0
            self.gun_beat(dt)
            self.idle_reload(dt)
        hero = self.hero
        if not hero.dead and (self.holding or self.auto_target is not None):
            self.pistol_look.linger = max(self.pistol_look.linger, 0.3)    # 겨눌 상대가 있으면 총을 계속 든다
        hero.move_k = HERO_PACE * (AIM_MOVE if self.holding else 1.0)
        before = [(b, b.x, b.y) for b in [hero] + [z for z in self.zombies if z.alive]]
        super().update(dt, keys)
        if self.hero is not hero:
            return
        self.juice.hero_at = (hero.x, hero.y + 20)
        self.juice.total = self.kills
        self.juice.update(dt)
        self.juice.update_later(self, dt)
        self.juice.shake_on = self.shake_on
        if not self.juice.shake_on:
            self.shake = 0.0
        if self.growth is not None and self.growth.level > self.last_level:
            self.last_level = self.growth.level
            self.juice.levelup(self)
            if self.growth.freeze > 0:                   # 카드가 뜨기 전, 느려진 틈을 더 또렷하게
                self.growth.freeze = LEVEL_PAUSE
            self.glow = 1.4
        if self.growth is not None and len(self.growth.picked) > self.picked_seen:      # 카드를 골랐다
            self.picked_seen = len(self.growth.picked)
            evo = "needs" in growth.CARDS[self.growth.picked[-1]]
            self.juice.rings.append([hero.x, hero.y + 20, 0.0, 120 if evo else 60,
                                     (255, 208, 70) if evo else (255, 244, 214), 0.45])
            self.juice.burst(hero.x, hero.y + 30, 40 if evo else 14,
                             ((255, 208, 70), (255, 244, 214)), 260 if evo else 150, 1.4)
            card = growth.CARDS[self.growth.picked[-1]]
            why = card["text"][0].split(" / ")[0].replace("진화! ", "")
            if evo:
                self.big_news(f"진화: {card['name']}", why, urgent=True)
                self.sounds.play("evolve", 1.0)
                self.juice.white, self.juice.white_colour = 0.35, (255, 220, 130)
            else:
                self.sounds.play("pickup", 0.8)
                self.sounds.play("evolve", 0.35)
                self.juice.white, self.juice.white_colour = 0.3, (180, 230, 255)
            key = self.growth.picked[-1]
            level = self.growth.taken.get(key, 1)
            self.got_card = [key, card["name"], level, 0.0]
            if not evo:
                name = f"{card['name']} Lv{level}" if level > 1 and key != "medkit" else card["name"]
                self.big_news(name, why, colour=(150, 225, 255))
            self.card_wave()
        if self.got_card is not None and not paused:
            self.got_card[3] += dt
            if self.got_card[3] > GOT_SHOW:
                self.got_card = None
        if paused or self.left:
            return
        if self.might() != self.juice.might and not hero.dead:     # 카드를 고르고 돌아온 순간 총이 바뀐다
            self.grow_stronger()
        self.feel_hero(dt, next((x, y) for b, x, y in before if b is hero))
        self.steady_facing()
        if self.won_in is None:
            self.powers.update(self, dt)
            self.arsenal.update(self, dt)
            self.specials.update(self, dt)
        self.condition.bleeding = False      # 붕대가 없으니 출혈도 없다
        if len(self.stains) > STAINS_MAX:    # 핏자국이 쌓이면 느려진다: 오래된 것부터 지움
            del self.stains[:len(self.stains) - STAINS_MAX]
        self.apart()
        self.clear_boss(dt)
        self.ring_cap(dt)
        self.terrain(before)
        self.hold_line(before)
        zombie_attacks.update(self, dt)
        self.update_pickups(dt)
        self.events.update(self, dt)
        self.missions.update(self, dt)
        self.update_numbers(dt)
        self.clear_corpses(dt)
        self.update_grenade(dt)
        self.update_cars(dt)
        self.merge_gems()
        if self.edge_warn is not None:
            self.edge_warn[1] += dt
            if self.edge_warn[1] > WARN_TIME:
                self.edge_warn = None
        self.ticker.update(dt)
        self.update_chains(dt)
        boss = self.spawner.boss
        if boss is not None and not boss.alive and self.won_in is None and not hero.dead:
            self.won_in = VICTORY_WAIT
            self.ticker.clear()
            self.big_news("헬기가 내려온다!", "부산으로")
            self.auto_target = None
            self.holding = False
        if self.won_in is not None:
            for z in self.zombies:           # 남은 놈들도 쓰러진다
                if z.alive:
                    z.kill(z.x - hero.x, z.y - hero.y)
            self.projectiles.clear()         # 탈출 장면에는 총알·빛줄기·침이 남지 않게
            self.bullets.clear()
            self.effects.clear()
            self.blasts.clear()
            self.juice.tracers.clear()
            self.juice.beams.clear()
            self.juice.pellets.clear()
            self.juice.shells.clear()
            self.chains.clear()
            self.juice.side_flash.clear()
            self.juice.muzzle = None
            self.won_in -= dt
            hero.hurt = 1.0
            if self.won_in <= 0:
                self.left = True

    def terrain(self, before):
        """웅덩이는 느리게, 막는 것은 돌아가게, 상자는 부딪히면 부서지게."""
        hero = self.hero
        far_x, far_y = max(500, self.view_w / 2 + 60), max(320, self.view_h / 2 + 90)
        for body, x, y in before:
            if abs(body.x - hero.x) > far_x or abs(body.y - hero.y) > far_y:
                continue
            if self.field.in_puddle(body.x, body.y):
                body.x = x + (body.x - x) * field_things.PUDDLE_SLOW
                body.y = y + (body.y - y) * field_things.PUDDLE_SLOW
            if body is hero:
                for t in self.field.near(hero.x, hero.y, 24, 18):
                    if t.kind == "crate":
                        self.break_thing(t)
                    elif t.kind == "cache":
                        self.open_cache(t)
            self.field.push_out(body, getattr(body, "bulk", 1.0),
                                goal=None if body is hero else (hero.x, hero.y),
                                was=(x, y) if body is hero else None)

    def break_thing(self, t):
        if t.gone:
            return
        t.gone = True
        if t.kind == "crate":
            self.sounds.play("pickup", 0.9)
            self.sounds.play("slash_hit", 0.5, at=(t.x, t.y))
            self.effects.append(Spark(t.x, t.y + 8, big=True))
            zone = self.field.zone_name(t.x, t.y)
            rich = CAMP_BONUS if zone is not None and zone[1] == "camp" else 1
            if self.growth is not None:
                for _ in range(CRATE_GEMS * rich):
                    self.growth.drop(t)
            if random.random() < CRATE_HEAL * rich:
                self.heals.append([t.x, t.y, 0.0])
            return
        pump = t.kind == "pump"                          # 주유기는 더 크게 터진다 (화면은 안 흔든다)
        radius = PUMP_R if pump else BARREL_R
        self.explode(t.x, t.y, radius, 4.0 if pump else 3.0, shake=not pump)
        if pump:
            self.juice.burst(t.x, t.y + 16, 34, ((255, 214, 110), (255, 120, 30), (60, 54, 50)), 300, 1.8)
            self.scorches.append((t.x, t.y))
            del self.scorches[:-12]
        hero = self.hero
        if hypot(hero.x - t.x, hero.y - t.y) < radius * (0.5 if pump else 0.7):
            zombie_attacks.hurt_hero(self, BARREL_HURT, t, "폭발에 휘말렸다", lethal=False)
        for other in list(self.field.near(t.x, t.y, radius, radius)):
            if other.breakable:
                self.break_thing(other)                  # 이어서 터진다

    def open_cache(self, t):
        """장소의 보상 상자: 결정이 쏟아지고 체력이 조금 찬다."""
        t.gone = True
        self.events.caches += 1
        self.events.fountain(self, t.x, t.y, CACHE_GEMS)
        got = self.heal(CACHE_HEAL)
        self.sounds.play("pickup", 1.0)
        self.sounds.play("evolve", 0.6)
        self.juice.rings.append([t.x, t.y + 10, 0.0, 80, (255, 214, 90), 0.45])
        self.juice.burst(t.x, t.y + 16, 28, ((255, 214, 90), (255, 244, 214)), 220, 1.3)
        self.big_news(f"보물 상자! {got}")

    def explode(self, x, y, radius, share, shake=False):
        self.blasts.append([x, y, 0.0, radius])
        self.juice.explosion(self, x, y, radius, shake)
        for z in list(self.zombies):
            if z.alive and hypot(z.x - x, z.y - y) < radius:
                self.damage(z, share, x, y)

    def field_walls(self, left, bottom, right, top):
        """침을 막는 큰 것들 (건물·차·벽)의 상자."""
        cx, cy = (left + right) / 2, (bottom + top) / 2
        out = []
        for t in self.field.near(cx, cy, (right - left) / 2 + 170, (top - bottom) / 2 + 90):
            if t.kind == "solid" and t.radius and t.radius[0] >= 20:
                hw, hh = t.radius
                out.append((t.x - hw, t.y - hh, t.x + hw, t.y + hh))
        return out

    def shot_car(self, ox, oy, ux, uy, reach):
        """총알이 지나는 길의 차: 여러 번 맞으면 불붙는다."""
        for t in self.field.near(self.hero.x, self.hero.y, 420, 260):
            if not is_car(t) or any(b[0] is t for b in self.burning):
                continue
            dx, dy = t.x - ox, t.y + 8 - oy
            along = dx * ux + dy * uy
            if 0 < along <= reach + 30 and abs(dx * uy - dy * ux) <= 18:
                self.car_hits[id(t)] = n = self.car_hits.get(id(t), 0) + 1
                self.effects.append(Spark(t.x - ux * 14 + random.uniform(-8, 8), t.y + 10, big=n % 3 == 0))
                if n >= CAR_HITS:
                    self.burning.append([t, CAR_BURN])
                    self.sounds.play("boom", 0.3, at=(t.x, t.y))
                return

    def update_cars(self, dt):
        for b in self.burning:
            b[1] -= dt
        done = [b[0] for b in self.burning if b[1] <= 0]
        self.burning = [b for b in self.burning if b[1] > 0]
        for t in done:
            t.art = "wreck_1"                             # 타 버린 뼈대만 남는다
            self.explode(t.x, t.y + 6, CAR_R, 7.0, shake=True)
            self.juice.burst(t.x, t.y + 16, 40, ((255, 214, 110), (255, 120, 30), (60, 54, 50)), 320, 2.0)
            self.scorches.append((t.x, t.y))
            del self.scorches[:-12]
            hero = self.hero
            if hypot(hero.x - t.x, hero.y - t.y) < CAR_R * 0.65:
                zombie_attacks.hurt_hero(self, CAR_HURT, t, "차 폭발에 휘말렸다", lethal=False)
            for other in list(self.field.near(t.x, t.y, CAR_R, CAR_R)):
                if other.breakable:
                    self.break_thing(other)

    def draw_burning(self, cx, cy):
        now = self.clock
        for t, left in self.burning:
            x, y = t.x - cx, t.y - cy
            for i, (dx, dy) in enumerate(((-18, 8), (2, 20), (18, 6))):
                self.field.draw_fire(x + dx, y + dy, now + i * 1.7)
            for i in range(6):                                # 검은 연기
                f = (now * 0.9 + i / 6) % 1
                r = 4 + 12 * f
                sx = x + sin(i * 2.3 + now) * 10 * f
                pico2d.draw_rectangle(sx - r, y + 28 + 70 * f - r * 0.7, sx + r, y + 28 + 70 * f + r * 0.7,
                                      36, 32, 30, round(150 * (1 - f)), filled=True)
            if left < 0.6 and int(left * 14) % 2:             # 터지기 직전에 번쩍
                pico2d.draw_rectangle(x - 30, y - 6, x + 30, y + 30, 255, 220, 120, 90, filled=True)

    def merge_gems(self):
        """가까이 흩어진 경험치 결정은 하나로 합친다 (값은 그대로)."""
        if self.growth is None:
            return
        cells, gone = {}, False
        for c in self.growth.crystals:
            key = (int(c.x // GEM_MERGE), int(c.y // GEM_MERGE))
            keep = cells.get(key)
            if keep is None:
                cells[key] = c
            elif c.age > 0.25:
                keep.value = getattr(keep, "value", 1) + getattr(c, "value", 1)
                keep.pull = max(keep.pull, c.pull)
                c.taken, gone = True, True
        if gone:
            self.growth.crystals = [c for c in self.growth.crystals if not c.taken]

    def shot_things(self, struck):
        """총알이 지나는 길에 상자·폭발통이 있으면 맞는다."""
        ox, oy = self.pistol_look.firing_muzzle(self.hero)
        if self.aim[0] is None:
            return
        ax, ay = self.mouse_world(*self.aim)
        d = hypot(ax - ox, ay - oy) or 1
        ux, uy = (ax - ox) / d, (ay - oy) / d
        reach = (hypot(struck.x - ox, struck.y - oy) if struck is not None else d + 40)
        self.shot_car(ox, oy, ux, uy, reach)
        for t in list(self.field.near(self.hero.x, self.hero.y, 420, 260)):
            if not t.breakable:
                continue
            dx, dy = t.x - ox, t.y + 10 - oy
            along = dx * ux + dy * uy
            if 0 < along <= reach and abs(dx * uy - dy * ux) <= 14:
                self.break_thing(t)
                return

    def apart(self):
        """좀비끼리 한 점에 겹치지 않게 밀어낸다(공간 격자). 큰 놈(보스·브루트)은 거의 안 밀리고 졸개가 비켜난다."""
        cells = {}
        alive = [z for z in self.zombies if z.alive]
        wide = any(getattr(z, "bulk", 1.0) > 1.4 for z in alive)   # 큰 놈이 있으면 이웃을 넓게 훑는다
        reach = (-2, -1, 0, 1, 2) if wide else (-1, 0, 1)
        for z in alive:
            zb = getattr(z, "bulk", 1.0)
            cx, cy = int(z.x // APART), int(z.y // APART)
            for i in [cx + k for k in reach]:
                for j in [cy + k for k in reach]:
                    for o in cells.get((i, j), ()):
                        dx, dy = z.x - o.x, (z.y - o.y) * APART_Y
                        ob = getattr(o, "bulk", 1.0)
                        need = APART * (zb + ob) / 2 * (1.0 if max(zb, ob) < 2 else 1.1)
                        if abs(dx) < need and abs(dy) < need:
                            d = hypot(dx, dy)
                            if d < need:
                                if d < 0.1:
                                    dx, dy, d = random.uniform(-1, 1), random.uniform(-1, 1), 1.0
                                push = min(need - d, APART_STEP) * APART_PUSH
                                mz = 0.03 if zb > 2 else (0.2 if zb > 1.2 else 1.0)
                                mo = 0.03 if ob > 2 else (0.2 if ob > 1.2 else 1.0)
                                if mz < 0.1:
                                    mo = 1.6
                                elif mo < 0.1:
                                    mz = 1.6
                                ux, uy = dx / d * push, dy / d * push / APART_Y
                                z.x += ux * mz; z.y += uy * mz
                                o.x -= ux * mo; o.y -= uy * mo
            cells.setdefault((cx, cy), []).append(z)

    def ring_cap(self, dt):
        """주인공 둘레 CROWD_R 안에는 CROWD_MAX마리까지만 겹쳐 선다. 나머지는 바깥 링에서 기다린다."""
        hx, hy = self.hero.x, self.hero.y
        near = []
        for z in self.zombies:
            if not z.alive or getattr(z, "kind", "") in ("boss", "spitter") or getattr(z, "atk", None) is not None:
                continue
            d = hypot(z.x - hx, z.y - hy)
            if d < CROWD_R:
                near.append((d, z))
        if len(near) <= CROWD_MAX:
            return
        near.sort(key=lambda p: p[0])
        for d, z in near[CROWD_MAX:]:
            dx, dy = (z.x - hx, z.y - hy) if d > 1 else (1.0, 0.0)
            d = d if d > 1 else 1.0
            step = min(CROWD_R + 4 - d, 240 * dt)
            z.x += dx / d * step
            z.y += dy / d * step

    def clear_boss(self, dt):
        """보스 둘레의 졸개는 바깥으로 밀려난다 (보스가 무리에 묻히지 않게)."""
        boss = self.spawner.boss
        if boss is None or not boss.alive:
            return
        for z in self.zombies:
            if z is boss or not z.alive:
                continue
            dx, dy = z.x - boss.x, (z.y - boss.y) * APART_Y
            d = hypot(dx, dy)
            if d < BOSS_CLEAR_R:
                if d < 1:
                    dx, dy, d = 1.0, 0.0, 1.0
                step = min(BOSS_CLEAR_R - d, 220 * dt)
                z.x += dx / d * step
                z.y += dy / d * step / APART_Y

    def hold_line(self, before):
        """화면 안 좀비가 ON_SCREEN_CAP을 넘으면 새로 들어오려던 놈은 화면 가장자리 밖에서 기다린다."""
        cam_x, cam_y = self.cam
        x0, x1 = cam_x - 26, cam_x + self.view_w + 26
        y0, y1 = cam_y - 72, cam_y + self.view_h + 26

        def inside(x, y):
            return x0 < x < x1 and y0 < y < y1
        inside_now = sum(1 for z in self.zombies if z.alive and inside(z.x, z.y))
        if inside_now <= ON_SCREEN_CAP:
            return
        for body, x, y in before:
            if (body is self.hero or not body.alive or getattr(body, "kind", "") in ("boss", "spitter")
                    or getattr(body, "ranged", False) or getattr(body, "atk", None) is not None):
                continue
            if inside_now > ON_SCREEN_CAP and inside(body.x, body.y) and not inside(x, y):
                body.x, body.y = x, y
                inside_now -= 1
                body.held = True
    def heal(self, amount):
        """회복 보상: 체력이 가득이면 남는 만큼 경험치가 된다. 알림에 쓸 글자를 돌려준다."""
        if HEARTS:                                      # 반 칸 단위
            half = zombie_attacks.HALF
            want = max(1, zombie_attacks.halves_of(amount))
            have = zombie_attacks.halves_of(self.hero.hp)
            got = max(0, min(want, zombie_attacks.HEARTS_MAX * 2 - have))
            self.hero.hp = (have + got) * half
            amount, used = want * half, got * half
            label = f"{zombie_attacks.text(got)} 회복"
        else:
            used = max(0.0, min(amount, 100.0 - self.hero.hp))
            self.hero.hp += used
            label = f"체력 +{used:.0f}"
        spare = 1 - used / amount
        if spare > 0.05 and self.growth is not None:
            self.growth.xp += self.growth.need() * (0.12 if HEARTS else 0.3) * spare * amount / 30      # 회복약이 흔해진 만큼 덜
        return label if used >= amount * 0.5 else "경험치 보너스!"

    def update_pickups(self, dt):
        hero = self.hero
        for h in self.heals:
            h[2] += dt
            dx, dy = hero.x - h[0], hero.y - h[1]
            d = hypot(dx, dy)
            if d < 85:
                h[0] += dx / (d or 1) * 220 * dt
                h[1] += dy / (d or 1) * 220 * dt
            if d < 14 and not hero.dead:
                got = self.heal(HEAL_AMOUNT)
                if not got.startswith("경험치"):               # 가득 찼을 때의 "경험치 보너스!"는 알리지 않는다
                    self.big_news(got, colour=(150, 240, 160), idle=True)
                self.sounds.play("pickup", 0.8)
                h[2] = 999
        self.heals = [h for h in self.heals if h[2] < 25]

    def update_grenade(self, dt):
        for b in self.blasts:
            b[2] += dt
        self.blasts = [b for b in self.blasts if b[2] < 0.35]
        level = self.growth.taken.get("grenade", 0) if self.growth else 0
        if not level or self.hero.dead:
            return
        self.grenade_in -= dt
        if self.grenade_in > 0:
            return
        near = [z for z in self.zombies if z.alive and hypot(z.x - self.hero.x, z.y - self.hero.y) < 300]
        if not near:
            return
        self.grenade_in = GRENADE_EVERY[level - 1]
        # 가장 몰려 있는 놈의 자리
        best = max(near, key=lambda z: sum(hypot(o.x - z.x, o.y - z.y) < GRENADE_R for o in near))
        self.explode(best.x, best.y, GRENADE_R, 1.0)

    def damage(self, z, share, from_x, from_y):
        """총알이 아닌 피해(수류탄·갈래 사격): share = 보통 좀비 체력의 몇 배."""
        power = 1 + 0.25 * self.growth.taken.get("power", 0) if self.growth else 1.0
        soft = getattr(z, "soft", 1.0)
        dealt = z.full_health * share * soft / 1.5 * power
        zx, zy = z.x, z.y + CHEST
        if not z.hurt(from_x, from_y, dealt, "torso", 55, False, shot=True):
            self.effects.append(Blood(zx, zy - 6, atan2(zy - from_y, zx - from_x), 6, infected=True, owner=z))
            return
        z.kill(zx - from_x, zy - from_y)
        self.kills += 1
        self.kill_times.append(self.clock)
        self.effects.append(Blood(zx, zy - 6, atan2(zy - from_y, zx - from_x), 14, infected=True, owner=z))
        self.on_kill(z, True, zx, zy, from_x, from_y)
        if self.growth is not None:
            self.growth.drop(z)

    def on_kill(self, z, shot, zx, zy, sx, sy):
        super().on_kill(z, shot, zx, zy, sx, sy)
        self.powers.killed(self, z)
        self.specials.killed(self, z)
        s = getattr(z, "bulk", 1.0)
        self.juice.kill(self, z.x, z.y + 22 * getattr(z, "scale", 1.0), s, getattr(z, "kind", ""),
                        getattr(z, "heavy", False))
        if shot:
            self.juice.confirm(self, zx, zy, s)
        if self.growth is not None:                      # 큰 놈은 결정을 쏟는다 (하나는 기본으로 떨어진다)
            for _ in range(getattr(z, "gems", 1) - 1):
                self.growth.drop(z)
        if random.random() < (BRUTE_HEAL if getattr(z, "kind", "") == "brute" else HEAL_CHANCE):
            self.heals.append([z.x, z.y, 0.0])

    def fire(self, slash, shot):
        ox, oy = self.pistol_look.firing_muzzle(self.hero)
        self.shot_power = self.skills.power(self)       # 조준하면 세고, 자동은 약하다
        flying = len(self.bullets)
        struck = super().fire(slash, shot)
        if self.juice.might >= 2:                       # 산탄·관통선·폭발탄은 제 모양만 보인다
            del self.bullets[flying:]
        boss = self.spawner.boss
        if (boss is not None and boss.alive and not self.holding and struck is not boss
                and abs(boss.x - self.hero.x) < self.view_w / 2 and abs(boss.y - self.hero.y) < self.view_h / 2):
            bx, by = boss.x, boss.y + CHEST * boss.scale
            self.juice.tracers.append([ox, oy, bx, by, 0.0])
            self.juice.impact(bx + random.uniform(-16, 16), by + random.uniform(-20, 20), 1.4)
            boss.flash = 0.09
            self.damage(boss, BOSS_THROUGH * (1.0 if self.boss_focus() else BOSS_LATE), ox, oy)
        if self.aim[0] is not None:
            ax, ay = ((struck.x, struck.y + CHEST * getattr(struck, "scale", 1.0)) if struck is not None
                      else self.mouse_world(*self.aim))
            self.juice.shot(self, ox, oy, ax, ay)
            if struck is not None:
                angle = atan2(ay - oy, ax - ox)
                self.juice.hit(ax, ay, angle)
                self.juice.impact(ax, ay)
                self.sounds.play("hit_flesh", 0.5, at=(ax, ay))
                if struck.alive:                         # 하얗게 번쩍이며 뒤로 밀린다
                    struck.flash = 0.13
                    k = KNOCK * (0.2 if getattr(struck, "heavy", False) else 1.0)
                    if getattr(struck, "atk", None) is not None:
                        k *= 0.2                             # 때리려는 놈은 버틴다
                    struck.x += cos(angle) * k
                    struck.y += sin(angle) * k
                self.powers.shot(self, struck, ox, oy)
                self.arsenal.on_shot(self, struck, ox, oy)
                if self.holding:
                    self.skills.aimed_shot(self, struck, ox, oy)
        self.shot_things(struck)
        if self.aim[0] is not None:
            self.evolved_shot(struck, ox, oy, ax, ay)
        extra = self.growth.taken.get("split", 0) if self.growth else 0
        if extra and struck is not None:
            hero = self.hero
            ox, oy = self.pistol_look.firing_muzzle(hero)
            others = sorted((z for z in self.zombies if z.alive and z is not struck
                             and hypot(z.x - struck.x, z.y - struck.y) < 120),
                            key=lambda z: hypot(z.x - struck.x, z.y - struck.y))[:extra]
            for z in others:
                dx, dy = z.x - ox, z.y + CHEST - oy
                d = hypot(dx, dy) or 1
                self.bullets.append(Bullet(ox, oy, dx / d, dy / d, d, None))
                self.damage(z, 0.5, ox, oy)
        return struck

    # ---- 그리기 ----
    def draw_plain_ground(self, cx, cy):
        if getattr(self, "field", None) is None:
            return
        self.field.draw_ground(cx, cy, self.view_w, self.view_h)
        self.field.draw_flat(cx, cy, self.view_w, self.view_h)

    def draw_area_edges(self, cx, cy):
        pass

    def card_wave(self):
        """강화를 고른 순간: 둥근 충격파가 퍼지고 가까운 좀비가 밀려난다 (피해는 없다)."""
        hx, hy = self.hero.x, self.hero.y
        for radius, life in ((WAVE_R, 0.45), (WAVE_R * 0.65, 0.32)):
            self.juice.rings.append([hx, hy + 20, 0.0, radius, (150, 225, 255), life])
        for z in self.zombies:
            if z.alive and getattr(z, "kind", "") != "boss" and hypot(z.x - hx, z.y - hy) < WAVE_R:
                z.reel(hx, hy, WAVE_PUSH, "stagger", 0.35)

    def draw_lights(self, cx, cy):
        """가로등·모닥불 아래의 따뜻한 빛 웅덩이."""
        tex = self.glow_img.texture
        sdl2.SDL_SetTextureBlendMode(tex, sdl2.SDL_BLENDMODE_ADD)
        flick = 1 + 0.04 * sin(self.clock * 13)
        for t in self.field.near(cx + self.view_w / 2, cy + self.view_h / 2,
                                 self.view_w / 2 + 130, self.view_h / 2 + 100):
            if t.kind == "fire":
                self.glow_img.opacify(0.34)
                self.glow_img.draw(t.x - cx, t.y - cy, 260 * flick, 170 * flick)
            elif t.art in ("lamp", "lamp2"):
                self.glow_img.opacify(0.26)
                self.glow_img.draw(t.x - cx, t.y - t.foot - cy + 4, 200, 120)
        self.glow_img.opacify(1.0)
        sdl2.SDL_SetTextureBlendMode(tex, sdl2.SDL_BLENDMODE_BLEND)

    def draw_shadows(self, cx, cy):
        """산 좀비의 발밑 그림자: 바닥·시체와 떨어져 보이게."""
        batch = {}                                          # 색 -> 네모들 (한 번에 그려야 많아도 안 느리다)
        for z in self.zombies:
            if not z.alive:
                continue
            x, y = z.x - cx, z.y - cy
            if not (-40 < x < self.view_w + 40 and -40 < y < self.view_h + 40):
                continue
            s = getattr(z, "scale", 1.0)
            boss = getattr(z, "kind", "") == "boss"
            colour = (120, 10, 6, 150) if boss else (8, 10, 8, 125)
            k = 1.9 if boss else 1.0
            if boss:                                        # 붉게 일렁이는 발밑: 멀리서도 위압적
                beat = 0.5 + 0.5 * sin(self.clock * 5)
                for r, a in ((46, 40), (36, 55), (26, 75)):
                    r *= s * (0.92 + 0.12 * beat)
                    for dy, wide in ((-0.7, 0.55), (-0.35, 0.9), (0.0, 1.0), (0.35, 0.9), (0.7, 0.55)):
                        pico2d.draw_rectangle(x - r * wide, y + r * 0.4 * (dy - 0.18), x + r * wide,
                                              y + r * 0.4 * (dy + 0.18), 230, 30, 16, a, filled=True)
            for w, hh in ((13, 3.2), (9, 5.5), (4.5, 7)):
                batch.setdefault((*colour[:3], colour[3] // 2), []).append(
                    (x - w * s * k, y - hh * s * k * 0.8, x + w * s * k, y + hh * s * k * 0.8))
            mark = KIND_RING.get(getattr(z, "kind", ""))
            if getattr(z, "elite", False):
                mark = (255, 212, 60)
            if mark:
                for i in range(20):
                    a = i / 20 * 2 * pi
                    rx, ry = x + cos(a) * 19 * s, y + sin(a) * 7 * s
                    batch.setdefault((*mark, 235), []).append((rx - 2, ry - 1.2, rx + 2, ry + 1.2))
        for colour, boxes in batch.items():
            fast_rects.fill(boxes, *colour)

    BOSS_CRACK = 0.8            # s: 보스가 나올 때 바닥이 갈라지고 붉은 원이 퍼지는 시간 (흔들림 아님)

    def draw_boss_crack(self, cx, cy):
        boss = self.spawner.boss
        at = getattr(self.spawner, "boss_at", None)
        if boss is None or at is None:
            return
        age = self.clock - self.spawner.boss_born
        if not 0 <= age < self.BOSS_CRACK:
            return
        k = age / self.BOSS_CRACK
        x, y = at[0] - cx, at[1] - cy
        fade = 1.0 - k * k
        for i, r in enumerate((150, 105, 60)):
            grown = r * min(1.0, k * 1.6 + 0.2 - i * 0.1)
            map_events.ring(x, y, grown, (255, 52 + 40 * i, 34), round(235 * fade), 28, 3.2 - i * 0.6)
        rng = random.Random(7)
        for n in range(9):                                 # 갈라진 금: 중심에서 바깥으로 꺾이며 자란다
            a, reach = n / 9 * 2 * pi + rng.uniform(-0.2, 0.2), rng.uniform(70, 125) * min(1.0, k * 2.2)
            px_, py_ = x, y
            steps = int(reach // 8)
            for s in range(steps):
                a += rng.uniform(-0.45, 0.45)
                px_ += cos(a) * 8
                py_ += sin(a) * 8 * 0.5
                w = 2.6 - 1.6 * s / max(1, steps)
                pico2d.draw_rectangle(px_ - w, py_ - w * 0.6, px_ + w, py_ + w * 0.6, 22, 6, 4, round(230 * fade), filled=True)
                pico2d.draw_rectangle(px_ - w * 0.4, py_ - w * 0.25, px_ + w * 0.4, py_ + w * 0.25, 255, 90, 50,
                                      round(200 * fade), filled=True)

    def draw_world(self, cx, cy):
        u = 1 / DOT
        if not self.hero.dead:                          # 발밑의 밝은 발판: 내가 어디 있는지
            img = self.hero_disc
            img.opacify(0.5)
            img.draw(self.hero.x - cx, self.hero.y - cy + 2, img.w * u * HERO_SCALE, img.h * u * HERO_SCALE)
            img.opacify(1.0)
        for x, y, age in self.heals:                    # 회복약: 흰 상자에 빨간 십자
            if age > 20 and int(age * 8) % 2:
                continue
            x, y = x - cx, y - cy + (u if int(age * 4) % 2 else 0)
            pico2d.draw_rectangle(x - 5 * u, y - 1 * u, x + 5 * u, y + 8 * u, 30, 24, 22, filled=True)
            pico2d.draw_rectangle(x - 4 * u, y, x + 4 * u, y + 7 * u, 232, 228, 214, filled=True)
            pico2d.draw_rectangle(x - 1 * u, y + 1 * u, x + 1 * u, y + 6 * u, 200, 48, 40, filled=True)
            pico2d.draw_rectangle(x - 3 * u, y + 3 * u, x + 3 * u, y + 4 * u, 200, 48, 40, filled=True)
        self.draw_lights(cx, cy)
        self.juice.draw_ground(cx, cy)                  # 탄피·살점
        self.draw_shadows(cx, cy)
        self.draw_boss_crack(cx, cy)
        fighting = self.won_in is None                 # 탈출 장면에는 무기 효과를 치운다
        if fighting:
            self.arsenal.draw_ground(self, cx, cy)
            self.specials.draw_ground(self, cx, cy)
            zombie_attacks.draw_ground(self, cx, cy)
        self.events.draw_ground(self, cx, cy)
        if fighting:
            self.missions.draw_ground(self, cx, cy)
        self.standing = self.field.standing(cx + self.view_w / 2, cy + self.view_h / 2,
                                            self.view_w / 2 + 60, self.view_h / 2 + 90)
        self.standing += self.events.standing()
        self.hero_edge = self.hero_again = None
        self.draw_cam = (cx, cy)
        HordeZombie.dim_from = (self.hero.x, self.hero.y)
        super().draw_world(cx, cy)
        boss = self.spawner.boss
        if boss is not None and boss.alive:             # 보스는 잡몹에 묻히지 않게 맨 위 층에서 (외곽선 포함)
            boss.draw_top(cx, cy)
        self.draw_burning(cx, cy)
        if fighting:
            self.powers.draw(self, cx, cy)
            self.specials.draw(self, cx, cy)
            self.arsenal.draw(self, cx, cy)
        self.skills.draw_world(self, cx, cy)
        self.events.draw_air(self, cx, cy)
        if fighting:
            self.missions.draw_air(self, cx, cy)
        self.juice.draw(cx, cy)
        if self.holding and not self.hero.dead and fighting:      # 조준 중: 발밑의 주황 고리 (느려진 표시)
            x, y = self.hero.x - cx, self.hero.y - cy + 2
            map_events.ring(x, y, 27, (20, 12, 8), 200, 28, 2.6)
            map_events.ring(x, y, 27, (255, 138, 60), 255, 28, 1.5)
            for dx, dy in ((-36, 0), (36, 0), (0, -17), (0, 17)):
                w, h = (5, 1.6) if dx else (1.6, 4)
                pico2d.draw_rectangle(x + dx - w, y + dy - h, x + dx + w, y + dy + h, 255, 170, 90, 255, filled=True)
        self.draw_blasts(cx, cy)
        if fighting:
            zombie_attacks.draw(self, cx, cy)            # "!"와 할퀸 자국 (주인공 곁에서는 비치게)
        if self.won_in is None:
            self.draw_hero_on_top(cx, cy)                # 모든 효과 위에: 내가 어디 있는지 늘 보인다
        if fighting:
            self.draw_laser(cx, cy)
            self.juice.draw_muzzle(cx, cy)
        else:
            rescue.draw(self, cx, cy, 1 - max(0.0, self.won_in) / VICTORY_WAIT)
            self.draw_hero_on_top(cx, cy, ring=False)           # 헬기(썰매·구조줄) 위에: 주인공이 가려지지 않게

    def draw_blasts(self, cx, cy):
        """폭발: 퍼지는 주황 원. 한꺼번에 BLASTS_SHOWN개까지, 주인공 곁에서는 비치게."""
        for x, y, age, radius in self.blasts[-BLASTS_SHOWN:]:
            r = radius * min(1.0, age / 0.2)
            a = round(200 * (1 - age / 0.35))
            if hypot(x - self.hero.x, y - self.hero.y) < radius + juice.CLEAR_R:
                a = a * 2 // 5
            for k in range(0, int(r * 0.6), 5):
                w = (r * r - (k / 0.6) ** 2) ** 0.5 if r * r > (k / 0.6) ** 2 else 0
                for dy in (k, -k):
                    pico2d.draw_rectangle(x - cx - w, y - cy + dy - 2, x - cx + w, y - cy + dy + 2,
                                          255, 150 + k % 60, 50, a // 5, filled=True)

    def hero_dust(self, cx, cy):
        """움직이는 동안 이동 반대 방향으로 흩어지는 작은 먼지 점 (흔들림 없음)."""
        hero = self.hero
        now = self.clock
        puffs = self.__dict__.setdefault("dust_puffs", [])
        last = self.__dict__.get("dust_at", (hero.x, hero.y, now))
        moved = hypot(hero.x - last[0], hero.y - last[1])
        if moved > 7 and now - last[2] > 0.05:
            ang = atan2(hero.y - last[1], hero.x - last[0]) + pi
            puffs.append((hero.x, hero.y - 6, ang, now))
            self.dust_at = (hero.x, hero.y, now)
        elif now - last[2] > 0.5:
            self.dust_at = (hero.x, hero.y, now)
        puffs[:] = [q for q in puffs if now - q[3] < 0.45][-14:]
        for x, y, ang, t0 in puffs:
            k = (now - t0) / 0.45
            r = 1.4 + 2.6 * k
            qx, qy = x - cx + cos(ang) * 14 * k, y - cy + sin(ang) * 8 * k + 5 * k
            pico2d.draw_rectangle(qx - r, qy - r * 0.7, qx + r, qy + r * 0.7, 200, 184, 150, round(110 * (1 - k)), filled=True)

    def draw_hero_on_top(self, cx, cy, ring=True):
        """발밑 고리 → 테두리 → 주인공. 좀비·폭발·표시보다 나중에 그린다."""
        if self.hero.dead:
            return
        if ring:
            x, y = self.hero.x - cx, self.hero.y - cy + 2
            for k, (rx, al) in enumerate(((42, 14), (31, 16), (21, 18))):       # 뒤에 은은한 밝은 발광 (알파 낮게)
                rescue.disc(x, y + 20, rx, rx * 0.95, (255, 244, 200), al)
            self.hero_dust(cx, cy)
            crowd = sum(1 for z in self.zombies if z.alive and abs(z.x - self.hero.x) < 90 and abs(z.y - self.hero.y) < 90)
            if crowd >= 5:                              # 덩어리 속: 어두운 받침 위에 주인공이 또렷하게
                rescue.disc(x, y + 20, 26, 22, (6, 4, 4), min(110, 40 + crowd * 8))
            map_events.ring(x, y, 27, (10, 6, 4), 235, 28, 3.8)
            map_events.ring(x, y, 27, (90, 238, 255), 255, 28, 2.3)
        if self.hero_edge is not None:                  # 어두운 외곽선 + 밝은 테두리
            img, flip, x, y, size = self.hero_edge
            with enlarged():
                img.composite_draw(0, flip, x, y, size, size)
        if self.hero_again is not None:
            draw, args, kwargs = self.hero_again
            draw(*args, **{**kwargs, "alpha": 0.3 if self.blinking() else HERO_OVER})
            self.glow_hero()

    def laser_point(self):
        """골목의 '레이저 조준기' 부품은 벌판에 없다 (벌판의 조준선은 draw_laser). 골목 벽을 넓게 훑는
        계산이라 불리면 한 프레임에 20ms를 넘게 쓴다."""
        return None

    def laser_ends(self):
        """(총구, 겨누는 곳, 겨눈 좀비 또는 None) 또는 None. 자동 조준은 대상까지, 직접 조준은 마우스까지."""
        hero = self.hero
        if hero.dead or self.left or self.aim[0] is None:
            return None
        if self.holding:
            target, end = None, self.mouse_world(*self.aim)
        else:
            target = self.auto_target
            if target is None or not target.alive:
                return None
            end = (target.x, target.y + CHEST * getattr(target, "scale", 1.0))
        return self.pistol_look.muzzle(hero, None), end, target

    def draw_laser(self, cx, cy):
        """빨간 레이저 조준선: 총구에서 짧게. 자동 조준은 더 짧고 연하게, 직접 조준은 진하고 끝에 점. 자동 대상에는 네 귀퉁이 표시."""
        ends = self.laser_ends()
        if ends is None:
            return
        (x0, y0), (x1, y1), target = ends
        u = 1 / DOT
        length = hypot(x1 - x0, y1 - y0)
        shown = min(1.0, LASER_MAX / (length or 1))
        steps = int(length * shown / u)
        manual = target is None
        if not manual:                                   # 자동: 더 짧고 아주 연하게
            shown *= 0.6
            steps = int(length * shown / u)
        for i in range(2, steps):
            f = i / steps
            x, y = x0 + (x1 - x0) * shown * f - cx, y0 + (y1 - y0) * shown * f - cy
            alpha = round((165 if manual else 80) * (1 - 0.7 * f))
            pico2d.draw_rectangle(x, y - 0.5 * u, x + u - 0.01, y + 0.9 * u, 255, 52, 40, alpha, filled=True)
        x, y = x1 - cx, y1 - cy
        if manual:
            pico2d.draw_rectangle(x - u, y - u, x + u, y + u, 255, 210, 190, 255, filled=True)
        if target is None:
            return
        s = getattr(target, "scale", 1.0)
        pulse = 1 + 0.12 * sin(self.clock * 12)
        w, h = 15 * s * pulse, 28 * s * pulse
        tx, ty = target.x - cx, target.y - cy + 24 * s
        for dx in (-1, 1):
            for dy in (-1, 1):
                px_, py_ = tx + dx * w, ty + dy * h
                pico2d.draw_rectangle(min(px_, px_ - dx * 7 * u), py_ - u, max(px_, px_ - dx * 7 * u), py_ + u,
                                      255, 60, 44, 180, filled=True)
                pico2d.draw_rectangle(px_ - u, min(py_, py_ - dy * 7 * u), px_ + u, max(py_, py_ - dy * 7 * u),
                                      255, 60, 44, 180, filled=True)

    def clear_corpses(self, dt):
        """시체는 잠깐 남았다가 치운다: 쌓이면 산 놈과 주울 것이 안 보인다 (핏자국은 남는다)."""
        for z in self.zombies:
            if not z.alive:
                z.rot = getattr(z, "rot", 0.0) + dt
        self.zombies[:] = [z for z in self.zombies if z.alive or z.rot < CORPSE_STAY]

    def update_numbers(self, dt):
        """맞을 때마다 그 피해가 숫자로 튄다. 머리·큰 피해는 크고 노랗게. 같은 놈은 좌우로 흩는다."""
        for n in self.numbers:
            n[4] += dt
            n[7] += dt                          # 처음 뜬 뒤 흐른 시간 (합쳐도 안 되돌린다)
        self.numbers = [n for n in self.numbers if n[4] < NUMBER_LIFE]
        for z in self.zombies:
            seen = getattr(z, "seen_hp", z.full_health)
            if z.health >= seen - 1e-6:
                continue
            points = max(1, round((seen - z.health) / getattr(z, "soft", 1.0) * 30 / z.full_health))
            z.seen_hp = z.health
            head = getattr(z, "last_part", "") == "head"
            if not getattr(z, "heavy", False) and not (head and points >= NUMBER_BIG):
                continue                                    # 보통 좀비는 쓰러지는 것이 곧 표시
            points += getattr(z, "unshown", 0)
            z.unshown = 0 if points >= NUMBER_LEAST else points
            if points < NUMBER_LEAST:
                continue
            big = points >= NUMBER_BIG or head
            z.hits_shown = getattr(z, "hits_shown", 0) + 1
            side = (-1, 1)[z.hits_shown % 2] * (5 + 4 * (z.hits_shown % 3))
            nx, ny = z.x + side, z.y + 48 * getattr(z, "scale", 1.0)
            near = next((n for n in self.numbers if n[7] < NUMBER_MERGE_AGE
                         and (n[6] is z or abs(n[0] - nx) < NUMBER_MERGE and abs(n[1] - ny) < NUMBER_MERGE)), None)
            if near is not None:
                total = min(999, int(near[2]) + points)
                near[2], near[3], near[4] = str(total), near[3] or big or total >= NUMBER_BIG * 2, 0.05
                continue
            self.numbers.append([nx, ny, str(min(points, 999)), big, 0.0, side, z, 0.0])
        del self.numbers[:-NUMBER_MAX]

    def on_screen(self, x, y):
        """월드 자리 -> 픽셀 캔버스(640x360) 자리."""
        k = self.zoom * DOT
        return round((x - self.cam[0]) * k / px.K), round((HEIGHT - (y - self.cam[1]) * k) / px.K)

    def draw_screen(self):
        haze.draw(self)                      # 먼 곳은 흐리고 어둡게 (글자·HUD보다 먼저)
        self.juice.draw_screen()
        if self.growth is not None and self.growth.paused:
            self.message = ""                # 카드 화면 뒤에 "레벨 N!" 글자가 남지 않게
        calm = not (getattr(self, "menu_open", False) or self.left or self.hero.dead
                    or (self.growth and self.growth.paused))
        if calm:
            if self.hurt_flash > 0 and self.won_in is None:      # 맞은 순간: 화면 가장자리만 약하게 붉게 (한 번, 흔들림 없이)
                k = min(1.0, self.hurt_flash / HURT_FLASH)
                for i in range(6):
                    a = round(78 * k * (1 - i / 6))
                    w = i * 2
                    px.rect(w, w, 639 - w, w + 1, (210, 24, 18, a))
                    px.rect(w, 358 - w, 639 - w, 359 - w, (210, 24, 18, a))
                    px.rect(w, w + 2, w + 1, 357 - w, (210, 24, 18, a))
                    px.rect(638 - w, w + 2, 639 - w, 357 - w, (210, 24, 18, a))
            if self.edge_warn is not None:
                self.draw_edge_warn()
            placed = []
            close = 0                                         # 주인공 반경 안 숫자: 동시에 3개까지
            for x, y, text, big, age, side, *_ in sorted(self.numbers, key=lambda n: -n[4]):
                if hypot(x - self.hero.x, y - self.hero.y - 30) < CROWD_R:
                    close += 1
                    if close > NUMBER_NEAR_MAX:
                        continue
                k = age / NUMBER_LIFE
                # 위로 튀어 올랐다가 살짝 떨어진다
                sx, sy = self.on_screen(x + side * k, y + 44 * k - 28 * k * k)
                hx, hy = self.on_screen(self.hero.x, self.hero.y + 30)
                far = hypot(sx - hx, sy - hy)
                if far < NUMBER_CLEAR:
                    ux, uy = ((sx - hx) / far, (sy - hy) / far) if far > 1 else (side / (abs(side) or 1), -0.3)
                    sx, sy = round(hx + ux * NUMBER_CLEAR), round(hy + uy * NUMBER_CLEAR)
                half = 3 * len(text) + 4
                for _ in range(4):                    # 이미 놓인 숫자와 겹치면 위로 엇갈려 올린다(붙어서 한 숫자로 읽히지 않게)
                    hit = next((q for q in placed if abs(q[0] - sx) < q[2] + half and abs(q[1] - sy) < 11), None)
                    if hit is None:
                        break
                    sy = hit[1] - 12
                if sy < 94 or sy > 338 or (sx < 266 and sy > 296):      # 위 상자·알림 띠 · 강화 아이콘 줄 자리
                    continue
                placed.append((sx, sy, half))
                seen = 0.5 if hypot(x - self.hero.x, y - self.hero.y - 30) < juice.CLEAR_R else 1.0
                if big:                               # 큰 피해: 노랗게
                    px.text(sx, sy - (3 if age < 0.12 else 0), text, (255, 208, 70), anchor="m", alpha=seen)
                elif age < 0.07:                      # 맞는 순간 하얗게 번쩍
                    px.text(sx, sy - 2, text, (255, 255, 255), anchor="m", alpha=seen)
                else:
                    px.text(sx, sy, text, (244, 238, 222), anchor="m", alpha=seen)
            hero = self.hero
            if self.won_in is None:
                self.draw_build()
                self.events.draw_screen(self)
                self.missions.draw_screen(self)
                self.draw_boss_mark()
            if not hero.dead and self.won_in is None:
                sx, sy = self.on_screen(hero.x, hero.y - 13)
                self.skills.draw_over_hero(self, sx, sy + 9)
            low = zombie_attacks.halves_of(hero.hp) <= 4 if HEARTS else hero.hp <= 40
            grow = self.growth
            if grow is not None and grow.reload is not None and not hero.dead and self.won_in is None:
                whole = getattr(grow, "reload_whole", None) or grow.reload_time()      # 장전 진행: 발밑 얇은 줄
                done = max(0.0, min(1.0, 1 - grow.reload / whole)) if whole > 0 else 1.0
                sx, sy = self.on_screen(hero.x, hero.y - 18)
                sy += 5 if low else 0
                px.rect(sx - 17, sy - 1, sx + 17, sy + 3, (16, 12, 10, 235))
                px.rect(sx - 16, sy, sx + 16, sy + 2, (58, 62, 70))
                px.rect(sx - 16, sy, sx - 16 + round(32 * done), sy + 2, (255, 214, 100))
            if low and not hero.dead and self.won_in is None:     # 위험할 때만 발밑에도 (평소에는 하트와 겹치는 표시)
                sx, sy = self.on_screen(hero.x, hero.y - 13)
                share = max(0.0, hero.hp / 100)
                px.rect(sx - 15, sy, sx + 15, sy + 3, (20, 14, 10))
                if HEARTS:                                # 반 칸 12개를 두 개씩
                    for i in range(zombie_attacks.halves_of(hero.hp)):
                        x = sx - 14 + i // 2 * 5 + i % 2 * 2
                        px.rect(x, sy + 1, x + 1, sy + 2, (240, 72, 60))
                elif share > 0:
                    px.rect(sx - 14, sy + 1, sx - 14 + round(28 * share), sy + 2,
                            (120, 206, 76) if share > 0.5 else (240, 176, 50) if share > 0.25 else (232, 60, 44))
        super().draw_screen()

    def draw_edge_warn(self):
        """무리가 오는 쪽 가장자리의 주황 화살표 셋 (붉은 테두리는 체력이 낮을 때만 쓴다)."""
        a, age = self.edge_warn
        if int(age * 7) % 3 == 2:
            return
        side = "r" if abs(a) < pi / 4 else "l" if abs(a) > 3 * pi / 4 else "t" if a > 0 else "b"
        nudge = 4 * sin(age * 12)
        reserved = self.reserved_rects()
        for i in (-1, 0, 1):
            x, y, turn = {"l": (16 + nudge, 180 + i * 34, pi), "r": (624 - nudge, 180 + i * 34, 0.0),
                          "t": (320 + i * 44, 104 + nudge, -pi / 2), "b": (320 + i * 44, 300 - nudge, pi / 2)}[side]
            if any(x - 9 < q[2] and x + 9 > q[0] and y - 9 < q[3] and y + 9 > q[1] for q in reserved):
                continue                                  # HUD·알림 띠 칸에 걸리는 화살표는 그리지 않는다
            map_events.arrow(x, y, turn, (255, 140, 40))

    def reserved_rects(self):
        """화면(640x360)에서 HUD·알림 띠가 차지한 칸들. 화살표·이름표는 여기를 피해 놓는다."""
        rects = [(6, 11, 215, 42), (224, 11, 415, 40), (536, 8, 637, 36), hud.horde_gun_rect(self)]
        band = self.ticker.rect()
        if band is not None:
            rects.append((band[0] - 2, band[1] - 6, band[2] + 2, band[3] + 2))
        elif self.missions.active is not None:
            l, t, r, b = missions.PANEL
            rects.append((l - 2, t - 2, r + 2, b + 2))
        rows = (min(len(self.build_list()), 20) + 9) // 10
        if rows:
            rects.append((6, 332 - (rows - 1) * 25 - 3, 262, 354))
        return rects

    def boss_lag(self, share):
        """방금 깎인 만큼이 밝게 남았다가 따라 줄어든다."""
        boss = self.spawner.boss
        past = getattr(boss, "lag", None)
        then = getattr(boss, "lag_at", self.clock)
        lag = share if past is None else max(share, past - max(0.0, self.clock - then) * 0.04)
        boss.lag, boss.lag_at = lag, self.clock
        return lag

    def draw_boss_mark(self):
        """보스: 화면 안이면 머리 위에 작은 체력 막대(이름은 위의 HUD), 밖이면 가장자리 빨간 화살표와 거리."""
        boss = self.spawner.boss
        if boss is None or not boss.alive:
            return
        sx, sy = self.on_screen(boss.x, boss.y + 30 * boss.scale)
        if -10 < sx < 650 and 20 < sy < 370:          # 몸이 화면에 보이면 머리 위 표식만 (가장자리 화살표 없음)
            _, top = self.on_screen(boss.x, boss.y + 50 * boss.scale)
            x = max(48, min(592, sx))
            y = max(94, min(318, top - 8))
            share = max(0.0, boss.health / boss.full_health)
            hit = getattr(boss, "bar_hit", 0.0) > 0.07
            px.rect(x - 36, y, x + 36, y + 6, (255, 236, 220) if hit else (16, 8, 8))
            px.rect(x - 34, y + 2, x + 34, y + 4, (70, 30, 26))
            px.rect(x - 34, y + 2, x - 34 + round(68 * self.boss_lag(share)), y + 4, (255, 240, 200))
            px.rect(x - 34, y + 2, x - 34 + round(68 * share), y + 4, (238, 58, 40))
            px.rect(x - 44, y - 21, x + 44, y - 4, (14, 6, 6, 215))                  # 무리 위 맨 앞: 바탕을 깔아 묻히지 않게
            px.rect(x - 44, y - 21, x + 44, y - 20, (238, 58, 40))
            px.text(x, y - 13, "거대한 감염체", (255, 176, 150), bold=True, anchor="m")      # 머리 위 이름
            return
        map_events.edge_mark(self, boss.x, boss.y, "보스", (255, 60, 42), [], 30 * boss.scale)

    def record(self):
        """이번 판을 최고 기록과 견줘 저장하고 결과 화면에 쓸 글자를 돌려준다."""
        if self.recorded is not None:
            return self.recorded
        won = self.left and not self.hero.dead
        secs = int(self.clock if won else self.death_time)
        path = Path(os.environ.get("BUSAN_RECORD") or user_data.path("record.json"))
        try:
            best = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            best = None
        # 탈출이 먼저, 그다음은 처치 수 (헬기 시각은 늘 비슷해서 시간은 견주지 않는다)
        score = (won, self.kills)
        old = None if best is None else (bool(best.get("won")), int(best.get("kills", 0)))
        if old is None or score > old:
            try:
                path.write_text(json.dumps({"won": won, "secs": secs, "kills": self.kills}), encoding="utf-8")
            except OSError:
                pass
            self.recorded = "새 기록!"
        else:
            self.recorded = ("탈출 · " if old[0] else "") + f"처치 {old[1]}"
        return self.recorded

    def build_list(self):
        """가진 강화 [(카드, 단계)] - 얻은 순서대로."""
        if self.growth is None:
            return []
        got = self.growth.taken
        order = list(dict.fromkeys(self.growth.picked))
        order += [k for k in got if got[k] and k not in order]
        return [(k, got[k]) for k in order if got.get(k) and k != "medkit"]

    def draw_build(self):
        """왼쪽 아래: 가진 강화 아이콘 줄. 진화는 금색 테두리."""
        shown = self.build_list()[:20]
        if shown:                                      # 바닥의 선(주차선·차선)이 아이콘 줄을 가로지르지 않게 받침
            rows, cols = (len(shown) + 9) // 10, min(len(shown), 10)
            px.rect(5, 332 - (rows - 1) * 25 - 3, 8 + cols * 25, 354, (18, 14, 12, 170))
        for i, (key, n) in enumerate(shown):
            x, y = 8 + (i % 10) * 25, 332 - (i // 10) * 25
            evo = key in EVOLUTIONS
            px.rect(x, y, x + 19, y + 19, (58, 40, 16, 235) if evo else (24, 18, 14, 215))
            px.frame(x, y, x + 19, y + 19, (255, 206, 70) if evo else (110, 90, 66))
            if not growth.icon(key, 24, x - 2, y - 2, 1):
                px.text(x + 10, y + 4, growth.CARDS[key]["name"][:1], (238, 232, 218), anchor="m")
            if n > 1:                                  # 단계: 아래 가장자리의 점
                for k in range(min(n, 5)):
                    px.rect(x + 2 + k * 4, y + 17, x + 4 + k * 4, y + 18, (255, 220, 90))

    def draw_horde_hud(self):
        """위 가운데 작은 칸 하나: 헬기까지 남은 시간·처치 수(보스 때는 보스 체력). 그 아래 임무 칸, 알림 띠."""
        if self.left or self.hero.dead:             # 결과 화면에는 안 겹치게
            return
        if self.won_in is not None:
            self.draw_ticker()
            return
        boss = self.spawner.boss
        l, t, r = 226, 12, 413
        fighting = boss is not None and boss.alive
        ui.panel(l, t, r, t + 26, hot=fighting and int(self.clock * 3) % 2 == 0)
        if fighting:
            share = max(0.0, boss.health / boss.full_health)
            px.text(320, t + 3, f"거대한 감염체  {max(1, ceil(share * 100))}%", (255, 190, 170), bold=True, anchor="m")
            self.top_bar(l, t + 17, r - l + 1, 5, self.boss_lag(share), (255, 226, 180))
            right = l + 6 + round((r - l + 1 - 13) * share)
            px.rect(l + 6, t + 18, right, t + 22, (255, 140, 110) if getattr(boss, "bar_hit", 0.0) > 0.07 else (214, 48, 36))
        else:
            left = max(0, int(BOSS_AT - self.clock + 0.99))
            clock = f"헬기 {left // 60}:{left % 60:02d}" if boss is None else "탈출 대기"
            px.text(l + 12, t + 3, clock, (236, 228, 206), bold=True)
            kills = f"{self.kills}"
            px.text(r - 11, t + 3, kills, (236, 228, 206), bold=True, anchor="r")
            hud.pixel_icon(hud.SKULL, r - 22 - px.width(kills, True), t + 6, (236, 228, 206))
            self.top_bar(l, t + 18, r - l + 1, 4, min(1.0, self.clock / BOSS_AT), (242, 181, 68))
        if self.ticker.now is None:
            self.missions.draw_hud(self)
        self.draw_ticker()

    def draw_ticker(self):
        if not getattr(self, "menu_open", False) and not (self.growth is not None and self.growth.paused):
            self.ticker.draw()

    def top_bar(self, l, t, w, thick, share, colour):
        px.rect(l + 5, t, l + w - 6, t + 1 + thick, ui.UNI_OUT)
        px.rect(l + 6, t + 1, l + w - 7, t + thick, (60, 46, 34))
        if share > 0:
            right = l + 6 + round((w - 13) * share)
            px.rect(l + 6, t + 1, right, t + thick, colour)
            px.rect(l + 6, t + 1, right, t + 1, tuple(min(255, c + 45) for c in colour))
