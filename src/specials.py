"""특수 좀비와 등장표 (2026-12-11 사용자 "몬스터들도 좀 더 특수한 개체들 다양하게", "점점 강해지는 게 느껴져야").

그림은 종류마다 실루엣이 다르고(tools/map/horde_art.py 의 mon_*), 발밑 고리와 머리 위 표시, 하는 짓으로도 알아본다.
    자폭(주황)  가까이 오면 깜빡이다 터진다. 멀리서 쏘면 주변 좀비가 같이 날아간다.
    돌진(파랑)  빨간 줄로 겨눈 뒤 곧장 달려든다. 줄 밖으로 비키면 된다.
    분열(보라)  쓰러지면 작은 놈 셋이 된다.
    장갑(회색)  몸통은 잘 안 박힌다. 머리를 겨누면 그대로 들어간다.
    엘리트(금색) 크고 질기다. 결정을 쏟고 회복약을 떨어뜨린다."""
import random
from math import cos, hypot, pi, sin

import pico2d

import fast_rects
import zombie_attacks

from settings import DOT

U = 1 / DOT

# horde.KINDS 에 더해진다
KINDS = {
    "bomber":    {"soft": 1.7, "scale": 1.18, "bulk": 1.05, "pace": 1.2, "tint": (255, 196, 150), "gems": 2},
    "charger":   {"soft": 0.65, "scale": 1.36, "bulk": 1.22, "pace": 0.9, "tint": (188, 206, 255), "gems": 4},
    "splitter":  {"soft": 0.55, "scale": 1.34, "bulk": 1.34, "pace": 0.8, "tint": (236, 202, 250), "gems": 3},
    "spawnling": {"soft": 3.2, "scale": 1.18, "bulk": 0.68, "pace": 1.45, "tint": (220, 160, 240), "gems": 1},
    "armored":   {"soft": 0.38, "scale": 1.22, "bulk": 1.18, "pace": 0.75, "tint": (226, 232, 240), "gems": 4},
}

# 등장표: (나오는 때 s, 종류, 나올 몫, 한꺼번에 최대, 알림 제목, 알림 설명)
SCHEDULE = (
    (75.0, "bomber", 0.045, 3, "새 위험: 자폭 좀비", "깜빡이면 물러나라 · 멀리서 쏘면 무리째 터진다"),
    (150.0, "charger", 0.035, 2, "새 위험: 돌진 좀비", "빨간 줄 밖으로 비켜라"),
    (230.0, "splitter", 0.04, 3, "새 위험: 분열 좀비", "쓰러뜨리면 셋으로 갈라진다"),
    (320.0, "armored", 0.04, 3, "새 위험: 장갑 좀비", "몸은 단단하다 · 머리를 겨눠라"),
)
LATE_FROM = 420.0            # 7분부터 후반 압박: 돌진·엘리트를 더 자주
LATE_BOOST = {"charger": 1.0, "bomber": 0.5, "splitter": 0.5, "armored": 0.6}
GROW = 600.0              # s마다 몫이 처음만큼 더해진다
ARMOR_BODY = 0.45         # 장갑: 머리가 아니면 이만큼만
ELITE_FROM, ELITE_EVERY = 110.0, (65.0, 45.0)     # 첫 엘리트, 간격(처음 → 10분)
ELITE_TOUGH, ELITE_SCALE, ELITE_GEMS = 3.0, 1.16, 8
ELITE_KINDS = ("walker", "runner", "bomber", "charger", "splitter", "armored")

FUSE_NEAR, FUSE_TIME = 48, 0.95
BLAST_R, BLAST_HURT, BLAST_SHARE = 62, 3, 2.0       # HURT 는 반 칸 수 (3 = 하트 1칸 반)
CHARGE_NEAR, CHARGE_AIM, CHARGE_TIME, CHARGE_SPEED, CHARGE_REST = 330, 0.9, 1.0, 360, 5.0
CHARGE_HURT = 4           # 반 칸 수
CHARGE_STUN = 0.9         # s: 달린 뒤 비틀거린다 (반격할 틈)
SPLIT_INTO = 3


