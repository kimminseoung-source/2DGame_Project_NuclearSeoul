"""벌판 모드에서 손이 할 일 (2026-12-10 사용자 "자동공격하니까 유저가 할 게 움직임밖에 없음,
조준을 하면 뭔가 이점이 있다거나").

- 직접 조준(왼쪽 누르기): 더 빨리, 더 세게, 뒤의 한 놈까지 뚫는다. 머리에 커서를 대면 치명타.
  자동 사격은 약하다 — 자동은 편하고, 조준은 세다.
  (우클릭 폭탄과 Q 밀쳐내기는 2026-12-11 사용자 "없어도 될 듯"으로 뺐다.)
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
PERFECT = (0.42, 0.68)            # 장전 막대에서 흰 칸
HOT_POWER = 1.4                   # 타이밍 장전한 탄창

# 카드 (powers.CARDS 처럼 horde.STAT_CARDS 에 더해진다)
CARDS = {
    "deadeye":  {"name": "명사수", "stat": True, "max": 3, "text": ("직접 조준 피해 +25%",)},
    "headboom": {"name": "머리 폭탄", "stat": True, "max": 1, "text": ("조준해 머리를 맞히면 터진다",)},
}


class Skills:
    def __init__(self):
        self.heads = 0            # 조준 머리 명중 (점검·결과용)
        self.reload_seen = 0
        self.reload_tried = False
        self.hot = False          # 타이밍 장전한 탄창
        self.said = None          # [글자, age]
        self.perfects = 0

    def level(self, game, key):
        return game.growth.taken.get(key, 0) if game.growth is not None else 0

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
        g = game.growth
        if g is not None and g.reloads_begun != self.reload_seen:
            self.reload_seen = g.reloads_begun
            self.reload_tried = False
            self.hot = False
        if self.said is not None:
            self.said[1] += dt
            if self.said[1] > 0.8:
                self.said = None

    # ---- 그리기 ----
    def draw_world(self, game, cx, cy):
        if (game.holding and game.aim[0] is not None and not game.hero.dead
                and getattr(game, "won_in", None) is None):                    # 조준경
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

    def draw_over_hero(self, game, sx, sy, bar_y):
        """발밑에 장전 막대(흰 칸에서 R), 머리 위에 방금의 결과."""
        share = self.reload_share(game)
        if share is not None:
            w = 64
            l, t = sx - w // 2, bar_y
            px.rect(l - 2, t - 2, l + w + 2, t + 8, (14, 10, 8))
            px.rect(l, t, l + w, t + 6, (88, 76, 62))
            if not self.reload_tried:
                px.rect(l + round(w * PERFECT[0]), t, l + round(w * PERFECT[1]), t + 6, (255, 250, 230))
            mark = l + round(w * max(0.0, min(1.0, share)))
            px.rect(mark - 1, t - 4, mark + 1, t + 10, (242, 150, 44))
            if not self.reload_tried:
                if self.reload_seen <= 3:
                    px.text(sx, t + 12, "장전 중 · 흰 칸에서 R", (255, 232, 150), bold=True, anchor="m")
        if self.said is not None:
            good = self.said[0].startswith("완벽")
            px.text(sx, sy - 18 - round(self.said[1] * 16), self.said[0],
                    (255, 220, 90) if good else (180, 170, 160), bold=True, anchor="m")
