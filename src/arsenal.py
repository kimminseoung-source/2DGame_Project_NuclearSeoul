"""벌판 모드의 보조 무기와 추가 강화 (2026-12-11 사용자 "3개 업글하는 거 뜨는 부분 더 다양하게").

보조 무기는 모두 알아서 움직인다(손이 갈 단추를 늘리지 않는다):
- 경비 드론: 따라다니며 가까운 좀비를 쏜다.   진화 '드론 편대' = 드론 2 + 결정 자석 2
- 투척 지뢰: 다가오는 좀비 길목에 던지고, 밟으면 터진다.
- 박격포 지원: 빨간 원이 뜨고 곧 포탄.        진화 '융단 포격' = 박격포 2 + 급소 사격 2
- 자동 포탑: 서 있던 자리에 세워 두면 쏜다.    진화 '중화기 포탑' = 포탑 2 + 전투화 2
- 섬광탄: 둘레 좀비를 잠깐 기절시킨다.
총·몸 강화: 대구경 탄, 폭발탄, 방호 패드."""
import random
from math import cos, hypot, pi, sin

import pico2d

from pistol_hero import Bullet
from settings import DOT

U = 1 / DOT
BIG = 1.7 * U              # 드론·지뢰·포탑의 그림 점 (화면이 넓어져 작게 보였다)

# 카드 (horde.STAT_CARDS 에 더해진다)
CARDS = {
    "drone":  {"name": "경비 드론", "stat": True, "max": 3, "text": ("드론이 따라다니며 대신 쏜다",)},
    "mine":   {"name": "투척 지뢰", "stat": True, "max": 3, "text": ("좀비가 오는 길목에 지뢰를 던진다",)},
    "bolt":   {"name": "박격포 지원", "stat": True, "max": 3, "text": ("몇 초마다 좀비 머리 위로 포탄",)},
    "turret": {"name": "자동 포탑", "stat": True, "max": 3, "text": ("포탑을 세워 두면 알아서 쏜다",)},
    "flash":  {"name": "섬광탄", "stat": True, "max": 3, "text": ("둘레 좀비를 잠깐 기절시킨다",)},
    "giant":  {"name": "대구경 탄", "stat": True, "max": 3, "text": ("총알 피해 +15% · 탄이 굵어진다",)},
    "blast":  {"name": "폭발탄", "stat": True, "max": 3, "text": ("맞은 자리가 가끔 터진다",)},
    "armor":  {"name": "전술 방탄판", "stat": True, "max": 3, "text": ("받는 피해 -15%",)},
    "swarm":  {"name": "드론 편대", "stat": True, "max": 1, "needs": {"drone": 2, "magnet": 2},
               "text": ("진화! 드론 넷이 쉬지 않고 쏜다",)},
    "thunder": {"name": "융단 포격", "stat": True, "max": 1, "needs": {"bolt": 2, "crit": 2},
                "text": ("진화! 포탄이 세 발씩 쏟아진다",)},
    "fortress": {"name": "중화기 포탑", "stat": True, "max": 1, "needs": {"turret": 2, "legs": 2},
                 "text": ("진화! 포탑 둘이 기관총처럼 쏜다",)},
}

