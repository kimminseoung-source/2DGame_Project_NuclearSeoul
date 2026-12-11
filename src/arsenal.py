"""벌판 모드의 보조 무기와 추가 강화 (2026-12-11 사용자 "3개 업글하는 거 뜨는 부분 더 다양하게").

보조 무기는 모두 알아서 움직인다(손이 갈 단추를 늘리지 않는다):
- 경비 드론: 따라다니며 가까운 좀비를 쏜다.   진화 '드론 편대' = 드론 2 + 결정 자석 2
- 발밑 지뢰: 지나간 자리에 놓고, 밟으면 터진다.
- 낙뢰: 몇 초마다 화면의 좀비에게 번개.       진화 '천둥 폭풍' = 낙뢰 2 + 급소 사격 2
총·몸 강화: 대구경 탄, 폭발탄, 방호 패드."""
import random
from math import cos, hypot, pi, sin

import pico2d

from pistol_hero import Bullet
from settings import DOT

U = 1 / DOT

# 카드 (horde.STAT_CARDS 에 더해진다)
CARDS = {
    "drone":  {"name": "경비 드론", "stat": True, "max": 3, "text": ("드론이 따라다니며 대신 쏜다",)},
    "mine":   {"name": "발밑 지뢰", "stat": True, "max": 3, "text": ("지나간 자리에 지뢰를 놓는다",)},
    "bolt":   {"name": "낙뢰", "stat": True, "max": 3, "text": ("몇 초마다 좀비에게 번개가 떨어진다",)},
    "giant":  {"name": "대구경 탄", "stat": True, "max": 3, "text": ("총알 피해 +15% · 탄이 굵어진다",)},
    "blast":  {"name": "폭발탄", "stat": True, "max": 3, "text": ("맞은 자리가 가끔 터진다",)},
    "armor":  {"name": "방호 패드", "stat": True, "max": 3, "text": ("받는 피해 -15%",)},
    "swarm":  {"name": "드론 편대", "stat": True, "max": 1, "needs": {"drone": 2, "magnet": 2},
               "text": ("진화! 드론 넷이 쉬지 않고 쏜다",)},
    "thunder": {"name": "천둥 폭풍", "stat": True, "max": 1, "needs": {"bolt": 2, "crit": 2},
                "text": ("진화! 번개가 옆의 좀비로 번진다",)},
}

DRONE_EVERY = (0.9, 0.7, 0.52)
DRONE_SHARE, DRONE_REACH, DRONE_ORBIT = 0.65, 220, 62
SWARM_EVERY, SWARM_SHARE = 0.32, 0.55
MINE_EVERY = (3.2, 2.5, 1.9)
MINE_R, MINE_SHARE, MINE_TOUCH, MINE_MAX, MINE_ARM = 62, 1.3, 20, 8, 0.5
BOLT_EVERY = (3.4, 2.7, 2.1)
BOLT_SHARE, BOLT_LIFE = 2.2, 0.22
THUNDER_JUMPS, THUNDER_REACH = 3, 90
GIANT_UP = 0.15
BLAST_CHANCE, BLAST_R, BLAST_SHARE = 0.07, 46, 0.7
ARMOR_CUT = 0.15


