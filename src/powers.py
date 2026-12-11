"""벌판 모드의 강화 카드가 하는 일: 급소 사격·냉동 탄·재생·회전 칼날, 그리고 무기 진화 셋.
(2026-12-10 사용자 "지금 금방 질릴 수도 있을 것 같음" → 종류와 조합을 늘린다.)

진화는 재료 카드 두 가지를 각각 2단계 모으면 다음 레벨업에 반드시 나온다."""
import zombie_attacks
import random
from math import atan2, cos, hypot, pi, sin

import pico2d

from pistol_hero import Bullet
from settings import CHEST, DOT

U = 1 / DOT

# 카드 (horde.STAT_CARDS 에 더해진다). needs = 진화 재료 {카드: 단계}
CARDS = {
    "crit":   {"name": "급소 사격", "stat": True, "max": 3, "text": ("12% 확률로 큰 추가 피해",)},
    "frost":  {"name": "테이저 탄", "stat": True, "max": 3, "text": ("맞은 좀비가 느려진다",)},
    "regen":  {"name": "구급 키트", "stat": True, "max": 3, "text": ("체력이 조금씩 찬다",)},
    "storm":  {"name": "제압 사격", "stat": True, "max": 1, "needs": {"split": 2, "hands": 2},
               "text": ("진화! 주기적으로 사방에 난사",)},
    "chain":  {"name": "연쇄 폭발", "stat": True, "max": 1, "needs": {"grenade": 2, "power": 2},
               "text": ("진화! 쓰러진 좀비가 터진다",)},
}

CRIT_CHANCE, CRIT_SHARE = 0.12, 0.9
FROST_SLOW = 0.15                     # 단계마다
REGEN = 0.45                          # 단계마다 1초에 차는 체력
BLADE_R, BLADE_TURN, BLADE_HIT, BLADE_AGAIN, BLADE_SHARE = 48, 3.4, 17, 0.5, 0.42
STORM_EVERY, STORM_WAYS, STORM_REACH, STORM_SHARE = 1.6, 12, 230, 0.75
CHAIN_CHANCE, CHAIN_R, CHAIN_SHARE = 0.2, 48, 0.8
SHOCK_EVERY, SHOCK_R, SHOCK_SHARE = 0.65, 78, 0.45


def near_miss(grow):
    """재료를 하나라도 모으고 있는 진화 [(진화 이름, 채운 단계, 필요한 단계)] (카드 설명용)."""
    out = []
    for key, card in CARDS.items():
        if "needs" in card and not grow.taken.get(key, 0):
            have = sum(min(n, grow.taken.get(k, 0)) for k, n in card["needs"].items())
            out.append((key, have, sum(card["needs"].values())))
    return out


