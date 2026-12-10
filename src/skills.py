"""벌판 모드에서 손이 할 일 (2026-12-10 사용자 "자동공격하니까 유저가 할 게 움직임밖에 없음,
조준을 하면 뭔가 이점이 있다거나").

- 직접 조준(왼쪽 누르기): 더 빨리, 더 세게, 뒤의 한 놈까지 뚫는다. 머리에 커서를 대면 치명타.
  자동 사격은 약하다 — 자동은 편하고, 조준은 세다.
- 폭탄(오른쪽 클릭): 커서 자리에 던진다. 밀쳐내기(Q): 둘러싸였을 때 길을 연다. 둘 다 대기시간.
- 타이밍 장전: 장전 중 흰 칸에서 R → 바로 장전 + 그 탄창은 더 세다."""
from math import atan2, cos, hypot, pi, sin

import pico2d

import pixel_ui as px
from pistol_hero import Bullet
from settings import CHEST, DOT

U = 1 / DOT
AUTO_POWER = 0.82                 # 자동 사격의 피해 배수
AIM_POWER = 1.3                   # 직접 조준
AIM_PACE = 0.72                   # 직접 조준은 발사 간격이 이만큼으로 (더 빠르다)
AIM_PIERCE_SHARE = 0.55           # 뚫고 지나간 총알이 뒤의 놈에게
HEAD_SHARE = 1.0                  # 머리 추가 피해
DEADEYE = 0.25                    # "명사수" 한 단계
BOMB_CD, BOMB_FLY, BOMB_R, BOMB_SHARE, BOMB_THROW = 6.0, 0.42, 82, 2.2, 260
PUSH_CD, PUSH_R, PUSH_FAR, PUSH_SHARE = 8.0, 115, 95, 0.55
CD_CUT = 0.18                     # "폭탄 가방" 한 단계마다 대기시간 감소
PERFECT = (0.42, 0.68)            # 장전 막대에서 흰 칸
HOT_POWER = 1.4                   # 타이밍 장전한 탄창

# 카드 (powers.CARDS 처럼 horde.STAT_CARDS 에 더해진다)
CARDS = {
    "deadeye":  {"name": "명사수", "stat": True, "max": 3, "text": ("직접 조준 피해 +25%",)},
    "headboom": {"name": "머리 폭탄", "stat": True, "max": 1, "text": ("조준해 머리를 맞히면 터진다",)},
    "bomber":   {"name": "폭탄 가방", "stat": True, "max": 3, "text": ("폭탄·밀쳐내기를 더 자주",)},
}


