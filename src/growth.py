"""Growth (2026-11-27 사용자 확정, docs/planning/GAME_LOOP_2026-11-27.md 성장·무기·탄약):
endless rounds with the reload kept, radiation crystals from every infected put down, and a pause
with three cards on each level up (뱀서류). The pistol grows into "my machine pistol" through the
cards; the machete stays on Q. Every number is a constant here; the gun numbers are changed on a
per-run copy of the gun table (weapons.py), so a restart starts from the plain pistol again.

src/main.py turns it on (ON); older checks keep the old ammo rules (start 3, ammo boxes).
"""
import copy
import random
from math import cos, hypot, pi, sin

import pico2d

import fast_rects
import pixel_ui as px
import weapons
from settings import HEIGHT, WIDTH

ON = False
INFINITE_AMMO = True         # rounds never run out, only the magazine (2026-11-27 "탄약은 무한")
AMMO_PICKUP = False          # ammo boxes in the alley: off (the code stays, play.take_ammo)
MAG = (7, 12, 18, 30)        # rounds in a magazine by the 확장 탄창 level (0..3)
RELOAD_TIME = 1.2            # s, the plain reload; 빠른 장전 takes RELOAD_CUT off per level
RELOAD_CUT = 0.2

# experience: crystals needed for level n (n = 1 first) = XP_FIRST + XP_STEP * (n - 1)
# Aim: the first level in 20-30 s, about 9 in a 6-minute run (tools/checks/check_growth.py prints it).
XP_FIRST = 6
XP_STEP = 1.5
CRYSTAL_VALUE = 1
MAGNET = 72                  # world px: a crystal this near flies to the hero
PULL = 140.0                 # px/s it starts flying at...
PULL_GAIN = 900.0            # ...speeding up by this per s
GRAB = 12                    # px: taken
CRYSTAL_LIFE = 30.0          # s a crystal lies before it fades away (2026-11-29 "30초 지나면 사라지자")
CRYSTAL_BLINK = 5.0          # s before that it blinks
LEVEL_FREEZE = 0.25          # s the world stands while the light spreads, before the cards
WAVE_RADIUS = 130            # px the light pushes the infected back from
WAVE_PUSH = 260              # px/s of that push
WAVE_REEL = 0.5              # s they reel
# 손맛 (2026-11-28, docs/plans/2026-11-28_손맛_묶음.md)
LEVEL_FLASH = 0.15           # s the whole screen flashes pale as the light goes out (②)
LEVEL_FLASH_A = 110          # its strength at first (0..255)
CARD_STAGGER = 0.12          # s between one card turning over and the next (②)
CARD_FLIP = 0.16             # s one card takes to turn over (back -> narrow -> face)
CHAIN_GAP = 0.6              # s: crystals taken this close one after another climb a step (③)
CHAIN_STEPS = 6              # crystal_0..5 (tools/sounds/make_sfx.py)

# the cards: name, what one more level does, the most levels (2026-11-27 기획 8장)
CARDS_OLD = {
    "rapid":  {"name": "연사 개조", "max": 3,
               "text": ("누르고 있으면 자동 사격", "연사 빨라짐", "연사 더 빨라짐")},
    "mag":    {"name": "확장 탄창", "max": 3, "text": tuple(f"탄창 {a}→{b}발" for a, b in zip(MAG, MAG[1:]))},
    "reload": {"name": "빠른 장전", "max": 3, "text": ("장전 -20%",) * 3},
    "pierce": {"name": "관통탄", "max": 3, "text": ("한 놈 더 꿰뚫음",) * 3},
    "laser":  {"name": "레이저", "max": 3, "text": ("탄 퍼짐 줄어듦",) * 3},
    "vest":   {"name": "방탄 조끼", "max": 3, "text": ("받는 피해 -20%",) * 3},
    "shoes":  {"name": "운동화", "max": 3, "text": ("이동 +10%",) * 3},
    "blade":  {"name": "날 세운 칼", "max": 3, "text": ("칼 피해 +2",) * 3},
}
RAPID_PACE = (1.0, 0.8, 0.6, 0.42)    # shot time and rest, by the 연사 level (1: held + a bit quicker)
LASER_SPREAD = 0.3                    # share of the stray taken off per level
VEST_CUT = 0.2
SHOES_UP = 0.1
BLADE_UP = 2
FIRST_CARD = "rapid"                  # the core card is always in the first choice

