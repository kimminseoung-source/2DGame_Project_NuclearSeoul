"""벌판에 놓인 것들 (2026-12-10 사용자 "맵에 아무것도 없는데 좀 맵에 이것저것 넣고 가능하게끔").

- 길을 막는 것: 버려진 차, 바리케이드, 죽은 나무, 잔해 (주인공도 좀비도 돌아서 간다)
- 부수는 것: 보급 상자 (부딪히거나 쏘면 결정이 쏟아지고 가끔 회복약)
- 터지는 것: 붉은 폭발통 (쏘면 주변 좀비를 날린다. 가까이 있으면 나도 다친다)
- 밟는 것: 초록 웅덩이 (누구든 느려진다)
- 풍경: 덤불

벌판은 끝이 없어서 CELL 크기 칸마다 그 칸 번호로 정해지는 배치를 필요할 때 만든다(같은 자리는 늘 같다).
부서진 것은 기억해 둔다. 길찾기(area.BLOCKS)는 쓰지 않고, 겹친 몸을 타원 밖으로 밀어낸다."""
import random
from math import hypot

import pico2d

from settings import DOT, ROOT

CELL = 230                 # world px
CLEAR_START = 190          # 시작 자리 둘레는 비운다
PUDDLE_SLOW = 0.55         # 웅덩이 안에서 가는 거리의 비율

# kind: (가중치, 막는 타원 반지름 (가로, 세로) 또는 None)
KINDS = {
    "car":       (13, (44, 13)),
    "barricade": (9, (33, 8)),
    "tree":      (14, (9, 7)),
    "rubble":    (9, (25, 10)),
    "bush":      (18, None),
    "puddle":    (10, None),
    "crate":     (9, (13, 8)),
    "barrel":    (8, (10, 7)),
}
PUDDLE_R = (50, 24)


class Thing:
    def __init__(self, kind, x, y, look=0):
        self.kind, self.x, self.y, self.look = kind, x, y, look
        self.radius = KINDS[kind][1]
        self.gone = False
        # 총이 겨눌 때 쓰는 값 (좀비와 같은 이름)
        self.scale = 0.45
        self.state = "idle"

    @property
    def alive(self):
        return not self.gone

    @property
    def breakable(self):
        return self.kind in ("crate", "barrel")


class Field:
    def __init__(self, start, seed=None):
        self.start = start
        self.seed = random.randrange(1 << 30) if seed is None else seed
        self.cells = {}
        folder = ROOT / "assets/areas/field"
        self.images = {k: pico2d.load_image(str(folder / f"prop_{k}.png"))
                       for k in KINDS if k != "car"}
        self.shadow = pico2d.load_image(str(folder / "shadow.png"))
        wrecks = ROOT / "assets/area/dot"
        self.cars = [pico2d.load_image(str(wrecks / f"wreck_{i}.png")) for i in range(4)]

    def cell(self, i, j):
        got = self.cells.get((i, j))
        if got is None:
            rng = random.Random((i * 73856093) ^ (j * 19349663) ^ self.seed)
            got = []
            roll = rng.random()
            count = 0 if roll < 0.35 else 1 if roll < 0.85 else 2
            names = list(KINDS)
            weights = [KINDS[k][0] for k in names]
            for n in range(count):
                kind = rng.choices(names, weights)[0]
                # 두 개면 칸의 왼쪽·오른쪽에 나눠 겹치지 않게
                x = (i + (rng.uniform(0.15, 0.85) if count == 1 else rng.uniform(0.1, 0.35) + 0.5 * n)) * CELL
                y = (j + rng.uniform(0.15, 0.85)) * CELL
                if hypot(x - self.start[0], y - self.start[1]) < CLEAR_START:
                    continue
                got.append(Thing(kind, x, y, rng.randrange(4)))
            self.cells[(i, j)] = got
        return got

    def near(self, x, y, dx, dy):
        """(x, y)에서 가로 dx, 세로 dy 안의 것들 (부서진 것 제외)."""
        for i in range(int((x - dx) // CELL), int((x + dx) // CELL) + 1):
            for j in range(int((y - dy) // CELL), int((y + dy) // CELL) + 1):
                for t in self.cell(i, j):
                    if not t.gone and abs(t.x - x) <= dx and abs(t.y - y) <= dy:
                        yield t

    def image(self, t):
        return self.cars[t.look] if t.kind == "car" else self.images[t.kind]

    def standing(self, x, y, dx, dy):
        """play.draw_world의 self.standing 모양: 서 있는 것들을 인물과 앞뒤 순서를 맞춰 그리게."""
        out = []
        for t in self.near(x, y, dx, dy):
            if t.kind == "puddle":
                continue
            img = self.image(t)
            w = img.w / DOT
            foot = t.y - (t.radius[1] if t.radius else 6)
            out.append((t.y, "block", ((t.x - w / 2, foot, t.x + w / 2, t.y), img, None)))
        return out

    def draw_flat(self, cx, cy, view_w, view_h):
        """바닥에 깔리는 것: 웅덩이, 그리고 서 있는 것들의 발밑 그림자(떠 보이지 않게)."""
        for t in self.near(cx + view_w / 2, cy + view_h / 2, view_w / 2 + 70, view_h / 2 + 50):
            if t.kind == "puddle":
                img = self.images["puddle"]
                img.draw(t.x - cx, t.y - cy, img.w / DOT, img.h / DOT)
            else:
                w = self.image(t).w / DOT * 1.15
                foot = t.y - (t.radius[1] if t.radius else 6)
                if t.kind == "tree":                      # 나무는 줄기 밑에만
                    w *= 0.5
                self.shadow.draw(t.x - cx, foot - cy + 2, w, max(10.0, w * 0.26))

    def in_puddle(self, x, y):
        for t in self.near(x, y, PUDDLE_R[0], PUDDLE_R[1]):
            if t.kind == "puddle" and ((x - t.x) / PUDDLE_R[0]) ** 2 + ((y - t.y) / PUDDLE_R[1]) ** 2 < 1:
                return True
        return False

    def push_out(self, body, size):
        """몸이 막는 것과 겹치면 밖으로 밀고, 옆으로 조금 흘려 돌아가게 한다."""
        for t in self.near(body.x, body.y, 70, 40):
            if t.radius is None:
                continue
            small = 1.0 if size < 1.2 else 0.5               # 덩치·보스는 반쯤 타고 넘는다
            rx, ry = t.radius[0] * small + 7 * size * small, t.radius[1] * small + 4 * size * small
            dx, dy = body.x - t.x, body.y - t.y
            d = hypot(dx / rx, dy / ry)
            if d >= 1:
                continue
            if d < 0.01:
                dx, dy, d = 1.0, 0.0, 1.0 / rx
            body.x = t.x + dx / d
            body.y = t.y + dy / d
            if abs(dx / rx) < abs(dy / ry):          # 위·아래에서 막힘: 가까운 옆으로
                body.x += 1.3 if dx >= 0 else -1.3
            else:
                body.y += 1.0 if dy >= 0 else -1.0