class Specials:
    def __init__(self):
        self.told = set()
        self.elite_at = ELITE_FROM
        self.blasts = 0            # 점검용
        self.charges = 0
        self.splits = 0
        self.elites = 0

    def pick(self, game, t):
        """이번에 나올 놈이 특수 종류면 그 이름, 아니면 None."""
        roll = random.random()
        late = max(0.0, min(1.0, (t - LATE_FROM) / 180.0))
        for since, kind, share, most, _, _ in SCHEDULE:
            if t < since:
                continue
            share *= (1 + (t - since) / GROW) * (1 + LATE_BOOST.get(kind, 0.3) * late)
            if roll < share:
                if sum(1 for z in game.zombies if z.alive and getattr(z, "kind", "") == kind) < most:
                    return kind
                return None
            roll -= share
        return None

    def schedule(self, game):
        """때가 되면 새 종류를 알리고 바로 몇 놈 보낸다. 엘리트도 여기서."""
        t = game.clock
        waves = game.spawner
        if waves.boss is not None:
            return
        for since, kind, _, _, title, sub in SCHEDULE:
            if since <= t < since + 20 and kind not in self.told:
                self.told.add(kind)
                game.big_news(title, sub, colour=(255, 150, 90), urgent=True)
                game.sounds.play("ai_infected_scream", 0.7)
                a = random.uniform(-pi, pi)
                for _ in range(2):
                    waves.make(game, *waves.spot(game, a, 0.25), kind=kind)
                game.edge_warn = [a, 0.0]
        if t >= self.elite_at:
            self.elite_at = (t + ELITE_EVERY[0] + (ELITE_EVERY[1] - ELITE_EVERY[0]) * min(1.0, t / 600)
                             - 14.0 * max(0.0, min(1.0, (t - LATE_FROM) / 180.0)))
            kinds = ["walker", "runner"] + [k for since, k, *_ in SCHEDULE if t >= since]
            a = random.uniform(-pi, pi)
            self.make_elite(game, waves.make(game, *waves.spot(game, a, 0.2), kind=random.choice(kinds)))
            if self.elites == 1:
                game.big_news("금색 테두리: 엘리트", "질기지만 결정을 쏟고 회복약을 준다")
            game.edge_warn = [a, 0.0]

    def make_elite(self, game, z):
        z.elite = True
        z.soft /= ELITE_TOUGH
        z.scale *= ELITE_SCALE
        z.bulk = getattr(z, "bulk", 1.0) * ELITE_SCALE
        z.gems = z.gems + ELITE_GEMS
        self.elites += 1

    def update(self, game, dt):
        self.schedule(game)
        hero = game.hero
        for z in list(game.zombies):
            if not z.alive:
                continue
            kind = getattr(z, "kind", "")
            if kind == "bomber":
                self.bomber(game, z, dt, hypot(z.x - hero.x, z.y - hero.y))
            elif kind == "charger":
                self.charger(game, z, dt, hypot(z.x - hero.x, z.y - hero.y))

    def bomber(self, game, z, dt, d):
        fuse = getattr(z, "fuse", None)
        if fuse is None:
            if d < FUSE_NEAR and not game.hero.dead:
                z.fuse = FUSE_TIME
                z.walk_pace, z.pace = z.pace, 0.0
                game.sounds.play("warn", 0.8, at=(z.x, z.y))
            return
        z.fuse = fuse - dt
        gone = FUSE_TIME - z.fuse
        z.flash = 0.05 if int(gone * (7 + 14 * gone)) % 2 == 0 else 0.0      # 점점 빠르게 번쩍
        if z.fuse <= 0:
            z.kill(0, 1)
            game.kills += 1
            self.explode(game, z)
            if game.growth is not None:
                game.growth.drop(z)

    def explode(self, game, z):
        self.blasts += 1
        hero = game.hero
        game.explode(z.x, z.y, BLAST_R, BLAST_SHARE)
        if hypot(hero.x - z.x, hero.y - z.y) < BLAST_R:
            self.hurt_hero(game, z, BLAST_HURT, "자폭 좀비에게 휘말렸다")

    def charger(self, game, z, dt, d):
        hero = game.hero
        z.charge_rest = max(0.0, getattr(z, "charge_rest", 1.0) - dt)
        phase = getattr(z, "phase", None)
        if phase is None:
            if z.charge_rest <= 0 and 70 < d < CHARGE_NEAR and z.state == "chase" and not hero.dead:
                z.phase = ["aim", CHARGE_AIM, (hero.x - z.x) / d, (hero.y - z.y) / d]
                z.walk_pace, z.pace = z.pace, 0.0
                game.sounds.play("alert", 0.7, at=(z.x, z.y))
            return
        phase[1] -= dt
        if phase[0] == "aim":
            z.flash = 0.04 if phase[1] < 0.2 else 0.0
            if phase[1] <= 0:
                phase[0], phase[1] = "run", CHARGE_TIME
                z.charge_hit = False
                self.charges += 1
        elif phase[0] == "stun":
            if phase[1] <= 0:
                z.phase, z.pace, z.charge_rest = None, z.walk_pace, CHARGE_REST
        else:
            z.x += phase[2] * CHARGE_SPEED * dt
            z.y += phase[3] * CHARGE_SPEED * dt
            if not z.charge_hit and hypot(z.x - hero.x, z.y - hero.y) < 22:
                z.charge_hit = True
                self.hurt_hero(game, z, CHARGE_HURT, "돌진 좀비에게 치였다")
            if phase[1] <= 0:
                phase[0], phase[1] = "stun", CHARGE_STUN
                game.juice.burst(z.x, z.y + 6, 12, ((150, 128, 100), (200, 176, 140)), 130, 1.2)

    def hurt_hero(self, game, z, halves, cause):
        zombie_attacks.hurt_hero(game, halves, z, cause)

    def killed(self, game, z):
        kind = getattr(z, "kind", "")
        if kind == "bomber":
            self.explode(game, z)
        elif kind == "splitter":
            self.splits += 1
            for i in range(SPLIT_INTO):
                a = i / SPLIT_INTO * 2 * pi + random.uniform(-0.4, 0.4)
                game.spawner.make(game, z.x + cos(a) * 26, z.y + sin(a) * 18, kind="spawnling")
            game.juice.burst(z.x, z.y + 24, 26, ((220, 150, 250), (150, 80, 190), (240, 220, 255)), 190, 1.5)
        if getattr(z, "elite", False):
            game.heals.append([z.x, z.y, 0.0])
            game.juice.rings.append([z.x, z.y + 10, 0.0, 70, (255, 210, 70), 0.4])
            game.juice.burst(z.x, z.y + 30, 30, ((255, 214, 80), (255, 244, 200)), 230, 1.7)
            game.sounds.play("combo_big", 0.8)

    # ---- 그리기 ----
    def draw_ground(self, game, cx, cy):
        """발밑 고리와 돌진 예고선 (좀비보다 먼저)."""
        for z in game.zombies:
            if not z.alive:
                continue
            kind = getattr(z, "kind", "")
            elite = getattr(z, "elite", False)
            x, y = z.x - cx, z.y - cy
            if not (-80 < x < game.view_w + 80 and -80 < y < game.view_h + 80):
                continue
            s = getattr(z, "scale", 1.0)
            colour = ((255, 208, 60) if elite else
                      {"bomber": (255, 140, 40), "charger": (90, 150, 255), "splitter": (200, 110, 245),
                       "armored": (190, 205, 220)}.get(kind))
            if colour:
                ring(x, y, 17 * s, colour, 3.0 if elite else 2.2)
                if elite:
                    ring(x, y, 22 * s, (255, 244, 190), 1.4)
            phase = getattr(z, "phase", None)
            if phase and phase[0] == "aim":
                reach = CHARGE_SPEED * CHARGE_TIME
                for i in range(4, int(reach / 4)):
                    px_, py_ = x + phase[2] * i * 4, y + phase[3] * i * 4
                    pico2d.draw_rectangle(px_ - 5, py_ - 3, px_ + 5, py_ + 3, 255, 60, 40, 55, filled=True)
                    pico2d.draw_rectangle(px_ - 2, py_ - 1.2, px_ + 2, py_ + 1.2, 255, 130, 90, 150, filled=True)
            if getattr(z, "fuse", None) is not None:
                ring(x, y, BLAST_R * (1 - max(0.0, z.fuse) / FUSE_TIME), (255, 90, 40), 2.0)
                ring(x, y, BLAST_R, (255, 150, 60), 1.4)

    def draw(self, game, cx, cy):
        """머리 위 표시 (좀비보다 나중에)."""
        for z in game.zombies:
            if not z.alive:
                continue
            kind = getattr(z, "kind", "")
            elite = getattr(z, "elite", False)
            if kind not in ("bomber", "armored") and not elite:
                continue
            s = getattr(z, "scale", 1.0)
            x, y = z.x - cx, z.y - cy + 54 * s
            if elite:                       # 남은 체력
                share = max(0.0, min(1.0, z.health / z.full_health))
                w = 17 * s
                pico2d.draw_rectangle(x - w - U, y + 5 - U, x + w + U, y + 9 + U, 20, 14, 8, 255, filled=True)
                pico2d.draw_rectangle(x - w, y + 5, x - w + 2 * w * share, y + 9, 255, 200, 50, 255, filled=True)
            if kind == "bomber":                    # 깜빡이는 폭탄: 검은 알 + 주황/노랑 불
                on = int(game.clock * (14 if getattr(z, "fuse", None) is not None else 4)) % 2 == 0
                blob(x, y + 4, 8.0, (20, 8, 4))
                blob(x, y + 4, 5.5, (255, 226, 70) if on else (255, 110, 30))
                blob(x + 6 * U, y + 4 + 9 * U, 2.2, (255, 250, 220) if on else (255, 150, 40))
            elif kind == "armored":                 # 방패 모양: 검은 테두리 + 밝은 속
                for grow, colour in ((2.0, (16, 20, 28)), (0.0, (214, 232, 250))):
                    for dy, w in ((6, 8), (3, 8), (0, 8), (-3, 6), (-6, 4), (-9, 2)):
                        pico2d.draw_rectangle(x - (w + grow) * U, y + 4 + (dy - grow) * U,
                                              x + (w + grow) * U, y + 4 + (dy + 3 + grow) * U, *colour, 255, filled=True)
                pico2d.draw_rectangle(x - 1.5 * U, y + 4 - 6 * U, x + 1.5 * U, y + 4 + 8 * U, 80, 110, 150, 255,
                                      filled=True)


def blob(x, y, r, colour):
    """모서리를 깎은 둥근 점."""
    for w, h in ((r, r * 0.55), (r * 0.55, r), (r * 0.82, r * 0.82)):
        pico2d.draw_rectangle(x - w * U, y - h * U, x + w * U, y + h * U, *colour, 255, filled=True)


def ring(x, y, r, colour, size):
    n = max(14, int(r * 0.9))
    d = size * U
    points = [(x + cos(i / n * 2 * pi) * r, y + sin(i / n * 2 * pi) * r * 0.55) for i in range(n)]
    fast_rects.fill([(a - d, b - d, a + d, b + d) for a, b in points], *colour, 235)