# 「방사능 변이」 시험판 (2026-11-29 [확정] "ㄱㄱ", docs/plans/2026-11-29_방사능_변이_설계.md):
# five cards of one rule each, taken once. MUTATION = False puts the old 8 cards back.
MUTATION = False                      # 2026-11-30 [확정] 총 카드만: the trial is kept, switched off
MUTATIONS = {
    "last":   {"name": "마지막 한 발", "max": 1, "text": ("탄창 마지막 탄은 몸통 한 발에 처치",)},
    "adren":  {"name": "아드레날린", "max": 1, "text": ("맞으면 3초간 즉시 장전·이동 +20%",)},
    "exec":   {"name": "처형", "max": 1, "text": ("칼로 처치하면 주변 좀비가 비틀",)},
    "price":  {"name": "피의 대가", "max": 1, "cost": True, "text": ("좀비 몸통 3발 / 받는 피해 21%",)},
    "echo":   {"name": "메아리 탄", "max": 1, "text": ("장전 직후 3발 관통",)},
}
# 총 카드 (2026-11-30 [확정] "그냥 총으로 메인으로", docs/research/GUN_UPGRADE_REAL_2026-11-29.md):
# one part per slot (another card for that slot swaps it), number cards tuned +1 (half the effect
# again, at most 2) when drawn again, rule cards never again; two kinds of rounds come by card.
GUN = True
SLOTS = (("muzzle", "총구"), ("mag", "탄창"), ("sight", "조준"), ("trigger", "방아쇠"))
GUN_CARDS = {
    "silencer": {"name": "자작 소음기", "slot": "muzzle", "tune": True, "text": ("총소리 범위 절반 / 사거리 -20%",)},
    "barrel":   {"name": "긴 총열", "slot": "muzzle", "tune": True, "text": ("사거리 +40%·퍼짐 -15% / 조준 안정 느림",)},
    "bigmag":   {"name": "확장 탄창", "slot": "mag", "tune": True, "text": ("탄창 7→12발 / 장전 +0.2초",)},
    "tactical": {"name": "전술 장전", "slot": "mag", "text": ("탄 남았을 때 장전 0.6초",)},
    "dualmag":  {"name": "쌍탄창 테이프", "slot": "mag", "text": ("두 번에 한 번 장전 즉시 / 이동 -5%",)},
    "laser2":   {"name": "레이저 조준기", "slot": "sight", "tune": True, "text": ("허리 사격 퍼짐 절반 / 빛에 좀비가 알아챔",)},
    "reflex":   {"name": "반사식 조준경", "slot": "sight", "text": ("우클릭 조준 즉시 안정",)},
    "rapid":    {"name": "연사 개조", "slot": "trigger", "text": ("누르고 있으면 자동 / 퍼짐 빨리 쌓임",)},
    "burst":    {"name": "점사 개조", "slot": "trigger", "text": ("한 번에 3발 점사 / 탄 빨리 씀",)},
    "hollow":   {"name": "할로포인트탄 보급", "ammo": "hollow", "text": ("몸통 맞으면 멈칫 / 관통 못 함",)},
    "ap":       {"name": "철갑탄 보급", "ammo": "ap", "text": ("한 마리 관통 (뚫고 맞으면 몸통 6발)",)},
}
for _c in GUN_CARDS.values():
    _c["max"] = 3 if _c.get("tune") else 1
TUNE_MAX = 2                          # 손질 +1, +2
AMMO = {"normal": ("일반탄", (242, 181, 68)), "hollow": ("할로포인트탄", (232, 120, 44)), "ap": ("철갑탄", (236, 236, 228))}
SILENCER_NOISE, SILENCER_RANGE = 0.5, 0.8      # share of the noise cut / range kept
BARREL_RANGE, BARREL_SPREAD, BARREL_AIM = 0.4, 0.15, 1.3
BIGMAG_UP, BIGMAG_RELOAD = 5, 0.2
TACTICAL_RELOAD = 0.6
DUALMAG_SPEED = 0.95
LASER_CUT = 0.5
REFLEX_AIM_TIME, REFLEX_SPREAD = 0.01, 0.15
RAPID_BLOOM = 1.5
BURST_SHOTS, BURST_PACE = 3, 0.5
HOLLOW_FLINCH, HOLLOW_GAP = 1.0, 3.0
AP_PIERCE, AP_TORSO = 1, 6
LASER_RED = (230, 40, 36)
# 총 부품·탄 아이콘 (2026-12-01, assets/ui/icons/README.md): 11px = HUD 칸, 24px = 레벨업 카드.
# 정수 배(1캔버스px = K화면px)로만 그린다. 파일이 없으면 예전 글자 표시로 대신한다.
ICONS = {"silencer": "muzzle_suppressor", "barrel": "muzzle_long_barrel", "bigmag": "mag_extended",
         "tactical": "mag_tactical", "dualmag": "mag_taped", "laser2": "sight_laser", "reflex": "sight_reflex",
         "rapid": "trigger_auto", "burst": "trigger_burst", "normal": "ammo_normal", "hollow": "ammo_hollow",
         "ap": "ammo_ap"}


# 레벨업 작업대 (2026-12-01, docs/planning/UI_DESIGN_SPEC.md 5-2): 순서와 시간
BENCH_RISE = 0.2             # s 작업대가 아래에서 올라옴
PLACE_GAP, PLACE_TIME = 0.1, 0.1   # 부품이 하나씩 "탁" 놓임
BENCH_INTRO = BENCH_RISE + 2 * PLACE_GAP + PLACE_TIME   # 이 동안 클릭/키 = 건너뛰기
FLY_TIME = 0.3               # 고른 부품이 HUD 총 틀 칸으로 날아감
BENCH_DROP = 0.2             # 작업대가 내려감 (게임은 바로 이어짐)
BENCH_COL, BENCH_GAP = 156, 10     # 칸 하나 폭 / 칸 사이
TAG_PAD, LINE_H = 5, 14            # 꼬리표 안 여백 / 한 줄 높이 (Galmuri11 12px + 2)
BENCH_TOP = 112
DOWN_C = (222, 128, 104)           # 단점 줄
BENCH_C = (58, 48, 40)             # 작업대 판 (나무, 그림 전 임시)


def wrap(text, w, bold=False):
    """Lines of `text` each at most w canvas px wide (Galmuri11): by words, a too-long word by letters."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = f"{cur} {word}" if cur else word
        if px.width(trial, bold) <= w:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = ""
        for ch in word:
            if px.width(cur + ch, bold) > w and cur:
                lines.append(cur); cur = ""
            cur += ch
    if cur:
        lines.append(cur)
    return lines


_have_icon = {}


def icon(key, size, x, y, scale=1):
    """Draws the card/ammo key's icon (size 11 or 24) top-left at canvas (x, y); False if there is none."""
    name = ICONS.get(key)
    if name is None:
        return False
    if (name, size) not in _have_icon:               # 프레임마다 디스크를 읽지 않게
        _have_icon[name, size] = (px.ROOT / "assets/ui/icons" / str(size) / f"{name}.png").exists()
    if not _have_icon[name, size]:
        return False
    px.blit(f"icons/{size}/{name}.png", x, y, scale)
    return True
