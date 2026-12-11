"""벌판에 놓인 것들 (2026-12-10 사용자 "맵에 아무것도 없는데 좀 맵에 이것저것 넣고 가능하게끔",
2026-12-11 "맵 더 풍성하게" -> 구역 배치는 zones.py).
- 길을 막는 것: 차, 바리케이드, 나무, 잔해, 벽, 건물 (주인공도 좀비도 돌아서 간다)
- 부수는 것: 보급 상자 (부딪히거나 쏘면 결정이 쏟아지고 가끔 회복약)
- 터지는 것: 붉은 폭발통 (쏘면 주변 좀비를 날린다. 가까이 있으면 나도 다친다)
- 밟는 것: 초록 웅덩이 (누구든 느려진다)
- 풍경: 덤불·쓰레기·표지판, 캠프의 모닥불

벌판은 끝이 없어서 구역(zones.ZONE)마다 번호로 정해지는 배치를 필요할 때 만든다(같은 자리는 늘 같다).
부서진 것은 기억해 둔다. 길찾기는 쓰지 않고, 겹친 몸을 둥근 상자 밖으로 밀어내며 옆으로 흘린다."""
import random
from math import hypot, sin

import pico2d

import zones
from settings import DOT, ROOT

CLEAR_START = 200          # 시작 자리 둘레는 비운다
PUDDLE_SLOW = 0.55         # 웅덩이 안에서 가는 거리의 비율
PUDDLE_R = (50, 24)
BIN = 270                  # world px: 가까운 것 찾기용 칸
GAP = 30                   # 막는 것끼리 적어도 이만큼 (몸이 끼지 않게)
MAX_HALF = (165, 80)       # 가장 큰 막는 상자의 반폭·반높이
ROUND = 14                 # 막는 상자 모서리의 둥글기
SLIDE = 1.5                # 막혔을 때 옆으로 흐르는 거리 (world px / 프레임)
HERO_BOX = 0.8             # 주인공이 부딪치는 상자의 크기 몫
GROUND_KEEP = 14           # 바닥 그림을 이만큼만 기억


FLIPPABLE = {"trash", "trashcan", "box", "box_open", "tires", "block", "rubble", "barrel_broken", "box_stack",
             "box_pair", "cone", "bush", "low_wall", "crate", "hydrant", "ac", "machine", "bench", "dead_tree"}


class Mirror:
    """좌우 반전해서 그리는 그림 (같은 w·h·draw)."""
    def __init__(self, img):
        self.img = img

    @property
    def w(self):
        return self.img.w

    @property
    def h(self):
        return self.img.h

    def draw(self, x, y, w=None, h=None):
        self.img.composite_draw(0, "h", x, y, w if w is not None else self.img.w, h if h is not None else self.img.h)


class Thing:
    def __init__(self, kind, x, y, art=None, half=None, foot=0.0):
        self.kind, self.x, self.y, self.art = kind, x, y, art
        self.radius = half                 # 막는 상자의 (반폭, 반높이). None이면 지나간다
        self.foot = foot                   # 그림 아래쪽 = y - foot
        self.gone = False
        # 총이 겨눌 때 쓰는 값 (좀비와 같은 이름)
        self.scale = 0.45
        self.state = "idle"

    @property
    def alive(self):
        return not self.gone

    @property
    def breakable(self):
        return self.kind in ("crate", "barrel", "pump")


