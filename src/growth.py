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
LEVEL_FREEZE = 0.35          # s the world stands while the light spreads, before the cards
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
MUTATION = True
MUTATIONS = {
    "last":   {"name": "마지막 한 발", "max": 1, "text": ("탄창 마지막 탄은 몸통 한 발에 처치",)},
    "adren":  {"name": "아드레날린", "max": 1, "text": ("맞으면 3초간 즉시 장전·이동 +20%",)},
    "exec":   {"name": "처형", "max": 1, "text": ("칼로 처치하면 주변 좀비가 비틀",)},
    "price":  {"name": "피의 대가", "max": 1, "cost": True, "text": ("좀비 몸통 3발 / 받는 피해 21%",)},
    "echo":   {"name": "메아리 탄", "max": 1, "text": ("장전 직후 3발 관통",)},
}
CARDS = {**CARDS_OLD, **MUTATIONS}    # every key known (taken, names); pool() is what is dealt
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
    return MUTATIONS if MUTATION else CARDS_OLD

# colours (ART_BIBLE 2: 피폭 초록 for the crystals only, orange is the one UI accent)
GREEN_DARK, GREEN, GREEN_LIGHT = (78, 122, 42), (155, 209, 58), (216, 246, 89)
PLATE, PLATE_EDGE, PLATE_LIT, RIVET = (38, 45, 53), (82, 92, 102), (110, 119, 128), (140, 148, 155)
PAPER, ORANGE, DIM = (230, 224, 210), (242, 181, 68), (140, 148, 155)

_BASE = {k: copy.deepcopy(weapons.WEAPONS[k]) for k in ("pistol", "machete")}


class Crystal:
    def __init__(self, x, y):
        a = random.uniform(-pi, pi)
        self.x, self.y = x + cos(a) * 4, y + sin(a) * 3
        self.vx, self.vy = cos(a) * 40, sin(a) * 30        # a little hop out of the body
        self.age = 0.0
        self.pull = 0.0                                    # > 0 while flying to the hero
        self.taken = False


