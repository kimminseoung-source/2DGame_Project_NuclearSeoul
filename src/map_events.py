"""맵을 돌아다닐 이유 (2026-12-11 "맵을 더 넓게 이용하면서 전투가 되게").
- 보급 투하: 60~90초마다 화면 밖 800~1400px에 떨어진다. 다가가면 낙하 -> 쿵 -> 열면 결정 분수 + 체력 + 덤 하나.
- 생존자 구출: 가끔. 곁에서 잠깐 버티면 헬기가 데려가고 보상.
- 화면 가장자리의 방향 화살표와 거리, 구역에 들어설 때 이름.
- 좀비가 가끔 앞길에서 온다."""
import random
from math import atan2, cos, hypot, pi, sin

import pico2d

import pixel_ui as px
import rescue
from settings import DOT, ROOT
from survivors import Survivor

DROP_FIRST = 40.0
DROP_EVERY = (60.0, 90.0)
DROP_LAST = 100.0                 # s: 안 가면 사라진다
SAVE_FIRST = 105.0
SAVE_EVERY = (130.0, 180.0)
SAVE_LAST = 80.0
FAR = (800.0, 1400.0)             # 주인공에게서
SEE = 430.0                       # 이만큼 가까이 가면 보급이 떨어지기 시작한다
FALL = 1.1                        # s
FALL_H = 175.0
OPEN_R = 46.0
SAVE_R = 80.0
SAVE_APART = 34.0                 # world px: 구할 사람과 이만큼은 떨어져 선다
SAVE_NEED = 1.8                   # s
FLY = 3.2                         # s: 헬기가 데려가는 시간
GEMS = 14
HEAL = 30.0
NAME_TIME = 1.5
AHEAD = 0.16                      # 새 좀비가 앞길에서 올 몫
METRE = 35.0                      # world px


class Drop:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.state, self.age, self.t = "wait", 0.0, 0.0


class Waiting:
    """도움을 기다리는 사람."""

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.body = Survivor("civilian", x, y)
        self.body.name = "살려 줘!"
        self.state, self.age, self.held, self.t = "wait", 0.0, 0.0, 0.0

    def draw(self, look, cx, cy):                    # play.draw_world가 앞뒤 순서에 맞춰 부른다
        self.body.draw(look, cx, cy)