class Powers:
    def __init__(self):
        self.turn = 0.0
        self.storm_in = STORM_EVERY
        self.shock_in = SHOCK_EVERY
        self.booms = []                     # 연쇄 폭발 대기 [(x, y)]

    def level(self, game, key):
        return game.growth.taken.get(key, 0) if game.growth is not None else 0

    def blade_spots(self, game):
        n = self.level(game, "blades")
        hero = game.hero
        return [(hero.x + cos(self.turn + i * 2 * pi / (n + 1)) * BLADE_R,
                 hero.y + 18 + sin(self.turn + i * 2 * pi / (n + 1)) * BLADE_R * 0.7)
                for i in range(n + 1)] if n else []

    def update(self, game, dt):
        hero = game.hero
        if hero.dead:
            return
        alive = [z for z in game.zombies if z.alive]
        regen = self.level(game, "regen")
        if regen and zombie_attacks.ON:                    # 모아서 반 칸씩
            full = hero.hp >= 99.9
            game.regen_bank = 0.0 if full else game.regen_bank + REGEN * regen * dt
            if game.regen_bank >= zombie_attacks.HALF:
                game.regen_bank -= zombie_attacks.HALF
                hero.hp = min(100.0, (zombie_attacks.halves_of(hero.hp) + 1) * zombie_attacks.HALF)
        elif regen:
            hero.hp = min(100.0, hero.hp + REGEN * regen * dt)

        self.turn += BLADE_TURN * dt
        for bx, by in self.blade_spots(game):
            for z in alive:
                if (z.alive and abs(z.x - bx) < 40 and hypot(z.x - bx, z.y + 18 - by) < BLADE_HIT * getattr(z, "bulk", 1.0)
                        and game.clock - getattr(z, "cut_at", -9) > BLADE_AGAIN):
                    z.cut_at = game.clock
                    z.flash = 0.09
                    game.juice.hit(z.x, z.y + 20, random.uniform(-pi, pi))
                    game.damage(z, BLADE_SHARE, hero.x, hero.y)

        if self.level(game, "shock"):
            self.shock_in -= dt
            if self.shock_in <= 0:
                self.shock_in = SHOCK_EVERY
                close = [z for z in alive if z.alive and hypot(z.x - hero.x, z.y - hero.y) < SHOCK_R]
                if close:
                    game.juice.rings.append([hero.x, hero.y + 16, 0.0, SHOCK_R, (150, 230, 255), 0.28])
                    for z in close:
                        z.flash = 0.12
                        game.juice.burst(z.x, z.y + 24, 4, ((200, 246, 255), (255, 240, 120)), 90)
                        game.damage(z, SHOCK_SHARE, hero.x, hero.y)

        if self.level(game, "storm"):
            self.storm_in -= dt
            if self.storm_in <= 0:
                self.storm_in = STORM_EVERY
                self.fire_storm(game, alive)

        for x, y in self.booms[:2]:         # 한 번에 둘까지 (연쇄가 한 순간에 몰리지 않게)
            game.explode(x, y, CHAIN_R, CHAIN_SHARE)
        del self.booms[:2]

    def fire_storm(self, game, alive):
        hero = game.hero
        ox, oy = hero.x, hero.y + CHEST
        hit = set()
        for i in range(STORM_WAYS):
            a = i * 2 * pi / STORM_WAYS + self.turn
            ux, uy = cos(a), sin(a)
            length, struck = STORM_REACH, None
            for z in alive:
                dx, dy = z.x - ox, z.y + CHEST - oy
                along = dx * ux + dy * uy
                if z.alive and id(z) not in hit and 0 < along < length and abs(dx * uy - dy * ux) < 18:
                    length, struck = along, z
            game.bullets.append(Bullet(ox, oy, ux, uy, length, None))
            if struck is not None:
                hit.add(id(struck))
                struck.flash = 0.09
                game.damage(struck, STORM_SHARE, ox, oy)
        game.sounds.play("shot", 0.7)
        game.juice.rings.append([ox, oy, 0.0, 34, (255, 220, 130), 0.2])

    def shot(self, game, struck, ox, oy):
        """총알이 좀비에게 맞은 직후."""
        if struck is None or not struck.alive:
            return
        frost = self.level(game, "frost")
        if frost and getattr(struck, "frozen", 0) < frost:
            struck.pace *= (1 - FROST_SLOW * frost) / (1 - FROST_SLOW * getattr(struck, "frozen", 0))
            struck.frozen = frost
            game.juice.burst(struck.x, struck.y + 22, 5, ((200, 246, 255), (130, 210, 255)), 80)
        if random.random() < CRIT_CHANCE * self.level(game, "crit"):
            game.juice.burst(struck.x, struck.y + 30, 8, ((255, 220, 90), (255, 250, 220)), 160, 1.3)
            game.damage(struck, CRIT_SHARE, ox, oy)
            struck.last_part = "head"       # 숫자를 크고 노랗게

    def killed(self, game, z):
        if self.level(game, "chain") and random.random() < CHAIN_CHANCE and len(self.booms) < 6:
            self.booms.append((z.x, z.y))

    def draw(self, game, cx, cy):
        for bx, by in self.blade_spots(game):
            x, y = bx - cx, by - cy
            hx, hy = game.hero.x - cx, game.hero.y + 18 - cy
            at = atan2((y - hy) / 0.7, x - hx)
            for k in range(1, 12):                      # 지나온 자리의 흰 궤적
                b = at - k * 0.07
                tx, ty = hx + cos(b) * BLADE_R, hy + sin(b) * BLADE_R * 0.7
                w = (3.2 - k * 0.24) * U
                pico2d.draw_rectangle(tx - w, ty - w, tx + w, ty + w, 210, 235, 255, 210 - k * 17, filled=True)
            spin = self.turn * 4
            for arm in range(3):                        # 세 날이 도는 톱날
                a = spin + arm * 2 * pi / 3
                for k in range(0, 9):
                    px_, py_ = x + cos(a + k * 0.09) * k * 1.4, y + sin(a + k * 0.09) * k * 1.4
                    w = (3.0 - k * 0.28) * U
                    pico2d.draw_rectangle(px_ - w, py_ - w, px_ + w, py_ + w, 240, 244, 248, 255, filled=True)
            pico2d.draw_rectangle(x - 2.5 * U, y - 2.5 * U, x + 2.5 * U, y + 2.5 * U, 242, 150, 44, 255, filled=True)
        if self.level(game, "shock") and not game.hero.dead:
            hx, hy = game.hero.x - cx, game.hero.y + 16 - cy
            points = []
            for i in range(24):                         # 지직거리는 번개 고리
                a = i / 24 * 2 * pi - self.turn * 0.4
                r = SHOCK_R * (1.0 + random.uniform(-0.09, 0.09))
                points.append((hx + cos(a) * r, hy + sin(a) * r * 0.62))
            for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
                for k in range(7):
                    x, y = x0 + (x1 - x0) * k / 7, y0 + (y1 - y0) * k / 7
                    pico2d.draw_rectangle(x - U, y - U, x + U, y + U, 170, 235, 255, 220, filled=True)