CARDS = {**CARDS_OLD, **MUTATIONS, **GUN_CARDS}   # every key known (taken, names); pool() is what is dealt
GUN_XP_FIRST, GUN_XP_STEP = 6, 3   # 2026-12-01 마무리: 시험판(4,1) -> 실제. 첫 ~25초, 6분 6~7번 (처치 0.25~0.3/초 가정: 6,15,27,42,60,81,105)
TRIAL_XP_FIRST, TRIAL_XP_STEP = 4, 1  # trial: 4,5,6,7,8 crystals -> all five in ~30 kills (<6 min)
LAST_PUSH = 2.0                       # 마지막 한 발: the kill push x this on top of play.LAST_SHOT_PUSH
ADREN_TIME, ADREN_SPEED = 3.0, 1.2    # 아드레날린
EXEC_RADIUS, EXEC_PUSH, EXEC_REEL, EXEC_STOP = 60, 180, 0.5, 0.05   # 처형
PRICE_TORSO, PRICE_BLOW = 3, 21       # 피의 대가: torso hits, health % a blow takes
ECHO_SHOTS, ECHO_PIERCE = 3, 3        # 메아리 탄: shots after a reload, bodies each passes through
ECHO_GREEN = ((155, 209, 58), (78, 122, 42))
LAST_RED = (222, 64, 52)
COST_RED = (150, 44, 38)


def pool():
    return GUN_CARDS if GUN else MUTATIONS if MUTATION else CARDS_OLD


def gun_k(level):
    """A number card's effect share: 1 when fitted, +0.5 per 손질."""
    return 0.0 if level <= 0 else 1 + 0.5 * (level - 1)

# colours (ART_BIBLE 2: 피폭 초록 for the crystals only, orange is the one UI accent)
GREEN_DARK, GREEN, GREEN_LIGHT = (78, 122, 42), (155, 209, 58), (216, 246, 89)
PLATE, PLATE_EDGE, PLATE_LIT, RIVET = (38, 45, 53), (82, 92, 102), (110, 119, 128), (140, 148, 155)
PAPER, ORANGE, DIM = (230, 224, 210), (242, 181, 68), (140, 148, 155)

# every gun's own table and the blade, as they are before any card (a run's cards are laid over a copy)
_BASE = {k: copy.deepcopy(w) for k, w in weapons.WEAPONS.items() if "shot" in w or k == "machete"}


class Crystal:
    def __init__(self, x, y):
        a = random.uniform(-pi, pi)
        self.x, self.y = x + cos(a) * 4, y + sin(a) * 3
        self.vx, self.vy = cos(a) * 40, sin(a) * 30        # a little hop out of the body
        self.age = 0.0
        self.pull = 0.0                                    # > 0 while flying to the hero
        self.taken = False


def key_fitted(grow, slot):
    """The slot that took a part last (its "딸깍" press)."""
    key = grow.slots.get(slot)
    return key is not None and grow.picked and grow.picked[-1] == key