DRONE_EVERY = (0.9, 0.7, 0.52)
DRONE_SHARE, DRONE_REACH, DRONE_ORBIT = 0.65, 320, 86
SWARM_EVERY, SWARM_SHARE = 0.32, 0.55
MINE_EVERY = (3.2, 2.5, 1.9)
MINE_R, MINE_SHARE, MINE_TOUCH, MINE_MAX, MINE_ARM = 62, 1.3, 20, 8, 0.4
MINE_THROW = 130                                   # world px: 이만큼 앞까지 던진다
BOLT_EVERY = (3.8, 3.0, 2.3)                     # 박격포
BOLT_SHARE, MORTAR_R, MORTAR_FALL = 1.7, 60, 0.75
TURRET_EVERY = (11.0, 9.0, 7.5)
TURRET_LIFE, TURRET_BEAT, TURRET_SHARE, TURRET_REACH = 6.0, 0.42, 0.4, 300
FORTRESS_BEAT = 0.17
FLASH_EVERY = (10.0, 8.0, 6.5)
FLASH_R, FLASH_STUN, FLASH_NEED = 170, 1.4, 3     # 둘레에 이만큼은 있어야 터뜨린다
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
        self.shells = []         # 떨어지는 중인 포탄 [x, y, 남은 시간]
        self.turret_in = 2.0
        self.turrets = []        # [x, y, 남은 시간, 다음 발사, 겨눈 방향 x]
        self.flash_in = 3.0
        self.counts = {"drone": 0, "mine": 0, "bolt": 0, "blast": 0, "turret": 0, "flash": 0}      # 점검용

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
        self.update_mortar(game, dt, alive)
        self.update_turrets(game, dt, alive)
        self.update_flash(game, dt, alive)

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
                self.mines.append([*self.mine_spot(game, alive), 0.0])
                del self.mines[:-MINE_MAX]
        for m in self.mines:
            m[2] += dt
        for m in list(self.mines):
            if m[2] > MINE_ARM and any(z.alive and abs(z.x - m[0]) < MINE_TOUCH and abs(z.y - m[1]) < MINE_TOUCH
                                       for z in alive):
                self.mines.remove(m)
                self.counts["mine"] += 1
                game.explode(m[0], m[1], MINE_R, MINE_SHARE)

    def mine_spot(self, game, alive):
        """가장 가까이 다가오는 좀비의 길목에 던진다 (좀비가 없으면 발밑)."""
        h = game.hero
        if not alive:
            return h.x, h.y
        z = min(alive, key=lambda z: hypot(z.x - h.x, z.y - h.y))
        d = hypot(z.x - h.x, z.y - h.y) or 1
        k = min(MINE_THROW, d * 0.6) / d
        return h.x + (z.x - h.x) * k, h.y + (z.y - h.y) * k

    def update_mortar(self, game, dt, alive):
        for s in self.shells:
            s[2] -= dt
        for s in [s for s in self.shells if s[2] <= 0]:
            self.shells.remove(s)
            self.counts["bolt"] += 1
            game.explode(s[0], s[1], MORTAR_R, BOLT_SHARE)
        lv = self.level(game, "bolt")
        if not lv:
            return
        self.bolt_in -= dt
        if self.bolt_in > 0:
            return
        hero = game.hero
        seen = [z for z in alive if z.alive and abs(z.x - hero.x) < 470 and abs(z.y - hero.y) < 260]
        if not seen:
            self.bolt_in = 0.3
            return
        self.bolt_in += BOLT_EVERY[lv - 1]
        for i, z in enumerate(random.sample(seen, min(lv, len(seen)))):
            wait = MORTAR_FALL + i * 0.14
            self.shells.append([z.x, z.y, wait])
            if self.level(game, "thunder"):
                for k in (1, 2):
                    self.shells.append([z.x + random.uniform(-80, 80), z.y + random.uniform(-55, 55), wait + k * 0.2])
        game.sounds.play("warn", 0.35)

    def update_turrets(self, game, dt, alive):
        lv = self.level(game, "turret")
        heavy = self.level(game, "fortress")
        if lv:
            self.turret_in -= dt
            if self.turret_in <= 0:
                self.turret_in += TURRET_EVERY[lv - 1]
                h = game.hero
                for side in ((-34, 34) if heavy else (0,)):
                    self.turrets.append([h.x + side, h.y - 6, TURRET_LIFE, 0.3, 1.0])
                game.sounds.play("reload", 0.5)
        for t in self.turrets:
            t[2] -= dt
            t[3] -= dt
            if t[3] > 0:
                continue
            t[3] += FORTRESS_BEAT if heavy else TURRET_BEAT
            near = [z for z in alive if z.alive and hypot(z.x - t[0], z.y - t[1]) < TURRET_REACH]
            if not near:
                continue
            z = min(near, key=lambda z: hypot(z.x - t[0], z.y - t[1]))
            x, y = t[0], t[1] + 26
            dx, dy = z.x - x, z.y + 22 - y
            d = hypot(dx, dy) or 1
            t[4] = dx / d
            game.bullets.append(Bullet(x + dx / d * 16, y + dy / d * 16, dx / d, dy / d, max(1.0, d - 16), None))
            game.juice.impact(z.x, z.y + 22, 0.8)
            z.flash = 0.08
            game.damage(z, TURRET_SHARE, x, y)
            self.counts["turret"] += 1
        self.turrets = [t for t in self.turrets if t[2] > 0]

    def update_flash(self, game, dt, alive):
        lv = self.level(game, "flash")
        if not lv:
            return
        self.flash_in -= dt
        if self.flash_in > 0:
            return
        hero = game.hero
        near = [z for z in alive if z.alive and hypot(z.x - hero.x, z.y - hero.y) < FLASH_R]
        if len(near) < FLASH_NEED:
            self.flash_in = 0.3
            return
        self.flash_in += FLASH_EVERY[lv - 1]
        self.counts["flash"] += 1
        for z in near:
            z.reel(hero.x, hero.y, 6, "stagger", FLASH_STUN + 0.2 * lv)
            z.stunned = FLASH_STUN + 0.2 * lv
            z.flash = 0.25
        for delay, r in ((0.0, FLASH_R * 0.6), (-0.06, FLASH_R)):
            game.juice.rings.append([hero.x, hero.y + 20, delay, r, (255, 255, 235), 0.3])
        game.juice.white, game.juice.white_colour = 0.14, (255, 255, 240)
        game.sounds.play("head", 0.7)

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
        for x, y, wait in self.shells:                    # 포탄이 떨어질 자리
            if wait > MORTAR_FALL:
                continue
            x, y = x - cx, y - cy
            for r, size, alpha in ((MORTAR_R, 2.0, 220), (MORTAR_R * max(0.0, wait / MORTAR_FALL), 1.6, 255)):
                for k in range(28):
                    ang = k / 28 * 2 * pi
                    qx, qy = x + cos(ang) * r, y + sin(ang) * r * 0.55
                    pico2d.draw_rectangle(qx - size * U, qy - size * U, qx + size * U, qy + size * U,
                                          255, 70, 40, alpha, filled=True)
            for dx, dy in ((10, 0), (0, 6)):
                pico2d.draw_rectangle(x - (dx or 1.5), y - (dy or 1.5), x + (dx or 1.5), y + (dy or 1.5),
                                      255, 90, 50, 220, filled=True)
        for x, y, age in self.mines:
            x, y = x - cx, y - cy
            pico2d.draw_rectangle(x - 7 * BIG, y - 3 * BIG, x + 7 * BIG, y + 3 * BIG, 28, 28, 30, 255, filled=True)
            pico2d.draw_rectangle(x - 5 * BIG, y - 2 * BIG, x + 5 * BIG, y + 4 * BIG, 96, 108, 74, 255, filled=True)
            if age > MINE_ARM and int(age * 4) % 2 == 0:
                pico2d.draw_rectangle(x - 1.5 * BIG, y + 2 * BIG, x + 1.5 * BIG, y + 5 * BIG, 255, 80, 50, 255, filled=True)

    def draw(self, game, cx, cy):
        for dx, dy in self.drone_spots(game):
            x, y = dx - cx, dy - cy + sin(self.turn * 5 + dx) * 2
            pico2d.draw_rectangle(x - 9 * BIG, y - 22 * BIG, x + 9 * BIG, y - 19 * BIG, 0, 0, 0, 80, filled=True)   # 그림자
            for side in (-12 * BIG, 12 * BIG):          # 팔과 도는 날개
                pico2d.draw_rectangle(min(x, x + side), y + U, max(x, x + side), y + 3 * BIG, 60, 66, 74, 255, filled=True)
                spin = 8 * BIG * abs(cos(self.turn * 22))
                pico2d.draw_rectangle(x + side - spin, y + 5 * BIG, x + side + spin, y + 7 * BIG, 225, 235, 240, 235, filled=True)
            for w, h2, colour in ((8, 6, (22, 20, 20)), (6.5, 4.5, (242, 150, 44)), (3, 2.5, (20, 40, 54)),
                                  (1.8, 1.4, (140, 235, 255))):
                pico2d.draw_rectangle(x - w * BIG, y - h2 * BIG, x + w * BIG, y + h2 * BIG, *colour, 255, filled=True)
        for x, y, wait in self.shells:                    # 떨어지는 포탄
            if wait > MORTAR_FALL:
                continue
            sx, sy = x - cx, y - cy + 12 + wait * 520
            pico2d.draw_rectangle(sx - 1.5 * U, sy + 4 * U, sx + 1.5 * U, sy + 22 * U, 255, 200, 90, 150, filled=True)
            pico2d.draw_rectangle(sx - 4 * U, sy - 5 * U, sx + 4 * U, sy + 5 * U, 18, 20, 16, 255, filled=True)
            pico2d.draw_rectangle(sx - 2.5 * U, sy - 3.5 * U, sx + 2.5 * U, sy + 3.5 * U, 110, 128, 82, 255, filled=True)
        for t in self.turrets:                            # 포탑: 삼각대 + 몸통 + 총신
            x, y = t[0] - cx, t[1] - cy
            face = 1 if t[4] >= 0 else -1
            pico2d.draw_rectangle(x - 13 * BIG, y - 3 * BIG, x + 13 * BIG, y, 0, 0, 0, 90, filled=True)
            for leg in (-9, 0, 9):
                for k in range(5):
                    lx, ly = x + leg * BIG * k / 4, y + (14 - 3.5 * k) * BIG
                    pico2d.draw_rectangle(lx - 1.5 * BIG, ly - 2 * BIG, lx + 1.5 * BIG, ly + 2 * BIG, 40, 44, 48, 255, filled=True)
            for l, b, r, top, colour in ((-8, 13, 8, 27, (18, 20, 18)), (-6.5, 14.5, 6.5, 25.5, (112, 132, 80)),
                                         (-6.5, 22, 6.5, 25.5, (156, 176, 110))):
                pico2d.draw_rectangle(x + l * BIG, y + b * BIG, x + r * BIG, y + top * BIG, *colour, 255, filled=True)
            bx0, bx1 = sorted((x + face * 6 * BIG, x + face * 20 * BIG))
            pico2d.draw_rectangle(bx0, y + 17 * BIG, bx1, y + 22 * BIG, 20, 20, 22, 255, filled=True)
            lamp = (120, 255, 120) if t[2] > 1.5 or int(t[2] * 8) % 2 else (255, 80, 60)
            pico2d.draw_rectangle(x - 2 * BIG, y + 27 * BIG, x + 2 * BIG, y + 30 * BIG, *lamp, 255, filled=True)
