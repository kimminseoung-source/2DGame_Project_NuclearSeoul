"""탈출 연출: 보스를 쓰러뜨리면 구조 헬기가 주인공 위로 내려온다 (판정 없음).
몸체 그림은 tools/map/helicopter.py, 회전 날개·그림자·바람 먼지·구조줄은 여기서 움직인다."""
from math import cos, pi, sin

import pico2d

from settings import DOT, ROOT

U = 0.97 / DOT           # 헬기의 그림 점 크기 (world): 몸체가 차 길이의 2.5배쯤 (예전 1.35/DOT 는 3.5배라 너무 컸다)
W, H = 192, 96
PIVOT, TAIL, DOOR = (78, 11), (178, 28), (80, 65)      # 그림 안의 자리 (왼쪽 위 기준)
_body = None


def box(x, y, left, bottom, right, top, colour, alpha=255):
    pico2d.draw_rectangle(x + left * U, y + bottom * U, x + right * U, y + top * U, *colour, alpha, filled=True)


def disc(x, y, rx, ry, colour, alpha):
    """납작한 원 (가로줄 아홉 개)."""
    for k in range(-4, 5):
        w = rx * (1 - (k / 4.6) ** 2) ** 0.5
        pico2d.draw_rectangle(x - w, y + (k - 0.5) * ry / 4.5, x + w, y + (k + 0.5) * ry / 4.5 - 0.05,
                              *colour, alpha, filled=True)


def blade(x, y, angle, length):
    """돌아가는 날개 한 장: 납작한 원 위의 방향으로, 끝은 노랗게."""
    dx, dy = cos(angle) * length, sin(angle) * length * 0.13
    n = 34
    for i in range(1, n + 1):
        f = i / n
        thick = 2.6 - 1.0 * f
        box(x + dx * f * U, y + dy * f * U, -2.6, -thick, 2.6, thick, (16, 18, 18), 235)
    for i in range(1, n + 1):
        f = i / n
        box(x + dx * f * U, y + dy * f * U, -2.2, -0.9, 2.2, 0.9, (240, 196, 60) if f > 0.88 else (206, 214, 220))


def draw(game, cx, cy, k, at=None):
    """k: 0(막 나타남) → 1(내려앉음). 오른쪽 위에서 들어와 주인공(at을 주면 그 자리) 머리 위에 선다."""
    global _body
    if _body is None:
        _body = pico2d.load_image(str(ROOT / "assets/areas/field/heli.png"))
    k = max(0.0, min(1.0, k))
    ease = 1 - (1 - min(1.0, k / 0.8)) ** 3
    hero = at or game.hero
    t = game.clock
    gx, ground = hero.x - cx, hero.y - cy
    # 몸체 그림의 왼쪽 위
    left = gx - DOOR[0] * U + 300 * (1 - ease) + 3 * sin(t * 7)
    top = ground + 175 + 240 * (1 - ease) + 2.5 * sin(t * 11)

    def spot(p):
        return left + p[0] * U, top - p[1] * U
    mid = left + 82 * U
    # 바닥 그림자 (가까울수록 진하다)
    for share, a in ((1.0, 40), (0.72, 50), (0.42, 55)):
        disc(mid + 6, ground - 8, 76 * share, 20 * share, (0, 0, 0), round(a * (0.35 + 0.65 * ease)))
    # 날개 바람: 바깥으로 퍼지는 먼지 고리 세 겹
    for n in range(3):
        f = (t * 1.4 + n / 3) % 1
        for i in range(30):
            a = i / 30 * 2 * pi + n * 0.7
            wob = 1 + 0.12 * sin(i * 5.3 + n)
            r = (32 + 86 * f) * wob
            size = (3.6 - 2.4 * f) * (1 + (i % 3) * 0.35)
            box(mid + cos(a) * r, ground - 8 + sin(a) * r * 0.36 + 7 * f * (i % 2), -size, -size * 0.6, size,
                size * 0.6, (206, 192, 162) if i % 3 else (150, 136, 112), round(190 * ease * (1 - f)))
    # 탐조등
    dx0, dy0 = spot(DOOR)
    for i in range(10):
        f = i / 9
        pico2d.draw_rectangle(dx0 + (gx - dx0) * f - 10 - 30 * f, dy0 + (ground - dy0) * f - 7,
                              dx0 + (gx - dx0) * f + 10 + 30 * f, dy0 + (ground - dy0) * f + 7,
                              255, 244, 190, round(26 * ease), filled=True)
    # 구조줄: 문에서 내려와 흔들린다
    reach = max(0.0, min(1.0, (k - 0.55) / 0.3))
    if reach > 0:
        length = (dy0 - ground - 6) * reach
        steps = max(1, int(length / (5 * U)))
        for i in range(steps + 1):
            f = i / steps
            sway = sin(t * 4.5 + f * 2.2) * 7 * f
            y = dy0 - length * f
            for side in (-6, 6):
                box(dx0 + sway + side * U, y, -1.4, -4, 1.4, 1, (30, 22, 14))
                box(dx0 + sway + side * U, y, -0.7, -4, 0.7, 1, (214, 178, 110))
            box(dx0 + sway, y, -6.5, -1, 6.5, 0.8, (236, 204, 140))
    # 몸체
    _body.draw(left + W * U / 2, top - H * U / 2, W * U, H * U)
    # 꼬리 날개: 두 장이 돈다
    x, y = spot(TAIL)
    disc(x, y, 17 * U, 17 * U, (220, 228, 232), 45)
    for n in (0, 1):
        a = t * 24 + n * pi / 2
        for i in range(-8, 9):
            box(x + cos(a) * i * 2 * U, y + sin(a) * i * 2 * U, -1.3, -1.3, 1.3, 1.3, (232, 236, 238), 220)
    box(x, y, -2.5, -2.5, 2.5, 2.5, (20, 22, 20))
    # 큰 날개: 흐릿한 원 + 도는 날개 네 장
    x, y = spot(PIVOT)
    y += 3 * U
    disc(x, y, 106 * U, 14 * U, (214, 224, 232), 38)
    for n in range(4):
        blade(x, y, t * 17 + n * pi / 2, 106)
    box(x, y, -5, -3, 5, 3, (16, 18, 18))
    box(x, y, -2.5, -1, 2.5, 4, (150, 158, 164))