class Growth:
    """One run's experience, cards and magazine (kept on the game as game.growth)."""
    FLY_AFTER = None              # s: 벌판 모드는 멀리 떨어진 결정도 이때부터 날아온다
    XP_PER_MAGNET = 0.0           # 자석 카드 한 장마다 경험치가 더 (벌판 모드)

    def __init__(self):
        for k, w in _BASE.items():                         # a fresh gun table for this run
            weapons.WEAPONS[k] = copy.deepcopy(w)
        self.level = 0
        self.xp = 0
        self.taken = {k: 0 for k in CARDS}
        self.crystals = []
        self.choice = None             # the three card keys while choosing
        self.freeze = 0.0              # s of the level-up light before the cards
        self.wave = None               # (x, y, s) of the spreading light
        self.reload = None             # s left of a reload
        self.trigger = False           # the left button held with the gun
        self.hover = None
        self.picked = []               # cards taken, in order (checks)
        self.collected = 0
        self.shots = 0
        self.clock = 0.0               # real s (the chain, the flash, the cards)
        self.chain, self.chain_at = -1, -9.0   # the step of the last crystal sound, when
        self.chain_log = []            # steps played (checks)
        self.level_at = -9.0           # when the last level-up light began
        self.cards_at = None           # when the cards were dealt
        self.placed = 0                # 작업대: parts set down so far ("탁" each)
        self.fly = None                # (key, start, (x0, y0), (x1, y1)) the part flying to the HUD
        self.closed_at = -9.0          # the bench going down
        self.reloaded = 0              # reloads finished (checks)
        self.adren = 0.0               # s of 아드레날린 left
        self.adren_at = -9.0
        self.echo = 0                  # 메아리 탄 shots left
        self.instant_reloads = 0       # checks
        self.slots = {k: None for k, _ in SLOTS}   # 총 카드: the part in each slot
        self.kinds = ["normal"]        # rounds owned
        self.kind = "normal"           # rounds loaded
        self.reloads_begun = 0         # 쌍탄창: every second one is at once
        self.burst_left = 0            # 점사: shots still to go
        self.fitted_at = -9.0          # the slot row's "딸깍" flash
        self.gun_key = weapons.MAIN_GUN  # the gun the cards are laid over (the one last in hand)

    def gun(self):
        """(this run's table, its plain table) of the gun the cards are on."""
        return weapons.WEAPONS[self.gun_key], _BASE[self.gun_key]

    def base_shot(self):
        return self.gun()[1]["shot"]

    def has(self, key):
        return self.taken.get(key, 0) > 0

    # ---- numbers ----
    def need(self):
        if MUTATION or GUN:
            return int(round(GUN_XP_FIRST + GUN_XP_STEP * self.level))
        return int(round(XP_FIRST + XP_STEP * self.level))

    def mag(self):
        if GUN:
            return int(self.base_shot().get("mag", MAG[0]) + BIGMAG_UP * gun_k(self.taken["bigmag"]) + 0.5)
        return MAG[self.taken["mag"]]

    def reload_time(self, left=0):
        if GUN:
            if self.has("tactical") and left > 0:
                return TACTICAL_RELOAD
            return self.base_shot().get("reload", RELOAD_TIME) + (BIGMAG_RELOAD if self.has("bigmag") else 0.0)
        return RELOAD_TIME * (1 - RELOAD_CUT * self.taken["reload"])

    def pierce(self):
        if GUN:
            return AP_PIERCE if self.kind == "ap" else 0
        return self.taken["pierce"]

    def bloom_k(self):
        return RAPID_BLOOM if GUN and self.has("rapid") else 1.0

    def start_reload(self, game, left=0):
        """A reload begins (empty, or the rounds changed): 쌍탄창 makes every second one at once."""
        self.reload = self.reload_whole = self.reload_time(left)
        self.reloads_begun += 1
        game.ammo = 0
        self.burst_left = 0
        game.sounds.play("grab", 0.5)
        if (GUN and self.has("dualmag") and self.reloads_begun % 2 == 0) or self.adren > 0:
            self.reload = 0.0
            self.instant_reloads += 1

    def switch_rounds(self, game, step):
        """Mouse wheel (총 카드): the next kind of rounds owned; a reload follows ("착-철컥")."""
        if len(self.kinds) < 2:
            return False
        i = (self.kinds.index(self.kind) + (1 if step > 0 else -1)) % len(self.kinds)
        self.kind = self.kinds[i]
        self.start_reload(game, left=game.ammo)
        game.message = AMMO[self.kind][0]
        return True

    def fit(self, game, key):
        """A gun card taken: a part into its slot (the old one comes off), a tune, or new rounds."""
        card = GUN_CARDS[key]
        if card.get("stat"):                               # 능력 카드 (horde.py)
            self.taken[key] += 1
            if key == "medkit":
                if hasattr(game, "heal"):
                    game.heal(40 if not getattr(game, "horde", False) else 33.4)   # 하트 2칸. 가득이면 경험치로 (horde.py)
                else:
                    game.hero.hp = min(100.0, game.hero.hp + 40)
            return card["name"] if card["max"] > 9 else f"{card['name']} {self.taken[key]}단계"
        if "ammo" in card:
            self.kinds.append(card["ammo"])
            self.taken[key] = 1
            if getattr(game, "horde", False):              # 뱀서 모드: 받자마자 그 탄을 쓴다
                self.kind = card["ammo"]
                return f"{card['name']} 장전"
            return f"{card['name']}: E로 바꾸기"
        slot = card["slot"]
        old = self.slots[slot]
        if old == key:
            self.taken[key] += 1
            return f"{card['name']} 손질 +{self.taken[key] - 1}"
        if old is not None:
            self.taken[old] = 0
        self.slots[slot], self.taken[key] = key, 1
        self.fitted_at = self.clock
        if slot == "mag":                                  # a new magazine comes full
            game.ammo = self.mag()
            self.reload = None
        return f"{card['name']} 장착" + (f" ({GUN_CARDS[old]['name']} 뺌)" if old else "")

    def open_cards(self):
        """총 카드 one could be dealt now: a free or other part, a tune not at the most, rounds not owned."""
        out = []
        for key, card in GUN_CARDS.items():
            if card.get("stat"):
                if self.taken.get(key, 0) < card["max"] and all(
                        self.taken.get(k, 0) >= n for k, n in card.get("needs", {}).items()):
                    out.append(key)
            elif "ammo" in card:
                if card["ammo"] not in self.kinds:
                    out.append(key)
            elif self.slots[card["slot"]] != key:
                out.append(key)
            elif card.get("tune") and self.taken[key] - 1 < TUNE_MAX:
                out.append(key)
        return out

    def card_line(self, key):
        """What the card says now (a swap or a tune says so)."""
        card = GUN_CARDS[key]
        if "ammo" in card or card.get("stat"):
            return card["text"][0]
        old = self.slots[card["slot"]]
        if old == key:
            return f"손질 +{self.taken[key]}: 효과 절반만큼 더"
        if old is not None:
            return f"{GUN_CARDS[old]['name']} → 교체: " + card["text"][0]
        return card["text"][0]

    def apply(self, game):
        """Write the cards into this run's gun table and the hero."""
        key = next((k for k, v in weapons.WEAPONS.items() if v is game.hero.weapon), None)
        if key in _BASE and "shot" in _BASE[key]:
            self.gun_key = key                             # the gun in hand (a rifle later: the same cards)
        gun, base = self.gun()
        if GUN:
            return self.apply_gun(game, gun, base)
        pace = RAPID_PACE[self.taken["rapid"]]
        for key in ("time", "hit", "cooldown"):
            gun[key] = base[key] * pace
        k = 1 - LASER_SPREAD * self.taken["laser"]
        gun["shot"]["spread_hip"] = base["shot"]["spread_hip"] * k
        gun["shot"]["spread_aim"] = base["shot"]["spread_aim"] * k
        blade, bb = weapons.WEAPONS["machete"], _BASE["machete"]
        blade["damage"] = (bb["damage"][0] + BLADE_UP * self.taken["blade"], bb["damage"][1] + BLADE_UP * self.taken["blade"])
        gun["shot"]["torso_hits"] = PRICE_TORSO if self.has("price") else base["shot"]["torso_hits"]
        game.hero.speed_up = (1 + SHOES_UP * self.taken["shoes"]) * (ADREN_SPEED if self.adren > 0 else 1.0)

    def apply_gun(self, game, gun, base):
        shot, bs = gun["shot"], base["shot"]
        pace = BURST_PACE if self.has("burst") else RAPID_PACE[1] if self.has("rapid") else 1.0
        pace *= 1 - 0.11 * self.taken.get("hands", 0)       # 빠른 손
        pace *= getattr(game, "aim_pace", 1.0)              # 직접 조준 (skills.py)
        for key in ("time", "hit", "cooldown"):
            gun[key] = base[key] * pace
        sil, bar, las = (gun_k(self.taken[k]) for k in ("silencer", "barrel", "laser2"))
        shot["noise"] = bs["noise"] * (1 - min(0.85, SILENCER_NOISE * sil))
        shot["noise_far"] = bs["noise_far"] * (1 - min(0.85, SILENCER_NOISE * sil))
        shot["range"] = bs["range"] * (SILENCER_RANGE if sil else 1.0) * (1 + BARREL_RANGE * bar)
        spread = 1 - min(0.6, BARREL_SPREAD * bar)
        shot["spread_hip"] = bs["spread_hip"] * spread * (1 - min(0.85, LASER_CUT * las))
        shot["spread_aim"] = REFLEX_SPREAD if self.has("reflex") else bs["spread_aim"] * spread
        shot["aim_time"] = REFLEX_AIM_TIME if self.has("reflex") else bs["aim_time"] * (BARREL_AIM if bar else 1.0)
        shot["torso_hits"] = bs["torso_hits"]
        game.hero.speed_up = ((DUALMAG_SPEED if self.has("dualmag") else 1.0) * (ADREN_SPEED if self.adren > 0 else 1.0)
                              * (1 + 0.1 * self.taken.get("legs", 0)))

    def blow_scale(self):
        """Share a blow is multiplied by (피의 대가: 17% -> 21%)."""
        import condition
        return PRICE_BLOW / condition.BLOW_DAMAGE if self.has("price") else 1.0

    def struck(self, game):
        """The hero took a blow (pistol_hero): 아드레날린 starts."""
        if self.has("adren"):
            self.adren, self.adren_at = ADREN_TIME, self.clock
            self.apply(game)
            game.sounds.play("heart" if game.sounds.has("heart") else "slow_in", 1.0)   # 쿵 (stand-in)

    def vest_cut(self):
        return VEST_CUT * self.taken["vest"]

    # ---- the run ----
    def drop(self, z):
        self.crystals.append(Crystal(z.x, z.y + 4))

    def update(self, game, dt):
        """Crystals, the reload, the level-up light; dt is real time (runs while choosing too)."""
        hero = game.hero
        self.clock += dt
        if self.wave is not None:
            self.wave = (self.wave[0], self.wave[1], self.wave[2] + dt)
            if self.wave[2] > 0.8:
                self.wave = None
        if self.freeze > 0:
            self.freeze -= dt
            if self.freeze <= 0:
                self.choice = self.deal()
                self.cards_at = self.clock
                self.placed = 0
            return
        if self.choice is not None:
            n = sum(self.card_turn(i) > 0 for i in range(len(self.choice)))
            while self.placed < n:
                self.placed += 1
                game.sounds.play("dry", 0.35)              # 탁 (금속 놓는 소리 자리)
            return
        if self.adren > 0:
            self.adren -= dt
            if self.adren <= 0:
                self.adren = 0.0
                self.apply(game)
        for c in self.crystals:
            c.age += dt
            dx, dy = hero.x - c.x, hero.y + 6 - c.y
            d = hypot(dx, dy)
            near = d <= MAGNET * (1 + 0.7 * self.taken.get("magnet", 0))
            if c.pull <= 0 and (near or (self.FLY_AFTER is not None and c.age > self.FLY_AFTER)) and not hero.dead:
                c.pull = PULL
            if c.pull > 0:
                c.pull += PULL_GAIN * dt
                step = min(d, c.pull * dt)
                c.x += dx / (d or 1) * step
                c.y += dy / (d or 1) * step
                if d - step <= GRAB:
                    c.taken = True
                    self.xp += (CRYSTAL_VALUE * getattr(c, "value", 1)
                                * (1 + self.XP_PER_MAGNET * self.taken.get("magnet", 0)))
                    self.collected += 1
                    # 손맛 ③: one after another, each a step higher; a pause starts it over
                    self.chain = min(CHAIN_STEPS - 1, self.chain + 1) if self.clock - self.chain_at <= CHAIN_GAP else 0
                    self.chain_at = self.clock
                    self.chain_log.append(self.chain)
                    del self.chain_log[:-32]
                    name = f"crystal_{self.chain}"
                    game.sounds.play(name if game.sounds.has(name) else "pickup", 0.3)
            else:
                c.x += c.vx * dt; c.y += c.vy * dt
                c.vx *= max(0., 1 - 6 * dt); c.vy *= max(0., 1 - 6 * dt)
        self.crystals = [c for c in self.crystals if not c.taken and c.age < CRYSTAL_LIFE]
        if self.xp >= self.need() and not hero.dead:
            self.level_up(game)
        # the magazine
        if INFINITE_AMMO and "shot" in hero.weapon:
            if self.reload is None and game.ammo <= 0:
                self.start_reload(game)                    # the empty magazine comes out
            if self.reload is not None:
                self.reload -= dt
                if self.reload <= 0:
                    self.reload = None
                    game.ammo = self.mag()
                    self.reloaded += 1                     # 손맛 ⑤: the ring flashes white (hud)
                    if self.has("echo"):
                        self.echo = ECHO_SHOTS
                    game.sounds.play("reload" if game.sounds.has("reload") else "dry", 0.8)   # 철컥

    def level_up(self, game):
        self.xp -= self.need()
        self.level += 1
        hero = game.hero
        self.freeze = LEVEL_FREEZE
        self.level_at = self.clock
        self.wave = (hero.x, hero.y + 20, 0.0)
        self.trigger = False
        hero.ready = None
        for z in game.zombies:                             # the light shoves the near ones back
            if z.alive and hypot(z.x - hero.x, z.y - hero.y) <= WAVE_RADIUS:
                z.reel(hero.x, hero.y, WAVE_PUSH, "stagger", WAVE_REEL)
        game.sounds.play("exposure_limit", 0.6)
        game.message = f"레벨 {self.level + 1}!"

    def deal(self):
        open_ = self.open_cards() if GUN else [k for k, c in pool().items() if self.taken[k] < c["max"]]
        if not open_:
            return []
        random.shuffle(open_)
        open_.sort(key=lambda k: "needs" not in CARDS[k])      # 재료가 다 모인 진화는 반드시 나온다
        hand = open_[:3]
        if self.level == 1 and not (MUTATION or GUN) and FIRST_CARD in open_ and FIRST_CARD not in hand:
            hand[0] = FIRST_CARD
        return hand

    def pick(self, game, i):
        if self.choice is None or self.freeze > 0:
            return False
        if not self.choice:                                # nothing left to take: a bandage of health
            if getattr(game, "horde", False):
                game.heal(16.7)                            # 하트 1칸
            else:
                game.hero.hp = min(100.0, game.hero.hp + 20)
        elif not 0 <= i < len(self.choice):
            return False
        else:
            key = self.choice[i]
            self.picked.append(key)
            if GUN:
                self.fly = (key, self.clock, self.part_at(i), self.slot_at(game, key))
                self.closed_at = self.clock
                game.message = self.fit(game, key)
                self.apply(game)
                self.choice = None
                game.sounds.play("dry", 1.0)               # 딸깍
                game.sounds.play("pickup", 0.5)
                return True
            self.taken[key] += 1
            if key == "mag":
                game.ammo = self.mag()                     # the bigger magazine comes full
                self.reload = None
            self.apply(game)
            game.message = CARDS[key]["name"] if MUTATION else f"{CARDS[key]['name']} {self.taken[key]}단계"
        self.choice = None
        game.sounds.play("dry", 1.0)                       # 철컥
        game.sounds.play("pickup", 0.5)
        return True

    def skip_intro(self):
        """A click or key during the bench coming up: straight to choosing. True if it skipped."""
        if self.choice and self.freeze <= 0 and self.cards_at is not None and self.clock - self.cards_at < BENCH_INTRO:
            self.cards_at = self.clock - BENCH_INTRO - 1e-6
            return True
        return False

    @property
    def paused(self):
        return self.freeze > 0 or self.choice is not None

    # ---- drawing ----
    def draw_ground(self, cx, cy):
        """Crystals on the world canvas (world units, 1 dot px = 1/DOT)."""
        from settings import DOT
        u = 1 / DOT
        layers = ((27, 32, 38), GREEN_DARK, GREEN, GREEN_LIGHT)
        boxes = [[] for _ in layers]                       # 색마다 모아 한 번에 (결정이 많으면 느리다)
        for c in self.crystals:
            if c.age > CRYSTAL_LIFE - CRYSTAL_BLINK and int(c.age * 8) % 2:
                continue                                   # fading: blinks
            bob = 1 if int(c.age * 3) % 2 else 0
            x = round((c.x - cx) * DOT) / DOT
            y = round((c.y - cy) * DOT + bob) / DOT
            value = getattr(c, "value", 1)                 # 합쳐진 결정은 크게
            k = u * (1.9 if value >= 8 else 1.4 if value >= 3 else 1.0)
            boxes[0].append((x - k, y - 2 * k, x + 2 * k - .01, y - k - .01))                # shadow
            for i, (dx, dy, w, h) in enumerate(((0, 0, 1, 5), (-1, 1, 3, 3), (0, 2, 1, 2)), 1):
                boxes[i].append((x + dx * k, y + dy * k, x + (dx + w) * k - .01, y + (dy + h) * k - .01))
        for rects, colour in zip(boxes, layers):
            fast_rects.fill(rects, *colour)

    def _to_canvas(self, game, x, y):
        sx = (x - game.cam[0]) * WIDTH / game.view_w
        sy = HEIGHT - (y - game.cam[1]) * HEIGHT / game.view_h
        return sx / px.K, sy / px.K

    def draw_screen(self, game):
        """Over the dark: crystal glow, the light ring, the XP bar, the reload, the cards."""
        from mood_fx import night_amount
        night = night_amount(game.daylight.light)
        a = round(40 + 140 * night)                        # glow: they shine in the dark
        wide, near, core = [], [], []
        k = px.K
        for c in self.crystals:
            x, y = self._to_canvas(game, c.x, c.y + 3)
            x, y = round(x), round(y)
            for rects, l, t, r, b in ((wide, x - 2, y - 2, x + 2, y + 2), (near, x - 1, y - 1, x + 1, y + 1),
                                      (core, x, y - 1, x, y)):
                rects.append((l * k, HEIGHT - (b + 1) * k, (r + 1) * k - 1, HEIGHT - t * k - 1))
        fast_rects.fill(wide, *GREEN, a // 3)
        fast_rects.fill(near, *GREEN, a // 2)
        fast_rects.fill(core, *GREEN_LIGHT, a)
        hx, hy = self._to_canvas(game, game.hero.x, game.hero.y + 6)
        streaks = 0
        for c in self.crystals:                            # 빨려 드는 결정: 꼬리처럼 남는 빛 줄
            if c.pull <= 0 or streaks >= 14:
                continue
            x, y = self._to_canvas(game, c.x, c.y + 3)
            dx, dy = hx - x, hy - y
            d = hypot(dx, dy)
            if d < 6 or d > 260:
                continue
            streaks += 1
            for i in range(1, 6):                          # 결정 뒤쪽(왔던 쪽)으로 흐려지는 점
                px.rect(round(x - dx / d * i * 3), round(y - dy / d * i * 3),
                        round(x - dx / d * i * 3), round(y - dy / d * i * 3), (*GREEN_LIGHT, 200 - i * 34))
        if self.wave is not None:                          # the spreading light
            wx, wy, t = self.wave
            x0, y0 = self._to_canvas(game, wx, wy)
            r = WAVE_RADIUS * (t / 0.8) ** 0.6 * WIDTH / game.view_w / px.K
            alpha = round(220 * max(0., 1 - t / 0.8))
            for k in range(48):
                a = k / 48 * 2 * pi
                x, y = round(x0 + cos(a) * r), round(y0 + sin(a) * r * 0.6)
                px.rect(x - 1, y - 1, x + 1, y + 1, (*GREEN_LIGHT, alpha))
        flash = self.clock - (self.level_at + LEVEL_FREEZE)   # the light goes out: a pale flash
        if 0 <= flash < LEVEL_FLASH:
            px.rect(0, 0, 639, 359, (255, 250, 230, round(LEVEL_FLASH_A * (1 - flash / LEVEL_FLASH))))
        self.draw_bar(game)
        if self.adren > 0 and not (getattr(game, "horde", False) and game.hero.hp > 50):   # 아드레날린: the edge beats
            beat = abs(sin((self.clock - self.adren_at) * pi * 2.2))
            a = round(150 * beat * min(1.0, self.adren / 0.5))
            for k in range(4):
                px.frame(k, k, 639 - k, 359 - k, (200, 40, 36, a * (4 - k) // 4))
        if GUN:
            self.draw_slots(game)
        elif MUTATION and self.picked:                     # 임시: the cards taken, small, top right
            for i, key in enumerate(self.picked):
                px.text(634, 22 + i * 11, CARDS[key]["name"], DIM, anchor="r")
        # the reload is shown by hud.draw_cursor_ammo's red ring now (2026-11-28); draw_reload kept unused
        if self.choice is not None and self.freeze <= 0:
            self.draw_cards(game)
        else:
            self.draw_fly(game)

    def draw_slots(self, game):
        """The four part slots and the rounds above the weapon plate (hud.draw_status): a short
        initial in each fitted slot; it flashes orange the moment a part goes in ("딸깍")."""
        if "shot" not in game.hero.weapon or getattr(game, "horde", False):
            return
        import hud                                    # 2026-12-01: inside the gun plate, bottom right
        gl, gt, gr, gb = hud.gun_rect(game)
        x, y = gl + 6, gt + 4
        lit = self.clock - self.fitted_at < 0.25
        for i, (slot, label) in enumerate(SLOTS):
            l = x + i * 22
            if lit and key_fitted(self, slot):
                y_slot = y + 1                        # 끼울 때 칸이 한 번 눌림
            else:
                y_slot = y
            key = self.slots[slot]
            px.rect(l, y_slot, l + 19, y_slot + 12, PLATE)   # 12: the 11px icon inside the frame
            hov = self.choice[self.hover] if self.choice and self.hover is not None and self.hover < len(self.choice) else None
            blink = hov is not None and GUN_CARDS[hov].get("slot") == slot and key and int(self.clock * 6) % 2 == 0
            px.frame(l, y_slot, l + 19, y_slot + 12, ORANGE if blink or (lit and key and GUN_CARDS[key]["slot"] == slot) else PLATE_EDGE)
            if not (key and icon(key, 11, l + 4, y_slot + 1)):
                px.text(l + 10, y_slot, GUN_CARDS[key]["name"][:2] if key else label[:1], PAPER if key else DIM, anchor="m")
        name, colour = AMMO[self.kind]
        l = x + 4 * 22 + 2
        if icon(self.kind, 11, l, y + 1):
            px.text(l + 13, y, name, colour)
        else:
            px.rect(l, y + 2, l + 3, y + 9, colour)
            px.text(l + 6, y, name, colour)

    def draw_bar(self, game):
        """Experience: a ticked bar at the top (ART_BIBLE 6 막대), the level beside it."""
        if getattr(game, "horde", False):             # 뱀서 모드: 화면 맨 위를 가로지르는 경험치 막대
            share = min(1.0, self.xp / self.need())
            px.rect(0, 0, 639, 3, (24, 18, 12))
            if share > 0:
                px.rect(0, 0, round(639 * share), 3, GREEN_LIGHT if share >= 0.97 else GREEN)
            px.text(210, 10, f"레벨 {self.level + 1}", PAPER, bold=True, anchor="r")
            return
        import hud                                    # 2026-12-01: a thin bar along the body plate's foot
        bl, bt, br, bb = hud.body_rect(game)
        ticks = 30
        l, t = bl + 6, bb - 6
        share = self.xp / self.need()
        full = share >= 0.97 and int(self.clock * 6) % 2      # 가득: 레벨업 직전 깜빡
        for i in range(ticks):
            x = l + i * 3
            on = (i + .5) / ticks <= share
            px.rect(x, t, x + 1, t + 1, GREEN_LIGHT if on and full else GREEN if on else (26, 32, 38))
        px.text(br - 4, bb - 12, f"Lv{self.level + 1}", PAPER, anchor="r")

    def draw_reload(self, game):
        """The reload beside the sight (ART_BIBLE 7): a filling row of ticks."""
        if self.reload is None or game.aim[0] is None or "shot" not in game.hero.weapon:
            return
        x, y = round(game.aim[0] / px.K) + 9, round(game.aim[1] / px.K) + 6
        share = 1 - self.reload / self.reload_time()
        for i in range(8):
            px.rect(x + i * 3, y + 6, x + i * 3 + 1, y + 8, (170, 104, 40) if (i + .5) / 8 <= share else (40, 44, 50))
        px.text(x, y - 3, "장전", (190, 160, 120))

    CARD_W, CARD_H, CARD_GAP = 150, 96, 14

    def card_rects(self):
        """Canvas rects of the bench columns (where a click picks), in order."""
        n = len(self.choice or ())
        total = n * BENCH_COL + (n - 1) * BENCH_GAP
        l0 = 320 - total // 2
        t, b = BENCH_TOP + 22, BENCH_TOP + 22 + 66 + self.tag_height()
        return [(l0 + i * (BENCH_COL + BENCH_GAP), t, l0 + i * (BENCH_COL + BENCH_GAP) + BENCH_COL - 1, b) for i in range(n)]

    def card_turn(self, i):
        """0 before part i is set on the bench, 0..1 while it drops, 1 once down."""
        if self.cards_at is None:
            return 1.0
        t = self.clock - self.cards_at - BENCH_RISE - i * PLACE_GAP
        return max(0.0, min(1.0, t / PLACE_TIME)) if t > 0 else 0.0

    def card_at(self, sx, sy):
        cx, cy = px.to_canvas(sx, sy)
        for i, (l, t, r, b) in enumerate(self.card_rects()):
            if l <= cx <= r and t <= cy <= b:
                return i
        return None

    def tag_lines(self, key):
        """[(text, colour, bold)] on a part's tag: name (+n), one effect, one downside (wrapped)."""
        card = CARDS[key]
        w = BENCH_COL - 8 - 2 * TAG_PAD
        name = card["name"]
        effect, down = (card["text"][0].split(" / ") + [""])[:2] if GUN else (card["text"][min(self.taken[key], len(card["text"]) - 1)], "")
        if GUN and "slot" in card and self.slots[card["slot"]] == key:
            name, effect, down = f"{name} +{self.taken[key]}", "효과 절반만큼 더", ""
        out = [(ln, PAPER, True) for ln in wrap(name, w, True)]
        out += [(ln, PAPER, False) for ln in wrap(effect, w)]
        out += [(ln, DOWN_C, False) for ln in wrap(down, w)] if down else []
        return out

    def tag_height(self):
        return 2 * TAG_PAD + LINE_H * max((len(self.tag_lines(k)) for k in self.choice or ()), default=1)

    def part_at(self, i):
        """Canvas top-left of part i's 48px picture on the bench."""
        l, t, r, b = self.card_rects()[i]
        return (l + r) // 2 - 24, t + 6

    def slot_at(self, game, key):
        """Canvas top-left of the HUD gun-plate cell the part goes into."""
        import hud
        gl, gt, _, _ = hud.gun_rect(game)
        card = GUN_CARDS[key]
        i = [s for s, _ in SLOTS].index(card["slot"]) if "slot" in card else 4
        return gl + 6 + i * 22 + (4 if i < 4 else 2), gt + 5

    def draw_cards(self, game):
        """레벨업 작업대 (UI_DESIGN_SPEC 5-2): the bench rises, three parts set down one by one, each
        with a tag (name / effect / downside). Hover lifts the part 2 px, edges it orange, sways the tag."""
        px.rect(0, 0, 639, 359, (12, 14, 18, 150))
        if not self.choice:
            px.text(320, 140, "다 골랐다: 체력 +20 (클릭)", PAPER, anchor="m")
            return
        rects = self.card_rects()
        rise = 1 - min(1.0, (self.clock - self.cards_at) / BENCH_RISE) if self.cards_at is not None else 0
        dy = round(rise * 240)
        bl, bt, br, bb = rects[0][0] - 12, BENCH_TOP - 4, rects[-1][2] + 12, rects[0][3] + 24
        import ui
        self.bench_rect = (bl, bt + dy, br, bb + dy)
        px.rect(bl, bt + dy, br, bb + dy, BENCH_C)
        ui.frame9(bl, bt + dy, br, bb + dy)
        title = f"── 레벨 {self.level + 1}! 하나 고르세요 ──" if getattr(game, "horde", False) else "── 부품을 하나 고르세요 ──"
        px.text(320, bt + dy + 6, title, PAPER, bold=True, anchor="m")
        if game.aim[0] is not None:
            self.hover = self.card_at(*game.aim)
        self.drawn_text = []                               # checks: every text box on the bench
        th = self.tag_height()
        for i, ((l, t, r, b), key) in enumerate(zip(rects, self.choice)):
            p = self.card_turn(i)
            if p <= 0:
                continue
            hot = i == self.hover and self.clock - self.cards_at >= BENCH_INTRO
            ix, iy = self.part_at(i)
            iy += dy - round((1 - p) * 14) - (2 if hot else 0)
            if not icon(key, 24, ix, iy, 2):
                px.rect(ix, iy, ix + 47, iy + 47, PLATE)
                px.frame(ix, iy, ix + 47, iy + 47, PLATE_EDGE)   # 그림 없는 카드: 이름 첫 두 글자
                px.text(ix + 24, iy + 12, CARDS[key]["name"].replace(" ", "")[:2], ORANGE, bold=True, anchor="m", scale=2)
            if hot:
                px.frame(ix - 2, iy - 2, ix + 49, iy + 49, ORANGE)
            sway = round(sin((self.clock - self.cards_at) * 18)) if hot else 0
            tl, tt, tr, tb = l + 4 + sway, t + 60 + dy, r - 4 + sway, t + 60 + dy + th
            px.rect(tl, tt, tr, tb, PLATE)
            px.frame(tl, tt, tr, tb, ORANGE if hot else PLATE_EDGE)
            for k, (line, colour, bold) in enumerate(self.tag_lines(key)):
                y = tt + TAG_PAD + k * LINE_H
                c = ORANGE if (hot and k == 0) else colour
                px.text((tl + tr) // 2, y, line, c, bold=bold, anchor="m")
                w = px.width(line, bold)
                self.drawn_text.append(((tl + tr) // 2 - w // 2, y, (tl + tr) // 2 - w // 2 + w - 1, y + 12, (tl, tt, tr, tb), line))
            px.text((l + r) // 2, tb + 4, f"[{i + 1}]", DIM, anchor="m")

    def draw_fly(self, game):
        """The picked part flying into its HUD cell, then the bench going down."""
        if self.fly is not None:
            key, at, (x0, y0), (x1, y1) = self.fly
            t = (self.clock - at) / FLY_TIME
            if t >= 1:
                self.fly = None
            else:
                e = 1 - (1 - t) ** 2
                size = 24 if t < .5 else 11
                icon(key, size, round(x0 + (x1 - x0) * e), round(y0 + (y1 - y0) * e))
        t = (self.clock - self.closed_at) / BENCH_DROP
        if 0 <= t < 1 and not getattr(game, "menu_open", False) and getattr(self, "bench_rect", None):
            l, tp, r, b = self.bench_rect
            d = round(t * 240)
            px.rect(l, tp + d, r, b + d, BENCH_C)
