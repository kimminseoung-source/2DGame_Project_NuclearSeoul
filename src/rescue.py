"""탈출 연출: 보스를 쓰러뜨리면 구조 헬기가 주인공 위로 내려온다 (판정 없음).
몸체 그림은 tools/map/helicopter.py, 회전 날개·탐조등·바람은 여기서 움직인다."""
from math import cos, pi, sin

import pico2d

from settings import DOT, ROOT

U = 1.9 / DOT            # 헬기의 그림 점 크기 (world)
_body = None


def box(x, y, left, bottom, right, top, colour, alpha=255):
    pico2d.draw_rectangle(x + left * U, y + bottom * U, x + right * U, y + top * U, *colour, alpha, filled=True)


def draw(game, cx, cy, k, at=None):
    """k: 0(막 나타남) → 1(내려앉음). 오른쪽 위에서 들어와 주인공(at을 주면 그 자리) 머리 위에 선다."""
    global _body
    if _body is None:
        _body = pico2d.load_image(str(ROOT / "assets/areas/field/heli.png"))
    k = max(0.0, min(1.0, k))
    ease = 1 - (1 - min(1.0, k / 0.8)) ** 3
    hero = at or game.hero
    ground = hero.y - cy
    x = hero.x - cx + 280 * (1 - ease) + 3 * sin(game.clock * 7)
    y = ground + 135 + 230 * (1 - ease) + 2 * sin(game.clock * 11)
    # 바닥의 빛과 날개 바람
    for i in range(12):
        f = i / 11
        lx = x + (hero.x - cx - x) * f
        ly = y - 24 + (ground - y + 24) * f
        box(lx, ly, -5 - 17 * f, -4, 5 + 17 * f, 4, (255, 246, 190), round(48 * ease))
    for i in range(22):
        a = i / 22 * 2 * pi + game.clock * 5
        r = 52 + 16 * ((game.clock * 2.2 + i * 0.13) % 1)
        box(hero.x - cx + cos(a) * r * 1.4, ground + sin(a) * r * 0.4, -1, -0.5, 1, 0.5,
            (214, 214, 200), round(150 * ease))
    # 몸체 (그림 속 회전축은 왼쪽에서 36, 위에서 3)
    _body.draw(x + 12 * U, y - 21 * U, 96 * U, 48 * U)
    spin = 9 * abs(sin(game.clock * 31))                           # 꼬리 날개
    box(x + 52 * U, y - 12 * U, -1, -spin, 1, spin, (228, 234, 238), 230)
    box(x + 52 * U, y - 12 * U, -2, -2, 2, 2, (20, 22, 20))
    blade = 22 + 30 * abs(cos(game.clock * 23))                    # 큰 날개
    box(x, y, -blade - 1, -1.6, blade + 1, 1.6, (20, 22, 20), 235)
    box(x, y, -blade, -0.8, blade, 0.8, (232, 238, 242), 245)
    box(x, y, -54, -0.5, 54, 0.5, (232, 238, 242), 70)
    box(x, y, -2, -1, 2, 2.5, (20, 22, 20))