class Growth:
    """One run's experience, cards and magazine (kept on the game as game.growth)."""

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
        self.reloaded = 0              # reloads finished (checks)
        self.adren = 0.0               # s of 아드레날린 left
        self.adren_at = -9.0
        self.echo = 0                  # 메아리 탄 shots left
        self.instant_reloads = 0       # checks

    def has(self, key):
        return self.taken.get(key, 0) > 0

    # ---- numbers ----
    def need(self):
        if MUTATION:
            return int(round(TRIAL_XP_FIRST + TRIAL_XP_STEP * self.level))
        return int(round(XP_FIRST + XP_STEP * self.level))

    def mag(self):
        return MAG[self.taken["mag"]]

    def reload_time(self):
        return RELOAD_TIME * (1 - RELOAD_CUT * self.taken["reload"])

    def pierce(self):
        return self.taken["pierce"]

    def apply(self, game):
        """Write the cards into this run's gun table and the hero."""
        gun, base = weapons.WEAPONS["pistol"], _BASE["pistol"]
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
            return
        if self.choice is not None:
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
            if c.pull <= 0 and d <= MAGNET and not hero.dead:
                c.pull = PULL
            if c.pull > 0:
                c.pull += PULL_GAIN * dt
                step = min(d, c.pull * dt)
                c.x += dx / (d or 1) * step
                c.y += dy / (d or 1) * step
                if d - step <= GRAB:
                    c.taken = True
                    self.xp += CRYSTAL_VALUE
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
                self.reload = self.reload_time()
                game.sounds.play("grab", 0.5)              # the empty magazine comes out
                if self.adren > 0:                         # 아드레날린: done at once
                    self.reload = 0.0
                    self.instant_reloads += 1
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
        open_ = [k for k, c in pool().items() if self.taken[k] < c["max"]]
        if not open_:
            return []
        random.shuffle(open_)
        hand = open_[:3]
        if self.level == 1 and not MUTATION and FIRST_CARD in open_ and FIRST_CARD not in hand:
            hand[0] = FIRST_CARD
        return hand

    def pick(self, game, i):
        if self.choice is None or self.freeze > 0:
            return False
        if not self.choice:                                # nothing left to take: a bandage of health
            game.hero.hp = min(100.0, game.hero.hp + 20)
        elif not 0 <= i < len(self.choice):
            return False
        else:
            key = self.choice[i]
            self.taken[key] += 1
            self.picked.append(key)
            if key == "mag":
                game.ammo = self.mag()                     # the bigger magazine comes full
                self.reload = None
            self.apply(game)
            game.message = CARDS[key]["name"] if MUTATION else f"{CARDS[key]['name']} {self.taken[key]}단계"
        self.choice = None
        game.sounds.play("dry", 1.0)                       # 철컥
        game.sounds.play("pickup", 0.5)
        return True

    @property
    def paused(self):
        return self.freeze > 0 or self.choice is not None

    # ---- drawing ----
    def draw_ground(self, cx, cy):
        """Crystals on the world canvas (world units, 1 dot px = 1/DOT)."""
        from settings import DOT
        u = 1 / DOT
        for c in self.crystals:
            if c.age > CRYSTAL_LIFE - CRYSTAL_BLINK and int(c.age * 8) % 2:
                continue                                   # fading: blinks
            bob = 1 if int(c.age * 3) % 2 else 0
            x = round((c.x - cx) * DOT) / DOT
            y = round((c.y - cy) * DOT + bob) / DOT
            pico2d.draw_rectangle(x - u, y - 2 * u, x + 2 * u - .01, y - u - .01, 27, 32, 38, filled=True)   # shadow
            for dx, dy, w, h, col in ((0, 0, 1, 5, GREEN_DARK), (-1, 1, 3, 3, GREEN), (0, 2, 1, 2, GREEN_LIGHT)):
                pico2d.draw_rectangle(x + dx * u, y + dy * u, x + (dx + w) * u - .01, y + (dy + h) * u - .01, *col, filled=True)

    def _to_canvas(self, game, x, y):
        sx = (x - game.cam[0]) * WIDTH / game.view_w
        sy = HEIGHT - (y - game.cam[1]) * HEIGHT / game.view_h
        return sx / px.K, sy / px.K

    def draw_screen(self, game):
        """Over the dark: crystal glow, the light ring, the XP bar, the reload, the cards."""
        from mood_fx import night_amount
        night = night_amount(game.daylight.light)
        for c in self.crystals:                            # glow: they shine in the dark
            x, y = self._to_canvas(game, c.x, c.y + 3)
            a = round(40 + 140 * night)
            px.rect(round(x) - 2, round(y) - 2, round(x) + 2, round(y) + 2, (*GREEN, a // 3))
            px.rect(round(x) - 1, round(y) - 1, round(x) + 1, round(y) + 1, (*GREEN, a // 2))
            px.rect(round(x), round(y) - 1, round(x), round(y), (*GREEN_LIGHT, a))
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
        if self.adren > 0:                                 # 아드레날린: the screen edge beats
            beat = abs(sin((self.clock - self.adren_at) * pi * 2.2))
            a = round(150 * beat * min(1.0, self.adren / 0.5))
            for k in range(4):
                px.frame(k, k, 639 - k, 359 - k, (200, 40, 36, a * (4 - k) // 4))
        if MUTATION and self.picked:                       # 임시: the cards taken, small, top right
            for i, key in enumerate(self.picked):
                px.text(634, 22 + i * 11, CARDS[key]["name"], DIM, anchor="r")
        # the reload is shown by hud.draw_cursor_ammo's red ring now (2026-11-28); draw_reload kept unused
        if self.choice is not None and self.freeze <= 0:
            self.draw_cards(game)

    def draw_bar(self, game):
        """Experience: a ticked bar at the top (ART_BIBLE 6 막대), the level beside it."""
        ticks = 30
        l, t = 320 - ticks * 3 // 2 - 18, 4
        px.rect(l - 3, t - 2, l + ticks * 3 + 30, t + 7, PLATE)
        px.frame(l - 3, t - 2, l + ticks * 3 + 30, t + 7, PLATE_EDGE)
        share = self.xp / self.need()
        for i in range(ticks):
            x = l + i * 3
            px.rect(x, t, x + 1, t + 4, GREEN if (i + .5) / ticks <= share else (26, 32, 38))
        px.text(l + ticks * 3 + 6, t - 3, f"Lv{self.level + 1}", PAPER)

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
        n = len(self.choice or ())
        total = n * self.CARD_W + (n - 1) * self.CARD_GAP
        l0, t = 320 - total // 2, 132
        return [(l0 + i * (self.CARD_W + self.CARD_GAP), t, l0 + i * (self.CARD_W + self.CARD_GAP) + self.CARD_W, t + self.CARD_H)
                for i in range(n)]

    def card_turn(self, i):
        """0 before card i is dealt, 0..1 while it turns over, 1 once face up."""
        if self.cards_at is None:
            return 1.0
        t = self.clock - self.cards_at - i * CARD_STAGGER
        return max(0.0, min(1.0, t / CARD_FLIP)) if t > 0 else 0.0

    def card_at(self, sx, sy):
        cx, cy = px.to_canvas(sx, sy)
        for i, (l, t, r, b) in enumerate(self.card_rects()):
            if l <= cx <= r and t <= cy <= b:
                return i
        return None

    def draw_cards(self, game):
        px.rect(0, 0, 639, 359, (12, 14, 18, 150))
        px.text(320, 104, f"레벨 {self.level + 1} — 하나 고르기", PAPER, bold=True, anchor="m")
        if not self.choice:
            px.text(320, 140, "다 골랐다: 체력 +20 (클릭)", PAPER, anchor="m")
            return
        if game.aim[0] is not None:
            self.hover = self.card_at(*game.aim)
        for i, ((l, t, r, b), key) in enumerate(zip(self.card_rects(), self.choice)):
            turn = self.card_turn(i)
            if turn <= 0:
                continue                                   # not dealt yet (손맛 ②: one after another)
            if turn < 1:                                   # turning over: narrows, back -> face
                half = max(1, round((r - l) / 2 * abs(cos(pi * turn))))
                mid = (l + r) // 2
                px.rect(mid - half, t, mid + half, b, PLATE_EDGE if turn < .5 else PLATE)
                px.frame(mid - half, t, mid + half, b, ORANGE if turn < .5 else PLATE_EDGE)
                continue
            card, lv = CARDS[key], self.taken[key]
            px.rect(l, t, r, b, PLATE)
            px.frame(l, t, r, b, ORANGE if i == self.hover else COST_RED if card.get("cost") else PLATE_EDGE)
            if card.get("cost"):                           # 대가 카드: a torn edge (임시)
                for x in range(l, r, 6):
                    d = 2 + (x * 7 % 5)
                    px.rect(x, t, x + 2, t + d // 2, (12, 14, 18))
                    px.rect(x + 3, b - d // 2, x + 5, b, (12, 14, 18))
            if i == self.hover:
                px.frame(l + 1, t + 1, r - 1, b - 1, ORANGE)
            px.rect(l + 2, t + 2, r - 2, t + 2, PLATE_LIT)
            for cx, cy in ((l + 3, t + 4), (r - 4, t + 4), (l + 3, b - 4), (r - 4, b - 4)):
                px.rect(cx, cy, cx + 1, cy + 1, RIVET)
            px.text((l + r) // 2, t + 10, card["name"], ORANGE if i == self.hover else PAPER, bold=True, anchor="m")
            for k in range(card["max"] if card["max"] > 1 else 0):   # level marks: taken filled, next orange
                x = (l + r) // 2 - card["max"] * 5 + k * 10
                col = PAPER if k < lv else ORANGE if k == lv else (60, 66, 74)
                px.rect(x, t + 30, x + 6, t + 34, col)
            px.text((l + r) // 2, t + 44, card["text"][lv], PAPER, anchor="m")
            px.text((l + r) // 2, b - 18, f"[{i + 1}]", DIM, anchor="m")
