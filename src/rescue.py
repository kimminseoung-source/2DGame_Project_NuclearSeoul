"""탈출 연출: 보스를 쓰러뜨리면 구조 헬기가 주인공 위로 내려온다 (코드로 그린 그림, 판정 없음)."""
from math import cos, sin

import pico2d

from settings import DOT

U = 1.9 / DOT            # 헬기의 그림 점 크기


def box(x, y, left, bottom, right, top, colour, alpha=255):
    pico2d.draw_rectangle(x + left * U, y + bottom * U, x + right * U, y + top * U, *colour, alpha, filled=True)


def draw(game, cx, cy, k):
    """k: 0(막 나타남) → 1(내려앉음). 오른쪽 위에서 들어와 주인공 머리 위에 선다."""
    k = max(0.0, min(1.0, k))
    ease = 1 - (1 - min(1.0, k / 0.8)) ** 3
    hero = game.hero
    ground = hero.y - cy
    x = hero.x - cx + 260 * (1 - ease) + 3 * sin(game.clock * 7)
    y = ground + 130 + 230 * (1 - ease) + 2 * sin(game.clock * 11)
    # 바닥의 그림자와 탐조등
    size = 0.4 + 0.6 * ease
    box(hero.x - cx, ground, -34 * size, -4, 34 * size, 1, (0, 0, 0), 90)
    for i in range(10):
        f = i / 10
        lx = x + (hero.x - cx - x) * f
        ly = y + (ground - y) * f
        box(lx, ly, -4 - 16 * f, -3, 4 + 16 * f, 3, (255, 246, 190), round(55 * ease))
    line, body, light, glass = (20, 24, 20), (96, 116, 80), (136, 158, 108), (150, 220, 240)
    box(x, y, 10, -1, 40, 5, line)                       # 꼬리
    box(x, y, 10, 0, 39, 4, body)
    box(x, y, 36, -2, 42, 14, line)
    box(x, y, 37, -1, 41, 13, body)
    spin = 8 * abs(sin(game.clock * 31))
    box(x, y, 39 - 1, 6 - spin, 39 + 1, 6 + spin, (225, 232, 236), 220)    # 꼬리 날개
    box(x, y, -20, -11, 13, 12, line)                    # 몸통
    box(x, y, -23, -7, -20, 7, line)
    box(x, y, -19, -10, 12, 11, body)
    box(x, y, -22, -6, -19, 6, body)
    box(x, y, -19, 5, 12, 11, light)
    box(x, y, -21, -2, -11, 7, glass)                    # 조종석 창
    box(x, y, -6, -8, 5, 5, line)                        # 열린 문
    box(x, y, -4, -11, 3, -2, (255, 232, 150))
    for foot in (-14, 6):                                # 다리와 스키드
        box(x, y, foot, -16, foot + 2, -11, line)
    box(x, y, -20, -18, 14, -16, line)
    box(x, y, -3, 12, 1, 17, line)                       # 회전축
    blade = 18 + 30 * abs(cos(game.clock * 23))
    box(x, y, -1 - blade, 16, -1 + blade, 18, (230, 236, 240), 235)
    box(x, y, -49, 17, 47, 17.6, (230, 236, 240), 80)
