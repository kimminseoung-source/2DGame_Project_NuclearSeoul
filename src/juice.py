"""벌판 모드의 손맛: 총구 불꽃, 맞은 불똥, 터지는 조각, 충격파, 레벨업 빛, 짧은 멈칫과 흔들림.
(2026-12-10 사용자 "전체적으로 게임의 쥬시가 더 필요". 근거: docs/research/INDIE_POLISH_2026-12-10.md 9번,
작은 되먹임을 겹쳐 쌓고 흔들림은 짧게.)"""
import random
from math import atan2, cos, hypot, pi, sin

import pico2d

import pixel_ui as px
from settings import DOT

FLASH_LIFE = 0.07          # s: 총구 불꽃
SPARK_LIFE = 0.16
SHARD_LIFE = 0.45
RING_LIFE = 0.35
PARTS_MAX = 140            # 한꺼번에 그리는 조각 수 (속도)
U = 1 / DOT                # 캔버스 점 하나의 world 크기
SHAKE_SHARE = 0.45         # 화면 흔들림 세기 (2026-12-10 "너무 흔들린다": 절반 아래로)


def box(x, y, r, colour, a=255):
    pico2d.draw_rectangle(x - r, y - r, x + r, y + r, *colour, a, filled=True)


class Juice:
    def __init__(self):
        self.shake_on = True
        self.muzzle = None          # [x, y, angle, age]
        self.sparks = []            # [x, y, angle, age]
        self.shards = []            # [x, y, vx, vy, age, colour, size]
        self.rings = []             # [x, y, age, radius, colour, life]
        self.white = 0.0            # 화면이 번쩍 (남은 s)
        self.white_colour = (255, 244, 214)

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

    def hit(self, x, y, angle):
        for _ in range(3):
            self.sparks.append([x, y, angle + random.uniform(-0.9, 0.9), 0.0])

    def burst(self, x, y, count, colours, speed, size=1.0):
        for _ in range(count):
            a, v = random.uniform(-pi, pi), random.uniform(0.35, 1.0) * speed
            self.shards.append([x, y, cos(a) * v, sin(a) * v * 0.75 + speed * 0.35, 0.0,
                                random.choice(colours), random.choice((1.0, 1.5, 2.2)) * size])
        del self.shards[:-PARTS_MAX]

    def kill(self, game, x, y, scale, kind):
        self.burst(x, y, int(9 * scale), ((190, 224, 96), (122, 168, 58), (110, 30, 30), (232, 246, 160)),
                   150 * scale ** 0.5, min(1.8, scale))
        self.rings.append([x, y, 0.0, 22 * scale, (236, 250, 190), 0.18])
        game.sounds.play("pop", min(1.0, 0.4 * scale), at=(x, y))
        if kind == "brute":
            self.stop(game, 0.07)
            self.shake(game, 4, 0.22)
        elif kind == "boss":
            self.stop(game, 0.35)
            self.shake(game, 8, 0.8)
            self.white = 0.35
            self.burst(x, y, 60, ((255, 214, 120), (190, 224, 96), (255, 244, 214)), 300, 2.0)

    def explosion(self, game, x, y, radius):
        self.rings.append([x, y, 0.0, radius * 1.15, (255, 236, 190), RING_LIFE])
        self.rings.append([x, y, -0.07, radius * 0.8, (255, 160, 50), RING_LIFE])
        self.burst(x, y + 8, 26, ((255, 214, 110), (255, 140, 40), (90, 80, 74), (255, 244, 214)), 240, 1.4)
        game.sounds.play("boom", 0.9, at=(x, y))
        self.shake(game, 6, 0.3)
        self.stop(game, 0.045)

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
        self.white = max(0.0, self.white - dt)

    # ---- 그리기 ----
    def draw(self, cx, cy):
        for x, y, age, radius, colour, life in self.rings:
            if age < 0:
                continue
            k = age / life
            r = radius * (0.25 + 0.75 * (1 - (1 - k) ** 2))
            a = round(235 * (1 - k))
            n = max(18, int(r * 0.7))
            for i in range(n):
                t = i / n * 2 * pi
                box(x - cx + cos(t) * r, y - cy + sin(t) * r * 0.62, (2.6 - 1.6 * k) * U, colour, a)
        for x, y, vx, vy, age, colour, size in self.shards:
            box(x - cx, y - cy, size * U, colour, round(255 * (1 - (age / SHARD_LIFE) ** 3)))
        for x, y, angle, age in self.sparks:
            d = 5 + age * 120
            for k in range(3):
                box(x - cx + cos(angle) * (d + k * 3), y - cy + sin(angle) * (d + k * 3),
                    (1.6 - k * 0.4) * U, (255, 240, 200), 255 - k * 60)

    def draw_muzzle(self, cx, cy):
        if self.muzzle is None:
            return
        x, y, angle, age = self.muzzle
        x, y = x - cx, y - cy
        grow = 1 - age / FLASH_LIFE * 0.5
        box(x, y, 9 * U * grow, (255, 170, 50), 120)
        for spread, length in ((0.0, 24), (0.55, 13), (-0.55, 13), (1.6, 7), (-1.6, 7)):
            for i in range(1, 6):
                d = length * grow * i / 5
                box(x + cos(angle + spread) * d, y + sin(angle + spread) * d, (3.4 - i * 0.5) * U,
                    (255, 246, 200) if i < 3 else (255, 190, 70))
        box(x, y, 3.5 * U, (255, 255, 235))

    def draw_screen(self):
        if self.white > 0:
            px.rect(0, 0, 639, 359, (*self.white_colour, min(150, round(430 * self.white))))