class Skills:
    def __init__(self):
        self.bomb_in = 0.0
        self.push_in = 0.0
        self.flying = []          # [x0, y0, x1, y1, age]
        self.heads = 0            # 조준 머리 명중 (점검·결과용)
        self.reload_seen = 0
        self.reload_tried = False
        self.hot = False          # 타이밍 장전한 탄창
        self.said = None          # [글자, age]
        self.bombs_thrown = self.pushes = self.perfects = 0

    def level(self, game, key):
        return game.growth.taken.get(key, 0) if game.growth is not None else 0

    def cooldown(self, game, base):
        return base * (1 - CD_CUT * self.level(game, "bomber"))

    # ---- 조준 ----
    def power(self, game):
        """총알 피해 배수 (play.py 가 곱한다)."""
        k = AIM_POWER + DEADEYE * self.level(game, "deadeye") if game.holding else AUTO_POWER
        return k * (HOT_POWER if self.hot else 1.0)

    def on_head(self, game, z):
        """커서가 좀비의 머리 위에 있는가."""
        if game.aim[0] is None or z is None:
            return False
        mx, my = game.mouse_world(*game.aim)
        s = getattr(z, "scale", 1.0)
        return abs(mx - z.x) < 18 * s and 31 * s < my - z.y < 64 * s

    def aimed_shot(self, game, struck, ox, oy):
        """직접 조준해서 쏜 총알이 맞았을 때: 뒤의 놈까지 뚫고, 머리면 치명."""
        if struck is None:
            return
        head = self.on_head(game, struck)
        mx, my = game.mouse_world(*game.aim)
        angle = atan2(my - oy, mx - ox)
        ux, uy = cos(angle), sin(angle)
        reach = hypot(struck.x - ox, struck.y + CHEST - oy)
        behind = []
        for z in game.zombies:
            if z.alive and z is not struck:
                dx, dy = z.x - ox, z.y + CHEST - oy
                along = dx * ux + dy * uy
                if reach < along < reach + 130 and abs(dx * uy - dy * ux) < 20:
                    behind.append((along, z))
        behind.sort(key=lambda p: p[0])
        for along, z in behind[:2 if head else 1]:
            game.bullets.append(Bullet(ox, oy, ux, uy, along, None))
            z.flash = 0.09
            game.damage(z, AIM_PIERCE_SHARE, ox, oy)
        if head:
            self.heads += 1
            top = struck.y + 48 * getattr(struck, "scale", 1.0)
            game.juice.burst(struck.x, top, 12, ((255, 220, 80), (255, 250, 220), (200, 40, 30)), 190, 1.4)
            game.juice.rings.append([struck.x, top, 0.0, 20, (255, 220, 80), 0.18])
            game.sounds.play("head", 0.7, at=(struck.x, struck.y))
            game.juice.stop(game, 0.025)
            if struck.alive:
                game.damage(struck, HEAD_SHARE * (1 + DEADEYE * self.level(game, "deadeye")), ox, oy)
                struck.last_part = "head"
            if self.level(game, "headboom"):
                game.powers.booms.append((struck.x, struck.y))

    # ---- 기술 ----
    def throw(self, game, tx, ty):
        if self.bomb_in > 0 or game.hero.dead:
            return False
        hero = game.hero
        d = hypot(tx - hero.x, ty - hero.y)
        if d > BOMB_THROW:
            tx, ty = hero.x + (tx - hero.x) * BOMB_THROW / d, hero.y + (ty - hero.y) * BOMB_THROW / d
        self.flying.append([hero.x, hero.y + 24, tx, ty, 0.0])
        self.bomb_in = self.cooldown(game, BOMB_CD)
        self.bombs_thrown += 1
        game.sounds.play("throw", 0.8)
        return True

    def push(self, game):
        if self.push_in > 0 or game.hero.dead:
            return False
        hero = game.hero
        self.push_in = self.cooldown(game, PUSH_CD)
        self.pushes += 1
        for z in list(game.zombies):
            d = hypot(z.x - hero.x, z.y - hero.y)
            if z.alive and d < PUSH_R:
                k = PUSH_FAR * (0.25 if getattr(z, "heavy", False) else 1.0) * (1 - d / PUSH_R * 0.5)
                z.x += (z.x - hero.x) / (d or 1) * k
                z.y += (z.y - hero.y) / (d or 1) * k
                z.flash = 0.15
                game.damage(z, PUSH_SHARE, hero.x, hero.y)
        for delay, r in ((0.0, PUSH_R), (-0.06, PUSH_R * 0.7)):
            game.juice.rings.append([hero.x, hero.y + 16, delay, r, (255, 232, 180), 0.32])
        game.juice.burst(hero.x, hero.y + 16, 24, ((255, 232, 180), (242, 160, 60)), 260, 1.2)
        game.juice.shake(game, 5, 0.22)
        game.juice.stop(game, 0.05)
        game.sounds.play("push", 1.0)
        return True

    # ---- 타이밍 장전 ----
    def reload_share(self, game):
        """장전이 얼마나 됐나 0..1, 장전 중이 아니면 None."""
        g = game.growth
        if g is None or g.reload is None or not getattr(g, "reload_whole", 0):
            return None
        return 1 - g.reload / g.reload_whole

    def press_reload(self, game):
        """장전 중에 R: 흰 칸이면 바로 끝나고 그 탄창이 세진다. 한 번의 장전에 한 번만."""
        share = self.reload_share(game)
        if share is None or self.reload_tried:
            return False
        self.reload_tried = True
        if PERFECT[0] <= share <= PERFECT[1]:
            game.growth.reload = 0.0001
            self.hot = True
            self.perfects += 1
            self.said = ["완벽한 장전! 피해 +40%", 0.0]
            game.sounds.play("reload_perfect", 0.9)
        else:
            self.said = ["빗나감", 0.0]
            game.sounds.play("reload_miss", 0.9)
        return True

    # ---- 시간 ----
    def update(self, game, dt):
        self.bomb_in = max(0.0, self.bomb_in - dt)
        self.push_in = max(0.0, self.push_in - dt)
        g = game.growth
        if g is not None and g.reloads_begun != self.reload_seen:
            self.reload_seen = g.reloads_begun
            self.reload_tried = False
            self.hot = False
        for b in self.flying:
            b[4] += dt
        for b in [b for b in self.flying if b[4] >= BOMB_FLY]:
            game.explode(b[2], b[3], BOMB_R, BOMB_SHARE)
        self.flying = [b for b in self.flying if b[4] < BOMB_FLY]
        if self.said is not None:
            self.said[1] += dt
            if self.said[1] > 0.8:
                self.said = None

    # ---- 그리기 ----
    def draw_world(self, game, cx, cy):
        for x0, y0, x1, y1, age in self.flying:
            k = age / BOMB_FLY
            x, y = x0 + (x1 - x0) * k - cx, y0 + (y1 - y0) * k + sin(k * pi) * 60 - cy
            pico2d.draw_rectangle(x - 4 * U, y - 4 * U, x + 4 * U, y + 4 * U, 30, 34, 30, 255, filled=True)
            pico2d.draw_rectangle(x - 3 * U, y - 3 * U, x + 3 * U, y + 3 * U, 120, 150, 80, 255, filled=True)
            pico2d.draw_rectangle(x - U, y + 3 * U, x + U, y + 6 * U, 255, 200, 70, 255, filled=True)
            for i in range(20):                      # 떨어질 자리
                a = i / 20 * 2 * pi
                gx, gy = x1 - cx + cos(a) * BOMB_R * 0.7, y1 - cy + sin(a) * BOMB_R * 0.43
                pico2d.draw_rectangle(gx - U, gy - U, gx + U, gy + U, 255, 150, 50, 190, filled=True)
        if game.holding and game.aim[0] is not None and not game.hero.dead:      # 조준경
            mx, my = game.mouse_world(*game.aim)
            head = any(z.alive and abs(z.x - mx) < 60 and self.on_head(game, z) for z in game.zombies)
            colour = (255, 214, 60) if head else (255, 244, 224)
            x, y, r = mx - cx, my - cy, (9 if head else 13) * U * 2
            for i in range(24):
                a = i / 24 * 2 * pi
                pico2d.draw_rectangle(x + cos(a) * r - U, y + sin(a) * r - U, x + cos(a) * r + U,
                                      y + sin(a) * r + U, *colour, 255, filled=True)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pico2d.draw_rectangle(x + dx * r * 0.6 - U, y + dy * r * 0.6 - U,
                                      x + dx * r * 1.5 + U, y + dy * r * 1.5 + U, *colour, 255, filled=True)

    def draw_hud(self, game):
        """아래 가운데: 기술 두 개의 둥근 대기 표시."""
        for i, (key, name, left, base) in enumerate((("우클릭", "폭탄", self.bomb_in, BOMB_CD),
                                                     ("Q", "밀침", self.push_in, PUSH_CD))):
            x, y, r = 290 + i * 60, 327, 13
            ready = left <= 0
            full = self.cooldown(game, base)
            share = 1 - left / full if full else 1.0
            for dy in range(-r, r + 1):
                w = int((r * r - dy * dy) ** 0.5)
                filled = (dy + r) / (2 * r) >= 1 - share
                colour = (236, 150, 44, 235) if ready else (150, 100, 50, 220) if filled else (30, 24, 20, 215)
                px.rect(x - w, y + dy, x + w, y + dy, colour)
            for k in range(40):
                a = k / 40 * 2 * pi
                gx, gy = round(x + cos(a) * (r + 1)), round(y + sin(a) * (r + 1))
                px.rect(gx, gy, gx, gy, (255, 236, 190) if ready else (110, 90, 70))
            px.text(x, y - 6, name if ready else f"{max(1, round(left))}",
                    (24, 16, 10) if ready else (240, 232, 218), bold=True, anchor="m", outline=not ready)
            label = f"{key} {'폭탄' if i == 0 else '밀침'}"        # 기다리는 중에도 무슨 단추인지 보이게
            px.text(x, y + r + 4, label, (255, 232, 190) if ready else (220, 204, 184), anchor="m")

    def draw_over_hero(self, game, sx, sy):
        """주인공 머리 위: 장전 막대(흰 칸에서 R)와 방금의 결과."""
        share = self.reload_share(game)
        if share is not None:
            w = 64
            l, t = sx - w // 2, sy
            px.rect(l - 2, t - 2, l + w + 2, t + 8, (14, 10, 8))
            px.rect(l, t, l + w, t + 6, (88, 76, 62))
            if not self.reload_tried:
                px.rect(l + round(w * PERFECT[0]), t, l + round(w * PERFECT[1]), t + 6, (255, 250, 230))
            mark = l + round(w * max(0.0, min(1.0, share)))
            px.rect(mark - 1, t - 4, mark + 1, t + 10, (242, 150, 44))
            if not self.reload_tried:
                px.text(sx, t - 16, "흰 칸에서 R!", (255, 232, 150), bold=True, anchor="m")
        if self.said is not None:
            good = self.said[0].startswith("완벽")
            px.text(sx, sy - 18 - round(self.said[1] * 16), self.said[0],
                    (255, 220, 90) if good else (180, 170, 160), bold=True, anchor="m")
