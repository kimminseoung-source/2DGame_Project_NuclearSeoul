"""벌판 모드의 손맛: 총구 불꽃, 맞은 불똥, 터지는 조각, 충격파, 레벨업 빛, 짧은 멈칫과 흔들림.
(2026-12-10 사용자 "전체적으로 게임의 쥬시가 더 필요". 근거: docs/research/INDIE_POLISH_2026-12-10.md 9번,
작은 되먹임을 겹쳐 쌓고 흔들림은 짧게.)"""
import random
from math import atan2, cos, hypot, pi, sin

import pico2d

import fast_rects
import pixel_ui as px
from settings import DOT

FLASH_LIFE = 0.07          # s: 총구 불꽃
TRACER_LIFE = 0.065        # s: 총알이 지나간 굵은 빛줄기
IMPACT_LIFE = 0.09         # s: 맞은 자리의 흰 번쩍
MARK_LIFE = 0.2            # s: 쓰러뜨렸다는 X 표시
SPARK_LIFE = 0.16
SHARD_LIFE = 0.45
RING_LIFE = 0.35
CLEAR_R = 90               # world px: 주인공 둘레 이 안의 효과·숫자·표시는 비친다
CLEAR_A = 0.4
RINGS_MAX = 9              # 한꺼번에 그리는 고리 수
PARTS_MAX = 80            # 한꺼번에 그리는 조각 수 (속도)
U = 1 / DOT                # 캔버스 점 하나의 world 크기
LITTER_LIFE = 3.5          # s: 탄피·살점이 바닥에 남는 시간
LITTER_MAX = 90
COMBO_GAP = 1.4            # s 안에 또 잡으면 연속 처치
COMBO_SHOW = 10            # 이만큼부터 화면에 보인다 (처치 수와 거의 같으면 안 보인다)
COMBO_BIG = (10, 25, 50, 100, 200)
SHAKE_SHARE = 0.2          # 화면 흔들림 세기 (2026-12-10, 12-11 "너무 흔들린다": 두 번 절반 아래로)


# 화력 0..4 = 총 다섯 가지: (바깥 빛, 줄기, 속심). 권총 주황 · 쌍권총 노랑 · 산탄총 빨강 · 관통 소총 청백 · 폭발 소총 분홍
FIRE = (((255, 130, 40), (255, 176, 60), (255, 248, 214)),
        ((255, 190, 20), (255, 226, 60), (255, 255, 225)),
        ((255, 64, 24), (255, 116, 44), (255, 226, 180)),
        ((30, 140, 255), (90, 215, 255), (240, 254, 255)),
        ((255, 36, 130), (255, 104, 176), (255, 232, 244)))
BEAM_LIFE = 0.2            # s: 관통 소총의 굵은 선
PELLET_LIFE = 0.14         # s: 산탄 한 알
SHELL_LIFE = 0.09          # s: 폭발탄이 날아가는 시간


def box(x, y, r, colour, a=255):
    pico2d.draw_rectangle(x - r, y - r, x + r, y + r, *colour, a, filled=True)


def glow(x, y, r, colour, a):
    """둥근 빛 (네모 한 장은 임시 그림처럼 보인다): 가로줄 다섯 개로."""
    for dy, w in ((-0.8, 0.45), (-0.4, 0.85), (0.0, 1.0), (0.4, 0.85), (0.8, 0.45)):
        pico2d.draw_rectangle(x - r * w, y + r * (dy - 0.2), x + r * w, y + r * (dy + 0.2), *colour, a, filled=True)


class Batch:
    """같은 색·진하기의 네모를 모아 한 번에 그린다 (조각이 많으면 하나씩 그리기는 느리다)."""

    def __init__(self):
        self.groups = {}

    def add(self, rect, colour, a=255):
        self.groups.setdefault((colour, min(255, max(0, a)) | 7), []).append(rect)

    def box(self, x, y, r, colour, a=255):
        self.add((x - r, y - r, x + r, y + r), colour, a)

    def flush(self):
        for (colour, a), rects in self.groups.items():
            fast_rects.fill(rects, *colour, a)
        self.groups = {}