class Arsenal:
    def __init__(self):
        self.turn = 0.0
        self.drone_in = 0.5
        self.mine_in = 1.0
        self.bolt_in = 1.5
        self.mines = []          # [x, y, age]
        self.bolts = []          # [[(x, y), ...], age]
        self.counts = {"drone": 0, "mine": 0, "bolt": 0, "blast": 0}      # 점검용

    def level(self, game, key):
        return game.growth.taken.get(key, 0) if game.growth is not None else 0

    def drone_spots(self, game):
        lv = self.level(game, "drone")
        if not lv:
            return []
        n = 4 if self.level(game, "swarm") else 1
        h = game.hero
        return [(h.x + cos(self.turn + i * 2 * pi / n) * DRONE_ORBIT,
                 h.y + 40 + sin(self.turn + i * 2 * pi / n) * DRONE_ORBIT * 0.5) for i in range(n)]

    def update(self, game, dt):
        hero = game.hero
        if hero.dead:
            return
        self.turn += 1.5 * dt
        alive = [z for z in game.zombies if z.alive]
        self.update_drones(game, dt, alive)
        self.update_mines(game, dt, alive)
        self.update_bolts(game, dt, alive)

    def update_drones(self, game, dt, alive):
        lv = self.level(game, "drone")
        if not lv:
            return
        swarm = self.level(game, "swarm")
        self.drone_in -= dt
        if self.drone_in > 0:
            return
        self.drone_in += SWARM_EVERY if swarm else DRONE_EVERY[lv - 1]
        taken = set()
        shot = False
        for x, y in self.drone_spots(game):
            near = [z for z in alive if z.alive and id(z) not in taken and hypot(z.x - x, z.y + 22 - y) < DRONE_REACH]
            if not near:
                continue
            z = min(near, key=lambda z: hypot(z.x - x, z.y + 22 - y))
            taken.add(id(z))
            dx, dy = z.x - x, z.y + 22 - y
            d = hypot(dx, dy) or 1
            game.bullets.append(Bullet(x, y, dx / d, dy / d, d, None))
            game.juice.impact(z.x, z.y + 22, 0.8)
            z.flash = 0.08
            game.damage(z, SWARM_SHARE if swarm else DRONE_SHARE, x, y)
            self.counts["drone"] += 1
            shot = True
        if shot:
            game.sounds.play("hit_flesh", 0.25)

    def update_mines(self, game, dt, alive):
        lv = self.level(game, "mine")
        if lv:
            self.mine_in -= dt
            if self.mine_in <= 0:
                self.mine_in += MINE_EVERY[lv - 1]
                self.mines.append([game.hero.x, game.hero.y, 0.0])
                del self.mines[:-MINE_MAX]
        for m in self.mines:
            m[2] += dt
        for m in list(self.mines):
            if m[2] > MINE_ARM and any(z.alive and abs(z.x - m[0]) < MINE_TOUCH and abs(z.y - m[1]) < MINE_TOUCH
                                       for z in alive):
                self.mines.remove(m)
                self.counts["mine"] += 1
                game.explode(m[0], m[1], MINE_R, MINE_SHARE)

    def update_bolts(self, game, dt, alive):
        for b in self.bolts:
            b[1] += dt
        self.bolts = [b for b in self.bolts if b[1] < BOLT_LIFE]
        lv = self.level(game, "bolt")
        if not lv:
            return
        self.bolt_in -= dt
        if self.bolt_in > 0:
            return
        hero = game.hero
        seen = [z for z in alive if z.alive and abs(z.x - hero.x) < 280 and abs(z.y - hero.y) < 150]
        if not seen:
            self.bolt_in = 0.3
            return
        self.bolt_in += BOLT_EVERY[lv - 1]
        for z in random.sample(seen, min(lv, len(seen))):
            top = (z.x + random.uniform(-30, 30), z.y + 230)
            self.strike(game, z, top)
            if self.level(game, "thunder"):
                last, hit = z, {id(z)}
                for _ in range(THUNDER_JUMPS):
                    next_ = [o for o in seen if o.alive and id(o) not in hit
                             and hypot(o.x - last.x, o.y - last.y) < THUNDER_REACH]
                    if not next_:
                        break
                    o = min(next_, key=lambda o: hypot(o.x - last.x, o.y - last.y))
                    hit.add(id(o))
                    self.strike(game, o, (last.x, last.y + 24))
                    last = o
        game.sounds.play("head", 0.6)
        game.juice.shake(game, 3, 0.12)

    def strike(self, game, z, start):
        end = (z.x, z.y + 14)
        points = [start]
        for i in range(1, 6):
            k = i / 6
            points.append((start[0] + (end[0] - start[0]) * k + random.uniform(-12, 12),
                           start[1] + (end[1] - start[1]) * k + random.uniform(-8, 8)))
        points.append(end)
        self.bolts.append([points, 0.0])
        self.counts["bolt"] += 1
        z.flash = 0.14
        game.juice.rings.append([z.x, z.y + 6, 0.0, 30, (170, 220, 255), 0.22])
        game.juice.burst(z.x, z.y + 20, 8, ((220, 244, 255), (130, 190, 255)), 150, 1.2)
        game.damage(z, BOLT_SHARE, z.x, z.y + 40)

    def on_shot(self, game, struck, ox, oy):
        """총알이 맞은 직후: 대구경 탄의 추가 피해, 폭발탄."""
        if struck is None or not struck.alive:
            return
        giant = self.level(game, "giant")
        x, y = struck.x, struck.y
        if giant:
            game.damage(struck, GIANT_UP * giant, ox, oy)
        if random.random() < BLAST_CHANCE * self.level(game, "blast"):
            self.counts["blast"] += 1
            game.powers.booms.append((x, y))

    def armor_share(self, game):
        return ARMOR_CUT * self.level(game, "armor")

    # ---- 그리기 ----
    def draw_ground(self, game, cx, cy):
        for x, y, age in self.mines:
            x, y = x - cx, y - cy
            pico2d.draw_rectangle(x - 7 * U, y - 3 * U, x + 7 * U, y + 3 * U, 28, 28, 30, 255, filled=True)
            pico2d.draw_rectangle(x - 5 * U, y - 2 * U, x + 5 * U, y + 4 * U, 96, 108, 74, 255, filled=True)
            if age > MINE_ARM and int(age * 4) % 2 == 0:
                pico2d.draw_rectangle(x - 1.5 * U, y + 2 * U, x + 1.5 * U, y + 5 * U, 255, 80, 50, 255, filled=True)

    def draw(self, game, cx, cy):
        for dx, dy in self.drone_spots(game):
            x, y = dx - cx, dy - cy + sin(self.turn * 5 + dx) * 2
            pico2d.draw_rectangle(x - 9 * U, y - 22 * U, x + 9 * U, y - 19 * U, 0, 0, 0, 80, filled=True)   # 그림자
            for side in (-12 * U, 12 * U):          # 팔과 도는 날개
                pico2d.draw_rectangle(min(x, x + side), y + U, max(x, x + side), y + 3 * U, 60, 66, 74, 255, filled=True)
                spin = 8 * U * abs(cos(self.turn * 22))
                pico2d.draw_rectangle(x + side - spin, y + 5 * U, x + side + spin, y + 7 * U, 225, 235, 240, 235, filled=True)
            for w, h2, colour in ((8, 6, (22, 20, 20)), (6.5, 4.5, (242, 150, 44)), (3, 2.5, (20, 40, 54)),
                                  (1.8, 1.4, (140, 235, 255))):
                pico2d.draw_rectangle(x - w * U, y - h2 * U, x + w * U, y + h2 * U, *colour, 255, filled=True)
        for points, age in self.bolts:
            a = round(255 * (1 - age / BOLT_LIFE))
            for (x0, y0), (x1, y1) in zip(points, points[1:]):
                n = max(2, int(hypot(x1 - x0, y1 - y0) / (2.4 * U)))
                for k in range(n):
                    x, y = x0 + (x1 - x0) * k / n - cx, y0 + (y1 - y0) * k / n - cy
                    pico2d.draw_rectangle(x - 2.6 * U, y - 2.6 * U, x + 2.6 * U, y + 2.6 * U,
                                          110, 170, 255, a // 2, filled=True)
                    pico2d.draw_rectangle(x - U, y - U, x + U, y + U, 240, 250, 255, a, filled=True)