class MapEvents:
    def __init__(self):
        self.drop = None
        self.saved = None
        self.drop_in, self.save_in = DROP_FIRST, SAVE_FIRST
        self.heading = (0.0, 0.0)
        self.last = None                             # 주인공의 지난 자리
        self.zone = None                             # 지금 구역 번호
        self.label = None                            # [이름, 지난 시간]
        self.box = None
        self.opened = self.rescued = self.caches = 0

    # ---- 진행 ----
    def update(self, game, dt):
        hero = game.hero
        if self.last is not None and dt > 0:
            vx, vy = (hero.x - self.last[0]) / dt, (hero.y - self.last[1]) / dt
            k = min(1.0, dt * 1.5)
            self.heading = (self.heading[0] + (vx - self.heading[0]) * k,
                            self.heading[1] + (vy - self.heading[1]) * k)
        self.last = (hero.x, hero.y)
        here = game.field.zone_name(hero.x, hero.y)
        if here is not None and here[0] != self.zone:
            self.zone = here[0]
            self.label = [here[2], 0.0]
        if self.label is not None:
            self.label[1] += dt
            if self.label[1] > NAME_TIME:
                self.label = None
        if hero.dead or game.won_in is not None:
            return
        calm = game.spawner.boss is None             # 보스전에는 새로 안 부른다
        self.update_drop(game, dt, calm)
        self.update_saved(game, dt, calm)

    def far_spot(self, game):
        hero = game.hero
        going = atan2(self.heading[1], self.heading[0])
        spot = None
        for _ in range(30):
            a = random.uniform(-pi, pi)
            d = random.uniform(*FAR)
            x, y = hero.x + cos(a) * d, hero.y + sin(a) * d
            if abs(x - hero.x) < game.view_w / 2 + 40 and abs(y - hero.y) < game.view_h / 2 + 40:
                continue                             # 화면 밖에만
            spot = (x, y)
            if game.field.free(x, y, 60) and (hypot(*self.heading) < 20 or cos(a - going) < 0.9):
                return spot
        return spot or (hero.x + FAR[0], hero.y)

    def update_drop(self, game, dt, calm):
        d = self.drop
        if d is None:
            if calm:
                self.drop_in -= dt
                if self.drop_in <= 0:
                    self.drop = Drop(*self.far_spot(game))
                    self.drop_in = random.uniform(*DROP_EVERY)
                    game.big_news("보급이 떨어진다!", "화살표를 따라가기")
                    game.news[2] = 1.5
                    game.sounds.play("evolve", 0.5)
            return
        d.age += dt
        dist = hypot(d.x - game.hero.x, d.y - game.hero.y)
        if d.state == "wait":
            if dist < SEE:
                d.state, d.t = "fall", 0.0
            elif d.age > DROP_LAST:
                self.drop = None
        elif d.state == "fall":
            d.t += dt
            if d.t >= FALL:
                d.state, d.t = "ground", 0.0
                self.land(game, d)
        else:
            d.t += dt
            if dist < OPEN_R:
                self.open(game, d)
                self.drop = None
            elif d.age > DROP_LAST + 30:
                self.drop = None

    def land(self, game, d):
        """쿵: 먼지, 가까운 좀비가 밀려난다 (2026-12-11 "보급 떨어질 때 화면 너무 흔들린다": 화면은 안 흔든다)."""
        game.sounds.play("slash_hit", 1.0)
        game.sounds.play("hurt", 0.25)
        game.juice.rings.append([d.x, d.y, 0.0, 110, (214, 200, 170), 0.45])
        game.juice.burst(d.x, d.y + 6, 34, ((176, 160, 132), (128, 116, 96), (214, 204, 180)), 190, 1.2)
        for z in game.zombies:
            if z.alive and getattr(z, "kind", "") != "boss" and hypot(z.x - d.x, z.y - d.y) < 110:
                z.reel(d.x, d.y, 60, "stagger", 0.5)

    def fountain(self, game, x, y, n):
        """결정이 위로 쏟아진다."""
        if game.growth is None:
            return
        at = type("At", (), {"x": x, "y": y})()
        for _ in range(n):
            game.growth.drop(at)
            c = game.growth.crystals[-1]
            a, v = random.uniform(-pi, pi), random.uniform(60, 190)
            c.vx, c.vy = cos(a) * v, sin(a) * v * 0.75

    def open(self, game, d):
        hero = game.hero
        self.opened += 1
        self.fountain(game, d.x, d.y, GEMS)
        got = game.heal(HEAL)
        game.sounds.play("pickup", 1.0)
        game.sounds.play("evolve", 0.8)
        game.juice.rings.append([d.x, d.y + 10, 0.0, 90, (255, 214, 90), 0.5])
        game.juice.burst(d.x, d.y + 20, 36, ((255, 214, 90), (255, 244, 214), (150, 225, 255)), 240, 1.4)
        game.juice.white, game.juice.white_colour = 0.25, (255, 230, 160)
        bonus = random.choice(("magnet", "blast"))
        if bonus == "magnet" and game.growth is not None:
            for c in game.growth.crystals:
                c.pull = max(c.pull, 0.001)
            extra = "흩어진 결정이 모두 날아온다"
        else:
            game.explode(d.x, d.y, 230, 2.0)
            extra = "충격파로 주변 정리"
        game.big_news(f"보급 획득! {got}", extra)

    def update_saved(self, game, dt, calm):
        s = self.saved
        if s is None:
            if calm:
                self.save_in -= dt
                if self.save_in <= 0:
                    self.saved = Waiting(*self.far_spot(game))
                    self.save_in = random.uniform(*SAVE_EVERY)
                    game.big_news("살려 달라는 소리가 들린다", "곁에서 잠깐 지키면 구조")
                    game.news[2] = 1.5
            return
        s.age += dt
        s.body.time += dt
        if s.state == "fly":
            s.t += dt
            if s.t >= FLY:
                self.saved = None
            return
        dist = hypot(s.x - game.hero.x, s.y - game.hero.y)
        s.body.facing = 1 if game.hero.x >= s.x else -1
        if dist < SAVE_APART:                        # 겹쳐 서지 않게 주인공을 옆으로
            ux, uy = ((game.hero.x - s.x) / dist, (game.hero.y - s.y) / dist) if dist > 1 else (1.0, 0.0)
            game.hero.x, game.hero.y = s.x + ux * SAVE_APART, s.y + uy * SAVE_APART
        s.held = s.held + dt if dist < SAVE_R else max(0.0, s.held - dt)
        if s.held >= SAVE_NEED:
            s.state, s.t = "fly", 0.0
            s.body.name = "고마워!"
            self.rescued += 1
            self.fountain(game, s.x, s.y, GEMS)
            got = game.heal(HEAL)
            game.sounds.play("evolve", 1.0)
            game.juice.rings.append([s.x, s.y + 20, 0.0, 150, (150, 240, 160), 0.6])
            game.card_wave()
            game.big_news(f"생존자 구조! {got}", "")
        elif s.age > SAVE_LAST and dist > 600:
            self.saved = None

    def come_from(self):
        """새 좀비의 (각도, 퍼짐). 가끔 가고 있는 앞쪽."""
        if hypot(*self.heading) > 35 and random.random() < AHEAD:
            return atan2(self.heading[1], self.heading[0]), 0.6
        return None, pi

    # ---- 그리기 (world) ----
    def standing(self):
        s = self.saved
        if s is None or (s.state == "fly" and s.t > FLY * 0.45):
            return []
        return [(s.y, "s", s)]

    def draw_ground(self, game, cx, cy):
        now = pico2d.get_time()
        d = self.drop
        if d is not None:
            x, y = d.x - cx, d.y - cy
            if d.state != "ground":
                k = 0.45 if d.state == "wait" else 0.45 + 0.55 * d.t / FALL
                for w, h in ((34, 8), (25, 13), (12, 16)):               # 떨어질 자리의 그림자
                    pico2d.draw_rectangle(x - w * k, y - h * k, x + w * k, y + h * k, 0, 0, 0, 70, filled=True)
                ring(x, y, 40 + 6 * sin(now * 7), (255, 214, 90), 200)
            else:
                ring(x, y, OPEN_R + 4 * sin(now * 6), (255, 214, 90), 210)
        s = self.saved
        if s is not None and s.state == "wait":
            x, y = s.x - cx, s.y - cy
            ring(x, y, SAVE_R, (150, 240, 160), 120)
            done = int(28 * min(1.0, s.held / SAVE_NEED))
            ring(x, y, SAVE_R, (200, 255, 200), 255, done, 4.0)

    def draw_air(self, game, cx, cy):
        d = self.drop
        now = pico2d.get_time()
        if d is not None:
            x, y = d.x - cx, d.y - cy
            if d.state == "wait":                                    # 멀리서도 보이는 빛기둥
                for w, a in ((10, 34), (4, 70)):
                    pico2d.draw_rectangle(x - w, y, x + w, y + 190, 255, 214, 90, a, filled=True)
            else:
                if self.box is None:
                    self.box = pico2d.load_image(str(ROOT / "assets/kenney/field/prop_crate_drawer.png"))
                up = FALL_H * (1 - (d.t / FALL) ** 2) if d.state == "fall" else 0.0
                squash = max(0.0, 1 - d.t / 0.18) if d.state == "ground" else 0.0
                w, h = self.box.w / DOT * 1.15 * (1 + 0.35 * squash), self.box.h / DOT * 1.15 * (1 - 0.35 * squash)
                bob = 3 * abs(sin(now * 5)) if d.state == "ground" else 0.0
                self.box.draw(x, y + up + h / 2 - 8 + bob, w, h)
                if d.state == "fall":                                # 낙하산
                    top = y + up + h + 34
                    for k, half in enumerate((30, 27, 20, 10)):
                        pico2d.draw_rectangle(x - half, top + k * 5, x + half, top + k * 5 + 5,
                                              214, 92 + k * 10, 70, filled=True)
                    for side in (-1, 1):
                        pico2d.draw_line(x + side * 28, top, x + side * 12, y + up + h - 8, 220, 220, 205)
                else:
                    for w2, a in ((9, 26), (3, 60)):
                        pico2d.draw_rectangle(x - w2, y + h, x + w2, y + h + 110, 255, 214, 90, a, filled=True)
        s = self.saved
        if s is not None and s.state == "fly":
            k = s.t / FLY
            come = min(1.0, k / 0.45) if k < 0.6 else max(0.0, 1 - (k - 0.6) / 0.4)
            rescue.draw(game, cx, cy, come, at=s)

    # ---- 그리기 (화면: 640x360 글자 좌표) ----
    def draw_screen(self, game):
        marks = []
        boss = game.spawner.boss
        fighting = boss is not None and boss.alive      # 보스전에는 화살표를 치운다 (위 체력바·알림과 겹침)
        if self.drop is not None and not fighting:
            marks.append((self.drop.x, self.drop.y, "보급", (255, 214, 90)))
        if self.saved is not None and self.saved.state == "wait" and not fighting:
            marks.append((self.saved.x, self.saved.y, "구조", (150, 240, 160)))
        if not fighting:
            marks += game.missions.marks(game)
        placed = []                                      # 이미 놓은 화살표 자리: 겹치면 세로로 비킨다
        for x, y, name, colour in marks:
            sx = (x - game.cam[0]) / game.view_w * 640
            sy = 360 - (y - game.cam[1]) / game.view_h * 360
            if 12 < sx < 628 and 12 < sy < 348:
                continue
            dx, dy = sx - 320, sy - 180
            k = min(304 / (abs(dx) or 1e-6), (122 if dy < 0 else 142) / (abs(dy) or 1e-6))      # 가장자리에 붙인다
            ax, ay = 320 + dx * k, 180 + dy * k
            if game.missions.showing and ay < 96 and 120 < ax < 560:      # 위의 임무 칸·상자들 아래로
                ay = 96
            for ox, oy in placed:
                if abs(ax - ox) < 120 and abs(ay - oy) < 36:
                    ay = oy + (38 if oy < 180 else -38)
            if ay > 270 and (ax > 440 or ax < 200):       # 아래 구석의 총 칸·강화 아이콘 위로
                ay = 270
            placed.append((ax, ay))
            arrow(ax, ay, atan2(dy, dx), colour)
            metres = hypot(x - game.hero.x, y - game.hero.y) / METRE
            n = hypot(dx, dy) or 1
            px.text(int(ax - dx / n * 52), int(ay - dy / n * 22) - 6, f"{name} {metres:.0f}m", colour,
                    bold=True, anchor="m")
        if self.label is not None and game.news is None:
            age = self.label[1]
            slide = int(8 * max(0.0, 1 - age / 0.15))
            wide = px.width(self.label[0], True) / 2 + 14
            y = (80 if game.missions.showing else 62) - slide
            fade = min(1.0, (NAME_TIME - age) / 0.3)
            px.rect(int(320 - wide), y - 3, int(320 + wide), y + 15, (16, 14, 12, int(150 * fade)))
            px.rect(int(320 - wide), y + 15, int(320 + wide), y + 16, (214, 178, 84, int(220 * fade)))
            if fade > 0.35:
                px.text(320, y, self.label[0], (244, 232, 204), bold=True, anchor="m")


def ring(x, y, r, colour, alpha, count=28, size=2.5):
    """바닥의 납작한 점선 원."""
    for i in range(count):
        a = pi / 2 - i / 28 * 2 * pi
        qx, qy = x + cos(a) * r, y + sin(a) * r * 0.45
        pico2d.draw_rectangle(qx - size, qy - size * 0.6, qx + size, qy + size * 0.6, *colour, alpha, filled=True)


def arrow(x, y, angle, colour):
    """화면 좌표(아래가 +y)의 삼각 화살표: 어두운 테두리 위에 색."""
    ux, uy = cos(angle), sin(angle)
    for grow, col in ((2, (16, 14, 12, 235)), (0, (*colour, 255))):
        for i in range(-6, 8):
            half = (7 - i) * 0.62 + grow
            for j in range(int(-half), int(half) + 1):
                qx, qy = x + ux * i - uy * j, y + uy * i + ux * j
                px.rect(int(qx - grow / 2), int(qy - grow / 2), int(qx + 1 + grow / 2), int(qy + 1 + grow / 2), col)