class Juice:
    def __init__(self):
        self.shake_on = True
        self.muzzle = None          # [x, y, angle, age]
        self.side_flash = []        # 곁줄기 총구 불꽃 [x, y, angle, age]
        self.tracers = []           # [x0, y0, x1, y1, age]
        self.beams = []             # 관통선 [x0, y0, x1, y1, age]
        self.pellets = []           # 산탄 [x0, y0, x1, y1, age]
        self.shells = []            # 폭발탄 [x0, y0, x1, y1, age]
        self.impacts = []           # [x, y, age, 크기]
        self.marks = []             # 처치 확정 [x, y, age, 크기]
        self.might = 0              # 주인공이 얼마나 세졌나 0..4: 불꽃·빛줄기가 커진다
        self.sparks = []            # [x, y, angle, age]
        self.shards = []            # [x, y, vx, vy, age, colour, size]
        self.rings = []             # [x, y, age, radius, colour, life]
        self.hero_at = None
        self.white = 0.0            # 화면이 번쩍 (남은 s)
        self.white_colour = (255, 244, 214)
        self.litter = []            # 바닥의 탄피·살점 [x, y, vx, vy, 높이, 위속도, age, colour, w, h]
        self.combo, self.combo_left, self.combo_pop = 0, 0.0, 0.0
        self.best_combo = 0
        self.slow, self.slow_share = 0.0, 1.0      # 느린 화면 (보스)
        self.total = 0              # 이번 판의 처치 수
        self.boss_in = 0.0          # 보스 등장 띠
        self.later = []             # 보스가 연달아 터진다 [기다림, x, y]

    # ---- 일어난 일 ----
    def shake(self, game, amp, length, push=None):
        amp *= SHAKE_SHARE
        if self.shake_on and (game.shake <= 0 or amp >= game.shake_amp):
            game.shake, game.shake_amp, game.shake_len, game.shake_dir = length, amp, length, push

    def stop(self, game, secs):
        game.hitstop = max(game.hitstop, secs)

    def shot(self, game, x, y, tx, ty):
        angle = atan2(ty - y, tx - x)
        self.muzzle = [x, y, angle, 0.0]
        line = [x + cos(angle) * 10, y + sin(angle) * 10, tx, ty, 0.0]
        if self.might < 2:                      # 산탄·관통선은 horde.evolved_shot 이 그린다
            self.tracers.append(line)
        elif self.might >= 4:
            self.shells.append(line)
        self.casing(x, y, angle)

    def impact(self, x, y, size=1.0):
        self.impacts.append([x, y, 0.0, size])

    def confirm(self, game, x, y, scale):
        """마지막 한 발: X 표시 + 큰 번쩍 + 낮은 '퍽'."""
        self.marks.append([x, y, 0.0, min(2.0, scale)])
        self.impact(x, y, 1.8 * min(1.6, scale))
        game.sounds.play("kill_thud", 0.55, at=(x, y))

    def casing(self, x, y, angle):
        """탄피: 총 옆으로 튀어 바닥에 잠깐 남는다."""
        side = -1 if cos(angle) > 0 else 1
        self.litter.append([x - cos(angle) * 14, y - 22, side * random.uniform(25, 70), random.uniform(-18, 18),
                            24.0, random.uniform(60, 130), 0.0, (150, 120, 62), 1.1, 0.6])
        del self.litter[:-LITTER_MAX]

    def scraps(self, x, y, count):
        for _ in range(count):
            a, v = random.uniform(-pi, pi), random.uniform(30, 110)
            self.litter.append([x, y, cos(a) * v, sin(a) * v * 0.6, 16.0, random.uniform(40, 120), 0.0,
                                random.choice(((96, 124, 52), (86, 26, 26), (62, 78, 40))),
                                random.uniform(1.2, 2.6), random.uniform(0.8, 1.6)])
        del self.litter[:-LITTER_MAX]

    def count_kill(self, game):
        self.combo = self.combo + 1 if self.combo_left > 0 else 1
        self.combo_left, self.combo_pop = COMBO_GAP, 0.14
        self.best_combo = max(self.best_combo, self.combo)
        if self.combo in COMBO_BIG:
            game.sounds.play("combo_big", 0.7)
            self.combo_pop = 0.4
        elif self.combo >= 3:
            game.sounds.play(f"combo_{min(7, (self.combo - 3) // 2)}", 0.28)

    def boss_arrives(self, game):
        self.boss_in = 2.2
        self.slow, self.slow_share = 1.0, 0.45
        self.white, self.white_colour = 0.3, (190, 20, 16)
        self.shake(game, 7, 0.8)
        game.sounds.play("boss_in", 1.0)

    def hit(self, x, y, angle):
        for _ in range(3):
            self.sparks.append([x, y, angle + random.uniform(-0.9, 0.9), 0.0])

    def burst(self, x, y, count, colours, speed, size=1.0):
        for _ in range(count):
            a, v = random.uniform(-pi, pi), random.uniform(0.35, 1.0) * speed
            self.shards.append([x, y, cos(a) * v, sin(a) * v * 0.75 + speed * 0.35, 0.0,
                                random.choice(colours), random.choice((1.0, 1.5, 2.2)) * size])
        del self.shards[:-PARTS_MAX]

    def kill(self, game, x, y, scale, kind, heavy=False):
        self.burst(x, y, int(14 * scale), ((190, 224, 96), (122, 168, 58), (110, 30, 30), (232, 246, 160)),
                   185 * scale ** 0.5, min(2.0, scale * 1.15))
        self.rings.append([x, y, 0.0, 22 * scale, (236, 250, 190), 0.18])
        self.rings.append([x, y + 8, 0.0, 30 * min(2.0, scale), (255, 255, 255), 0.12])      # 짧은 흰 섬광 링
        self.burst(x, y + 6, 4 + int(3 * min(2.0, scale)), ((255, 255, 255), (240, 246, 255)), 150, 0.9)
        game.sounds.play("pop", min(1.0, 0.4 * scale), at=(x, y))
        self.scraps(x, y - 14 * scale, int(3 + scale * 3))
        self.count_kill(game)
        if heavy and kind != "boss":                 # 큰 놈만: 아주 짧게 멈칫 (화면은 안 흔든다)
            if self.slow <= 0:
                self.slow, self.slow_share = 0.09, 0.15
            self.burst(x, y, 22, ((255, 232, 170), (190, 224, 96), (110, 30, 30)), 260, 1.7)
            self.rings.append([x, y, 0.0, 52, (255, 232, 170), 0.25])
            self.impact(x, y, 3.2)
        elif kind == "boss":
            self.stop(game, 0.35)
            self.shake(game, 8, 0.8)
            self.white, self.white_colour = 0.3, (255, 244, 214)
            self.slow, self.slow_share = 1.4, 0.3
            self.later = [[0.12 + i * 0.16, x + random.uniform(-45, 45), y + random.uniform(-30, 40)] for i in range(6)]
            self.scraps(x, y - 20, 40)
            game.sounds.play("boss_die", 1.0)
            self.burst(x, y, 60, ((255, 214, 120), (190, 224, 96), (255, 244, 214)), 300, 2.0)

    def explosion(self, game, x, y, radius, shake=False):
        self.rings.append([x, y, 0.0, radius * 1.15, (255, 236, 190), RING_LIFE])
        self.rings.append([x, y, -0.07, radius * 0.8, (255, 160, 50), RING_LIFE])
        self.burst(x, y + 8, 26, ((255, 214, 110), (255, 140, 40), (90, 80, 74), (255, 244, 214)), 240, 1.4)
        game.sounds.play("boom", 0.9, at=(x, y))
        if shake:
            self.shake(game, 7, 0.32)

    def levelup(self, game):
        hero = game.hero
        for delay, radius in ((0.0, 70), (-0.08, 110), (-0.16, 150)):
            self.rings.append([hero.x, hero.y + 20, delay, radius, (130, 226, 255), 0.4])
        self.burst(hero.x, hero.y + 20, 30, ((200, 246, 255), (74, 200, 240), (255, 244, 214)), 210, 1.2)
        self.white, self.white_colour = 0.22, (150, 228, 255)
        game.sounds.play("levelup", 0.8)
        for z in game.zombies:                      # 빛에 밀려난다 (숨 돌릴 틈)
            d = hypot(z.x - hero.x, z.y - hero.y)
            if z.alive and 0 < d < 100 and not getattr(z, "heavy", False):
                z.x += (z.x - hero.x) / d * 46
                z.y += (z.y - hero.y) / d * 46

    # ---- 시간 ----
    def update(self, dt):
        if self.muzzle is not None:
            self.muzzle[3] += dt
            if self.muzzle[3] > FLASH_LIFE:
                self.muzzle = None
        for f in self.side_flash:
            f[3] += dt
        self.side_flash = [f for f in self.side_flash if f[3] < FLASH_LIFE]
        for t in self.tracers:
            t[4] += dt
        self.tracers = [t for t in self.tracers if t[4] < TRACER_LIFE]
        for lines, life in ((self.beams, BEAM_LIFE), (self.pellets, PELLET_LIFE), (self.shells, SHELL_LIFE)):
            for t in lines:
                t[4] += dt
            lines[:] = [t for t in lines if t[4] < life]
        for p in self.impacts:
            p[2] += dt
        self.impacts = [p for p in self.impacts if p[2] < IMPACT_LIFE][-30:]
        for m in self.marks:
            m[2] += dt
        self.marks = [m for m in self.marks if m[2] < MARK_LIFE][-20:]
        for s in self.sparks:
            s[3] += dt
        self.sparks = [s for s in self.sparks if s[3] < SPARK_LIFE][-60:]
        for s in self.shards:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[3] -= 520 * dt                        # 떨어진다
            s[2] *= 1 - 2.5 * dt
            s[4] += dt
        self.shards = [s for s in self.shards if s[4] < SHARD_LIFE]
        for r in self.rings:
            r[2] += dt
        self.rings = [r for r in self.rings if r[2] < r[5]]
        for s in self.litter:
            s[6] += dt
            if s[4] > 0:                             # 아직 날아가는 중
                s[0] += s[2] * dt
                s[1] += s[3] * dt
                s[4] += s[5] * dt
                s[5] -= 520 * dt
        self.litter = [s for s in self.litter if s[6] < LITTER_LIFE]
        self.combo_left = max(0.0, self.combo_left - dt)
        self.combo_pop = max(0.0, self.combo_pop - dt)
        self.boss_in = max(0.0, self.boss_in - dt)
        self.white = max(0.0, self.white - dt)

    def update_later(self, game, dt):
        for b in self.later:
            b[0] -= dt
        for _, x, y in [b for b in self.later if b[0] <= 0]:
            self.rings.append([x, y, 0.0, 55, (255, 220, 140), 0.3])
            self.burst(x, y, 18, ((255, 214, 120), (190, 224, 96), (110, 30, 30)), 230, 1.5)
            self.shake(game, 5, 0.18)
            game.sounds.play("boom", 0.6, at=(x, y))
        self.later = [b for b in self.later if b[0] > 0]

    # ---- 그리기 ----
    def draw_ground(self, cx, cy):
        batch = Batch()
        for x, y, vx, vy, h, vh, age, colour, w, t in self.litter:
            a = round(255 * min(1.0, (LITTER_LIFE - age) / 1.0))
            gx, gy = x - cx, y - cy + max(0.0, h)
            batch.add((gx - w * U, gy - t * U, gx + w * U, gy + t * U), colour, a)
        batch.flush()

    def draw(self, cx, cy):
        batch = Batch()
        hx, hy = self.hero_at or (-1e9, -1e9)

        def thin(x, y):
            return CLEAR_A if (x - hx) ** 2 + (y - hy) ** 2 < CLEAR_R ** 2 else 1.0

        for x, y, age, radius, colour, life in self.rings[-RINGS_MAX:]:
            if age < 0:
                continue
            k = age / life
            r = radius * (0.25 + 0.75 * (1 - (1 - k) ** 2))
            a = round(235 * (1 - k))
            n = max(18, int(r * 0.7))
            for i in range(n):
                t = i / n * 2 * pi
                qx, qy = x + cos(t) * r, y + sin(t) * r * 0.62
                batch.box(qx - cx, qy - cy, (2.6 - 1.6 * k) * U, colour, round(a * thin(qx, qy)))
        for x, y, vx, vy, age, colour, size in self.shards:
            batch.box(x - cx, y - cy, size * U, colour, round(255 * (1 - (age / SHARD_LIFE) ** 3) * thin(x, y)))
        batch.flush()
        self.draw_lines(cx, cy)
        for x, y, age, size in self.impacts:
            k = age / IMPACT_LIFE
            r = (4.5 + 4 * k) * size * U * (1 + 0.16 * self.might)
            _, body, core = FIRE[min(4, int(self.might))]
            seen = thin(x, y)
            glow(x - cx, y - cy, r * 0.5, core, round(235 * (1 - k) * seen))
            for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):       # 가늘어지는 네 갈래
                for step, thick in ((0.65, 0.2), (0.95, 0.14), (1.25, 0.08)):
                    batch.box(x - cx + dx * r * step, y - cy + dy * r * step, r * thick, body,
                              round(255 * (1 - k) * seen))
        for x, y, age, size in self.marks:
            k = age / MARK_LIFE
            r = (7 + 7 * k) * size
            for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                for i in range(3):
                    d = r + i * 3.2 * U
                    batch.box(x - cx + dx * d * 0.7, y - cy + dy * d * 0.7, 1.6 * U,
                              (255, 255, 240) if k < 0.4 else (255, 190, 70), round(255 * (1 - k ** 2) * thin(x, y)))
        for x, y, angle, age in self.sparks:
            d = 5 + age * 120
            for k in range(3):
                batch.box(x - cx + cos(angle) * (d + k * 3), y - cy + sin(angle) * (d + k * 3),
                          (1.6 - k * 0.4) * U, (255, 240, 200), 255 - k * 60)
        batch.flush()

    def draw_lines(self, cx, cy):
        """총마다 다른 탄: 얇은 빛줄기(권총·쌍권총), 산탄 알, 굵은 청백 관통선, 날아가는 폭발탄."""
        thin = FIRE[min(1, int(self.might))]
        for x0, y0, x1, y1, age in self.tracers:          # 빛줄기: 꼬리부터 사라진다
            k = age / TRACER_LIFE
            n = max(2, int(hypot(x1 - x0, y1 - y0) / (3.0 * U)))
            wide = (1.7 + 0.4 * min(1, self.might)) * (1 - k * 0.6)
            outer, body, core = thin
            points = [(x0 + (x1 - x0) * i / n - cx, y0 + (y1 - y0) * i / n - cy)
                      for i in range(int(n * k * 0.8), n + 1)]
            for r, colour, a in ((wide * U, body, round(200 * (1 - k))),
                                 (wide * 0.45 * U, core, round(255 * (1 - k * 0.5)))):
                fast_rects.fill([(x - r, y - r, x + r, y + r) for x, y in points], *colour, a)
        outer, body, core = FIRE[2]
        for x0, y0, x1, y1, age in self.pellets:          # 짧은 꼬리의 둥근 알이 날아간다
            head = min(1.0, 0.25 + age / (PELLET_LIFE * 0.6))
            fade = 1 - max(0.0, age / PELLET_LIFE - 0.6) / 0.4
            for i in range(6):
                f = max(0.0, head - i * 0.07)
                x, y = x0 + (x1 - x0) * f - cx, y0 + (y1 - y0) * f - cy
                r = (5.4 - i * 0.65) * U
                fast_rects.fill([(x - r, y - r, x + r, y + r)], *(body if i else outer), round((235 - i * 30) * fade))
            x, y = x0 + (x1 - x0) * head - cx, y0 + (y1 - y0) * head - cy
            fast_rects.fill([(x - 2.6 * U, y - 2.6 * U, x + 2.6 * U, y + 2.6 * U)], *core, round(255 * fade))
        outer, body, core = FIRE[3]
        for x0, y0, x1, y1, age in self.beams:            # 한 줄을 통째로 뚫는 굵은 선
            k = age / BEAM_LIFE
            n = max(2, int(hypot(x1 - x0, y1 - y0) / (3.0 * U)))
            points = [(x0 + (x1 - x0) * i / n - cx, y0 + (y1 - y0) * i / n - cy) for i in range(n + 1)]
            for r, colour, a in ((12.0, outer, 95), (6.5, body, 215), (2.8, core, 255)):
                r *= (1 - k * 0.75) * U
                fast_rects.fill([(x - r, y - r, x + r, y + r) for x, y in points], *colour, round(a * (1 - k ** 2)))
        outer, body, core = FIRE[4]
        for x0, y0, x1, y1, age in self.shells:           # 불덩이 하나가 날아가 터진다
            f = min(1.0, age / (SHELL_LIFE * 0.7))
            for i in range(5, -1, -1):
                g = max(0.0, f - i * 0.08)
                x, y = x0 + (x1 - x0) * g - cx, y0 + (y1 - y0) * g - cy
                glow(x, y, (7.0 - i * 0.8) * U, outer if i > 2 else body, 205 - i * 30)
            glow(x0 + (x1 - x0) * f - cx, y0 + (y1 - y0) * f - cy, 3.6 * U, core, 255)

    def draw_muzzle(self, cx, cy):
        if self.muzzle is not None:
            self.flame(self.muzzle, cx, cy, 1.0)
        for f in self.side_flash:
            self.flame(f, cx, cy, 0.8)

    def flame(self, muzzle, cx, cy, size):
        """총구 불꽃: 총마다 모양이 다르다."""
        x, y, angle, age = muzzle
        x, y = x - cx, y - cy
        tier = min(4, int(self.might))
        grow = (1 - age / FLASH_LIFE * 0.5) * size
        outer, body, core = FIRE[tier]
        batch = Batch()

        def spikes(shape, thick):
            for spread, length in shape:
                for i in range(1, 7):
                    d = length * grow * i / 6
                    batch.box(x + cos(angle + spread) * d, y + sin(angle + spread) * d,
                              (thick - i * thick / 8) * U * size, core if i < 4 else body)

        if tier <= 1:                            # 권총·쌍권총: 작은 별
            glow(x, y, 13 * U * grow, outer, 105)
            spikes(((0.0, 28 + 6 * tier), (0.5, 15), (-0.5, 15), (1.6, 8), (-1.6, 8)), 3.8)
            glow(x, y, 6 * U * grow, core, 255)
        elif tier == 2:                          # 산탄총: 넓게 퍼지는 부채꼴 불꽃과 연기
            glow(x, y, 24 * U * grow, outer, 120)
            spikes(tuple((a * 0.22, 46 - abs(a) * 6) for a in range(-3, 4)), 6.0)
            batch.flush()
            for turn in (-0.5, 0.0, 0.5):
                d = (34 + age * 260) * size
                glow(x + cos(angle + turn) * d, y + sin(angle + turn) * d, 9 * U, (190, 176, 160), 90)
            glow(x, y, 10 * U * grow, core, 255)
        elif tier == 3:                          # 관통 소총: 푸른 고리 + 앞으로 긴 창
            glow(x, y, 18 * U * grow, outer, 130)
            spikes(((0.0, 66), (1.57, 24), (-1.57, 24)), 4.6)
            for i in range(14):
                a = i / 14 * 2 * pi
                batch.box(x + cos(a) * 19 * grow, y + sin(a) * 19 * grow, 2.0 * U, body)
            batch.flush()
            glow(x, y, 9 * U * grow, core, 255)
        else:                                    # 폭발 소총: 둥근 불덩이
            glow(x, y, 19 * U * grow, outer, 80)
            glow(x + cos(angle) * 8, y + sin(angle) * 8, 12 * U * grow, body, 180)
            spikes(((0.9, 22), (-0.9, 22), (2.4, 16), (-2.4, 16)), 5.0)
            batch.flush()
            glow(x + cos(angle) * 10, y + sin(angle) * 10, 10 * U * grow, core, 255)
        batch.flush()

    def draw_screen(self):
        if self.combo >= COMBO_SHOW and self.combo_left > 0 and self.total - self.combo > 5:
            colour = (255, 214, 70) if self.combo >= 25 else (255, 240, 214)
            y = 15 - (2 if self.combo_pop > 0 else 0)            # 오른쪽 위에 본문 크기 한 줄
            punch = self.combo_pop > (0.32 if self.combo in COMBO_BIG else 0.09)      # 처치 순간 숫자가 번쩍 커진다
            if punch:
                px.text(628, 12, f"{self.combo}", (255, 255, 255), bold=True, anchor="r", scale=2)
                px.text(628 - px.width(f"{self.combo}", True) * 2 - 3, y, "연속", colour, bold=True, anchor="r")
            else:
                px.text(628, y, f"연속 {self.combo}", colour, bold=True, anchor="r")
            w = round(48 * self.combo_left / COMBO_GAP)
            px.rect(628 - w, 30, 628, 31, (236, 150, 44, 230))
        if self.white > 0:
            px.rect(0, 0, 639, 359, (*self.white_colour, min(70, round(260 * self.white))))