class Field:
    def __init__(self, start, seed=None):
        self.start = start
        self.seed = random.randrange(1 << 30) if seed is None else seed
        # 시작 자리는 길이 만나는 곳의 한가운데
        self.origin = (start[0] - zones.ROAD_W / 2, start[1] - zones.ROAD_W / 2)
        self.made = set()                  # 만든 구역
        self.bins = {}                     # (칸) -> [Thing]
        self.images = {}
        self.flips = {}
        self.ground = {}                  # (i, j) -> 바닥 그림 (오래 안 쓴 것부터 버림)
        self.shadow = pico2d.load_image(str(ROOT / "assets/areas/field/shadow.png"))
        self.scorches = []                 # 터진 차의 그을음 (x, y)
        # 시작 화면: 모닥불 하나와 가로등 하나 (따뜻한 빛, 막지 않는다)
        self.put(Thing("fire", start[0] - 150, start[1] + 86))
        self.put(Thing("deco", start[0] + 178, start[1] - 52, "lamp", None, 6))

    # ---- 구역 ----
    def zone_of(self, x, y):
        return int((x - self.origin[0]) // zones.ZONE), int((y - self.origin[1]) // zones.ZONE)

    def zone_name(self, x, y):
        """(구역 번호, 종류, 이름). 길 위는 None."""
        i, j = self.zone_of(x, y)
        if (x - self.origin[0]) - i * zones.ZONE < zones.ROAD_W or (y - self.origin[1]) - j * zones.ZONE < zones.ROAD_W:
            return None
        kind = zones.zone_kind(self.seed, i, j)
        place = zones.landmarks.pick(self.seed, i, j)
        if place is not None:
            return (i, j), place, zones.landmarks.KINDS[place][0]
        return (i, j), kind, zones.NAMES[kind]

    def image(self, name):
        got = self.images.get(name)
        if got is None:
            if name in zones.BUILDINGS:
                got = zones.building(name)
            else:
                got = pico2d.load_image(str(zones.PROPS[name][0]))
            self.images[name] = got
        return got

    def make(self, i, j):
        if (i, j) in self.made:
            return
        self.made.add((i, j))
        ox, oy = self.origin[0] + i * zones.ZONE, self.origin[1] + j * zones.ZONE
        solids = []                        # 이 구역에서 막는 것 (x, y, 반폭, 반높이)

        def add(name, x, y, close=False):
            wx, wy = ox + x, oy + y
            if hypot(wx - self.start[0], wy - self.start[1]) < CLEAR_START:
                return False
            if name == "fire":
                self.put(Thing("fire", wx, wy))
                solids.append((wx, wy, 34, 24))               # 막지는 않지만 위에 아무것도 놓지 않는다
                return True
            if name in zones.BUILDINGS:
                hw, hh = zones.BUILDINGS[name][4:]
                kind = "solid"
            else:
                hw, hh = zones.PROPS[name][1:]
                kind = (name if name in ("crate", "barrel", "pump", "puddle", "cache")
                        else "solid" if hw else "deco")
            if hw and not close:
                for sx, sy, sw, sh in solids:
                    if abs(wx - sx) < hw + sw + GAP and abs(wy - sy) < hh + sh + GAP:
                        return False
            elif not hw and any(abs(wx - sx) < sw and abs(wy - sy) < sh + 8 for sx, sy, sw, sh in solids):
                return False                                  # 풍경은 막는 것 위에 겹치지 않게
            if hw:
                solids.append((wx, wy, hw, hh))
            foot = hh + (4 if name in zones.BUILDINGS else 2) if hw else 6
            self.put(Thing(kind, wx, wy, name, (hw, hh) if hw else None, foot))
            return True

        zones.layout(self.seed, i, j, add)

    def put(self, t):
        self.bins.setdefault((int(t.x // BIN), int(t.y // BIN)), []).append(t)

    def near(self, x, y, dx, dy):
        """(x, y)에서 가로 dx, 세로 dy 안의 것들 (부서진 것 제외)."""
        a, b = self.zone_of(x - dx, y - dy), self.zone_of(x + dx, y + dy)
        for i in range(a[0], b[0] + 1):
            for j in range(a[1], b[1] + 1):
                if (i, j) not in self.made:
                    self.make(i, j)
        for i in range(int((x - dx) // BIN), int((x + dx) // BIN) + 1):
            for j in range(int((y - dy) // BIN), int((y + dy) // BIN) + 1):
                for t in self.bins.get((i, j), ()):
                    if not t.gone and abs(t.x - x) <= dx and abs(t.y - y) <= dy:
                        yield t

    # ---- 그리기 ----
    def mirrored(self, img):
        got = self.flips.get(id(img))
        if got is None:
            got = self.flips[id(img)] = Mirror(img)
        return got

    def standing(self, x, y, dx, dy):
        """play.draw_world의 self.standing 모양: 서 있는 것들을 인물과 앞뒤 순서를 맞춰 그리게."""
        out = []
        for t in self.near(x, y, dx + 150, dy + 120):
            if t.kind in ("puddle", "fire"):
                continue
            img = self.image(t.art)
            if t.art in FLIPPABLE and (int(t.x) * 7 + int(t.y) * 13) % 2:
                img = self.mirrored(img)                     # 같은 소품이 반복돼 보이지 않게 절반은 좌우 반전
            w, h = img.w / DOT, img.h / DOT
            foot = t.y - t.foot
            out.append((t.y, "block", ((t.x - w / 2, foot, t.x + w / 2, foot + h), img, None)))
        return out

    def draw_ground(self, cx, cy, view_w, view_h):
        """구역 바닥: 보이는 칸의 그림을 붙인다."""
        a, b = self.zone_of(cx, cy), self.zone_of(cx + view_w, cy + view_h)
        size = zones.ZONE
        for i in range(a[0], b[0] + 1):
            for j in range(a[1], b[1] + 1):
                img = self.ground.pop((i, j), None)
                if img is None:
                    img = zones.paint(self.seed, i, j)
                    while len(self.ground) >= GROUND_KEEP:
                        del self.ground[next(iter(self.ground))]
                self.ground[(i, j)] = img          # 맨 뒤로 = 방금 씀
                left = round((self.origin[0] + i * size - cx) * DOT) / DOT
                bottom = round((self.origin[1] + j * size - cy) * DOT) / DOT
                img.draw(left + size / 2, bottom + size / 2, size + 2, size + 2)

    def draw_flat(self, cx, cy, view_w, view_h):
        """바닥에 깔리는 것: 웅덩이·모닥불, 그리고 서 있는 것들의 발밑 그림자(떠 보이지 않게)."""
        now = pico2d.get_time()
        for x, y in self.scorches:
            for w, h, a in ((88, 30, 80), (66, 44, 80), (40, 22, 140)):
                pico2d.draw_rectangle(x - cx - w, y - cy - h, x - cx + w, y - cy + h, 10, 8, 6, a, filled=True)
        for t in self.near(cx + view_w / 2, cy + view_h / 2, view_w / 2 + 170, view_h / 2 + 100):
            if t.kind == "puddle":
                img = self.image("puddle")
                img.draw(t.x - cx, t.y - cy, img.w / DOT, img.h / DOT)
            elif t.kind == "fire":
                self.draw_fire(t.x - cx, t.y - cy, now)
            elif t.kind == "cache":                          # 금빛 바닥: 멀리서도 눈에 띈다
                x, y, k = t.x - cx, t.y - cy, 1 + 0.14 * sin(now * 5)
                for w, h, a in ((34, 10, 46), (26, 15, 52), (15, 18, 60)):
                    pico2d.draw_rectangle(x - w * k, y - h * k, x + w * k, y + h * k, 255, 206, 70, a, filled=True)
                pico2d.draw_rectangle(x - 2, y + 24, x + 2, y + 70 + 8 * sin(now * 3), 255, 220, 110, 90, filled=True)
            else:
                w = self.image(t.art).w / DOT * 1.12
                if t.art.startswith("tree") or t.art in ("dead_tree", "lamp", "lamp2"):
                    w *= 0.5                                  # 줄기 밑에만
                self.shadow.draw(t.x - cx, t.y - t.foot - cy + 3, w, max(10.0, min(34.0, w * 0.24)))

    def draw_fire(self, x, y, now):
        flick = 1 + 0.08 * sin(now * 13) + 0.05 * sin(now * 31)
        for r, alpha in ((74, 14), (52, 20), (32, 30)):       # 바닥에 번지는 빛
            r *= flick
            for k, share in ((0.35, 1.0), (0.68, 0.78), (0.95, 0.4)):
                pico2d.draw_rectangle(x - r * share, y - r * 0.55 * k, x + r * share, y + r * 0.55 * k,
                                      255, 150, 60, alpha, filled=True)
        for dx in (-9, 0, 9):                                 # 장작
            pico2d.draw_rectangle(x + dx - 6, y - 5, x + dx + 6, y + 1, 58, 40, 28, filled=True)
        for i in range(5):                                    # 불꽃
            h = 8 + 12 * abs(sin(now * (7 + i) + i * 2))
            fx = x + (i - 2) * 4
            pico2d.draw_rectangle(fx - 3, y, fx + 3, y + h * (1 - abs(i - 2) * 0.22), 240, 96, 30, 235, filled=True)
            pico2d.draw_rectangle(fx - 1.5, y, fx + 1.5, y + h * 0.5, 255, 214, 90, filled=True)

    # ---- 부딪힘 ----
    def in_puddle(self, x, y):
        for t in self.near(x, y, PUDDLE_R[0], PUDDLE_R[1]):
            if t.kind == "puddle" and ((x - t.x) / PUDDLE_R[0]) ** 2 + ((y - t.y) / PUDDLE_R[1]) ** 2 < 1:
                return True
        return False

    def free(self, x, y, room):
        """둘레 room 안에 막는 것이 없는 자리인가."""
        for t in self.near(x, y, MAX_HALF[0] + room, MAX_HALF[1] + room):
            if t.radius and abs(t.x - x) < t.radius[0] + room and abs(t.y - y) < t.radius[1] + room:
                return False
        return True

    def push_out(self, body, size, goal=None, was=None):
        """몸이 막는 것과 겹치면 밖으로 밀고, 옆으로 흘려 돌아가게 한다.
        goal: 이 몸이 가려는 곳 (좀비 = 주인공). was: 움직이기 전 자리 (주인공)."""
        small = 1.0 if size < 1.2 else 0.5               # 덩치·보스는 반쯤 타고 넘는다
        r, ry = 7 * size * small, 4 * size * small
        flat = r / ry                                    # 세로는 눌러서: 위아래 여유가 좁다
        for t in self.near(body.x, body.y, MAX_HALF[0] + r, MAX_HALF[1] + ry):
            if t.radius is None:
                continue
            hw, hh = t.radius[0] * small, t.radius[1] * small
            if was is not None:                          # 주인공은 모서리에 덜 걸리게 조금 작게 부딪친다
                hw, hh = hw * HERO_BOX, hh * HERO_BOX
            dx, dy = body.x - t.x, body.y - t.y
            if abs(dx) >= hw + r or abs(dy) >= hh + ry:
                continue
            tall = hh * flat
            sy = dy * flat
            corner = min(ROUND, hw, tall)
            qx = max(corner - hw, min(hw - corner, dx))
            qy = max(corner - tall, min(tall - corner, sy))
            vx, vy = dx - qx, sy - qy
            d = hypot(vx, vy)
            reach = corner + r
            if d >= reach:
                continue
            if d > 0.01:
                nx, ny = vx / d, vy / d
                body.x, body.y = t.x + qx + nx * reach, t.y + (qy + ny * reach) / flat
            elif hw + r - abs(dx) < tall + r - abs(sy):      # 깊이 들어감: 가까운 면으로
                nx, ny = (1 if dx >= 0 else -1), 0
                body.x = t.x + nx * (hw + r)
            else:
                nx, ny = 0, (1 if dy >= 0 else -1)
                body.y = t.y + ny * (hh + ry)
            front = abs(ny) > abs(nx)                    # 위·아래 면에 막힘 -> 옆으로
            if goal is not None:
                gx, gy = goal[0] - t.x, goal[1] - t.y
                if front:
                    way = gx if abs(gx) > hw + r else dx
                    body.x += SLIDE if way >= 0 else -SLIDE
                else:
                    way = gy if abs(gy) > hh + ry else dy
                    body.y += SLIDE * 0.8 if way >= 0 else -SLIDE * 0.8
            elif was is not None:                        # 주인공: 정면으로 부딪칠 때만 살짝 비켜 준다
                mx, my = body.x - was[0], body.y - was[1]
                if front and abs(mx) < 0.4:
                    body.x += SLIDE if dx >= 0 else -SLIDE
                elif not front and abs(my) < 0.4:
                    body.y += SLIDE * 0.8 if dy >= 0 else -SLIDE * 0.8
