"""벌판 모드에서 손이 할 일 (2026-12-10 사용자 "자동공격하니까 유저가 할 게 움직임밖에 없음,
조준을 하면 뭔가 이점이 있다거나").

- 직접 조준(왼쪽 누르기): 더 빨리, 더 세게, 뒤의 한 놈까지 뚫는다. 머리에 커서를 대면 치명타.
  자동 사격은 약하다 — 자동은 편하고, 조준은 세다.
  (우클릭 폭탄과 Q 밀쳐내기는 2026-12-11 사용자 "없어도 될 듯"으로 뺐다. 타이밍 장전도 뺐다.)"""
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

# 카드 (powers.CARDS 처럼 horde.STAT_CARDS 에 더해진다)
CARDS = {
    "deadeye":  {"name": "명사수", "stat": True, "max": 3, "text": ("직접 조준 피해 +25%",)},
    "headboom": {"name": "머리 폭탄", "stat": True, "max": 1, "text": ("조준해 머리를 맞히면 터진다",)},
}


class Skills:
    def __init__(self):
        self.heads = 0            # 조준 머리 명중 (점검·결과용)

    def level(self, game, key):
        return game.growth.taken.get(key, 0) if game.growth is not None else 0

    # ---- 조준 ----
    def power(self, game):
        """총알 피해 배수 (play.py 가 곱한다)."""
        return AIM_POWER + DEADEYE * self.level(game, "deadeye") if game.holding else AUTO_POWER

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

    # ---- 장전 ----
    def reload_share(self, game):
        """장전이 얼마나 됐나 0..1, 장전 중이 아니면 None."""
        g = game.growth
        if g is None or g.reload is None or not getattr(g, "reload_whole", 0):
            return None
        return 1 - g.reload / g.reload_whole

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

    def draw_over_hero(self, game, sx, bar_y):
        """발밑에 장전 막대."""
        share = self.reload_share(game)
        if share is None:
            return
        w = 20                                       # 화면 40 x 4px: 체력 막대 바로 아래, 장전 중에만
        l, t = sx - w // 2, bar_y - 4
        px.rect(l - 1, t - 1, l + w, t + 2, (14, 10, 8))
        done = round(w * max(0.0, min(1.0, share)))
        if done > 0:
            px.rect(l, t, l + done - 1, t + 1, (242, 150, 44))
