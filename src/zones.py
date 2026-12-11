"""벌판의 구역 (2026-12-11 사용자 "맵을 더 넓게 이용하면서 전투가 되게 하고, 맵 더 풍성하게").

끝없는 맵을 ZONE 크기 칸으로 나눈다. 칸의 왼쪽·아래에는 늘 길이 있어 길은 끝없이 이어지고,
안쪽은 구역 종류(사거리·주차장·공원·무너진 상가·보급 캠프)마다 바닥과 소품이 다르다.
배치는 (칸 번호, 판의 seed)로만 정해져 같은 자리는 늘 같다.
바닥은 칸 하나를 그림 한 장(640x640)으로 미리 합쳐 둔다(그리는 것은 화면에 보이는 몇 장뿐).
그림: assets/kenney/field (CC0), assets/areas/field."""
import random

import pico2d
import sdl2
from pico2d import pico2d as canvas
from sdl2 import sdlimage

from settings import DOT, ROOT

TILE_PX = 32                        # 바닥 타일 한 칸의 그림 점
TILES = 20                          # 구역 한 변의 타일 수
ROAD = 5                            # 그중 길(보도 포함)의 너비
ZONE_PX = TILE_PX * TILES           # 640
TILE = TILE_PX / DOT                # 54 world
ZONE = ZONE_PX / DOT                # 1080 world
ROAD_W = ROAD * TILE                # 270 world
INNER = ZONE - ROAD_W               # 810 world: 길을 뺀 안쪽

NAMES = {"street": "막힌 사거리", "parking": "버려진 주차장", "park": "공원",
         "ruins": "무너진 상가", "camp": "보급 캠프"}
WEIGHTS = {"street": 22, "parking": 22, "park": 22, "ruins": 23, "camp": 11}

KENNEY = ROOT / "assets/kenney/field"
OWN = ROOT / "assets/areas/field"
WRECKS = ROOT / "assets/area/dot"

# ---- 서 있는 것: 이름 -> (그림, 막는 상자 반폭, 반높이) world px. 0이면 막지 않는다 ----
CAR_SIDE, CAR_END = (55, 20), (32, 38)
PROPS = {
    **{f"car_{c}_{d}": (KENNEY / f"car_{c}_{d}.png", *(CAR_SIDE if d in ("left", "right") else CAR_END))
       for c in ("green", "grey", "rust") for d in ("left", "right", "up", "down")},
    "taxi_front": (KENNEY / "car_taxi_front.png", 25, 28),
    "taxi_back": (KENNEY / "car_taxi_back.png", 25, 28),
    "red_front": (KENNEY / "car_red_front.png", 25, 28),
    "red_a": (KENNEY / "car_red_a.png", 34, 22),
    "truck_side": (KENNEY / "truck_green_side.png", 36, 18),
    **{f"wreck_{i}": (WRECKS / f"wreck_{i}.png", w, h)
       for i, (w, h) in enumerate(((46, 13), (36, 13), (46, 13), (28, 18)))},
    "barrier_o": (KENNEY / "prop_barrier_orange.png", 52, 9),
    "barrier_y": (KENNEY / "prop_barrier_yellow.png", 52, 9),
    "block": (KENNEY / "prop_concrete_block.png", 26, 11),
    "barricade": (OWN / "prop_barricade.png", 33, 8),
    "rubble": (OWN / "prop_rubble.png", 25, 10),
    "dead_tree": (OWN / "prop_tree.png", 10, 7),
    **{f"tree_{k}": (KENNEY / f"prop_tree_{k}.png", 10, 8)
       for k in ("round_big", "round_small", "autumn_big", "autumn_small")},
    "bench": (KENNEY / "prop_bench.png", 52, 10),
    "fence": (KENNEY / "prop_fence_wood.png", 80, 7),
    "fence_broken": (KENNEY / "prop_fence_wood_broken.png", 80, 7),
    "mesh": (KENNEY / "prop_fence_chain_broken.png", 78, 8),
    "mesh_side": (KENNEY / "prop_fence_chain.png", 9, 48),
    "low_wall": (KENNEY / "build_wall_concrete_low.png", 78, 16),
    "lamp": (KENNEY / "prop_lamp_single.png", 6, 6),
    "lamp2": (KENNEY / "prop_lamp_double.png", 6, 6),
    "ac": (KENNEY / "prop_ac_unit.png", 20, 14),
    "machine": (KENNEY / "prop_machine.png", 20, 14),
    "box_stack": (KENNEY / "prop_box_stack.png", 20, 14),
    "box_pair": (KENNEY / "prop_box_pair.png", 20, 14),
    "tires": (KENNEY / "prop_tires_pair.png", 19, 12),
    # 막지 않는 것
    "cone": (KENNEY / "prop_cone.png", 0, 0),
    "hydrant": (KENNEY / "prop_hydrant.png", 0, 0),
    "trash": (KENNEY / "prop_trash_pile.png", 0, 0),
    "trashcan": (KENNEY / "prop_trashcan_open.png", 0, 0),
    "box": (KENNEY / "prop_box.png", 0, 0),
    "box_open": (KENNEY / "prop_box_open.png", 0, 0),
    "barrel_broken": (KENNEY / "prop_barrel_broken.png", 0, 0),
    "sign": (KENNEY / "prop_sign_round.png", 0, 0),
    "light": (KENNEY / "prop_traffic_light.png", 0, 0),
    "bush": (OWN / "prop_bush.png", 0, 0),
    # 부수는 것·터지는 것·밟는 것
    "crate": (OWN / "prop_crate.png", 13, 8),
    "barrel": (OWN / "prop_barrel.png", 10, 7),
    "puddle": (OWN / "prop_puddle.png", 0, 0),
}

# 건물: 이름 -> (너비 점, 벽, 지붕, 무너졌나, 막는 반폭, 반높이)
BUILDINGS = {
    "house_brick": (128, "brick", "red", False, 106, 76),
    "house_grey": (128, "grey", "dark", False, 106, 76),
    "house_tan": (96, "tan", "grey", False, 79, 76),
    "shop_long": (192, "brick", "dark", False, 160, 76),
    "ruin_brick": (128, "brick", None, True, 106, 32),
    "ruin_grey": (96, "grey", None, True, 79, 32),
    "ruin_tan": (128, "tan", None, True, 106, 32),
}


# ---- 그림 합치기 (SDL 표면) ----
_surfaces = {}


def surface(path):
    key = str(path)
    if key not in _surfaces:
        raw = sdlimage.IMG_Load(key.encode("utf-8"))
        s = sdl2.SDL_ConvertSurfaceFormat(raw, sdl2.SDL_PIXELFORMAT_RGBA32, 0)
        sdl2.SDL_FreeSurface(raw)
        sdl2.SDL_SetSurfaceBlendMode(s, sdl2.SDL_BLENDMODE_BLEND)
        _surfaces[key] = s
    return _surfaces[key]


def blank(w, h):
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, w, h, 32, sdl2.SDL_PIXELFORMAT_RGBA32)
    sdl2.SDL_SetSurfaceBlendMode(s, sdl2.SDL_BLENDMODE_BLEND)
    return s


def paste(dst, path, x, y, src=None):
    """x, y: 왼쪽 위. src: 원본에서 잘라 올 (x, y, w, h)."""
    s = surface(path)
    r = sdl2.SDL_Rect(int(x), int(y), 0, 0)
    cut = None if src is None else sdl2.SDL_Rect(*src)
    sdl2.SDL_BlitSurface(s, cut, dst, r)


def fill(dst, x, y, w, h, colour, alpha=255):
    """사각형. alpha < 255면 섞는다."""
    s = dst.contents
    rect = sdl2.SDL_Rect(int(x), int(y), int(w), int(h))
    if alpha >= 255:
        sdl2.SDL_FillRect(dst, rect, sdl2.SDL_MapRGBA(s.format, *colour, 255))
        return
    dot = blank(max(1, int(w)), max(1, int(h)))
    sdl2.SDL_FillRect(dot, None, sdl2.SDL_MapRGBA(dot.contents.format, *colour, alpha))
    sdl2.SDL_BlitSurface(dot, None, dst, rect)
    sdl2.SDL_FreeSurface(dot)


def to_image(s):
    tex = sdl2.SDL_CreateTextureFromSurface(canvas.renderer, s)
    sdl2.SDL_SetTextureBlendMode(tex, sdl2.SDL_BLENDMODE_BLEND)
    sdl2.SDL_FreeSurface(s)
    return canvas.Image(tex)


def building(name):
    """지붕 + 벽 + 문·창을 붙여 만든 건물 그림. 무너진 것은 벽 윗부분이 들쭉날쭉하다."""
    width, wall, roof, broken, _, _ = BUILDINGS[name]
    rng = random.Random(name)
    height = 64 if broken else 112
    s = blank(width, height)
    top = 0 if broken else 52
    wall_path = KENNEY / f"build_wall_{wall}.png"
    for x in range(0, width, 96):
        paste(s, wall_path, x, top, (0, 128 - (height - top), min(96, width - x), height - top))
    if roof:
        for x in range(0, width, 64):
            paste(s, KENNEY / f"build_roof_{roof}.png", x, 0, (0, 0, min(64, width - x), 54))
        fill(s, 0, 52, width, 3, (24, 22, 20))
        for _ in range(width // 40):                     # 지붕 위의 얼룩·환기구
            fill(s, rng.randrange(6, width - 16), rng.randrange(6, 40), rng.randrange(5, 14),
                 rng.randrange(3, 8), (20, 18, 16), 110)
        paste(s, KENNEY / "prop_vent.png", rng.randrange(12, width - 36), 14)
    openings = ["window_smashed", "window_boarded", "window_barred", "window"]
    door_at = rng.randrange(0, max(1, width // 40))
    for n, x in enumerate(range(8, width - 32, 40)):
        if broken:
            if n % 2 == 0:
                paste(s, KENNEY / f"build_{rng.choice(openings[:2])}.png", x, 28)
        elif n == door_at:
            paste(s, KENNEY / "build_door_dark.png", x, height - 48, (0, 16, 32, 48))
        else:
            paste(s, KENNEY / f"build_{rng.choice(openings)}.png", x, height - 42)
    fill(s, 0, height - 2, width, 2, (18, 16, 14))
    fill(s, 0, top, 2, height - top, (18, 16, 14))
    fill(s, width - 2, top, 2, height - top, (18, 16, 14))
    if broken:                                           # 윗부분을 뜯어낸다
        clear = sdl2.SDL_MapRGBA(s.contents.format, 0, 0, 0, 0)
        cut = rng.randrange(8, 30)
        for x in range(0, width, 6):
            cut = max(2, min(40, cut + rng.randrange(-10, 11)))
            sdl2.SDL_FillRect(s, sdl2.SDL_Rect(x, 0, 6, cut), clear)
            sdl2.SDL_FillRect(s, sdl2.SDL_Rect(x, cut, 6, 3), sdl2.SDL_MapRGBA(s.contents.format, 30, 26, 22, 255))
    return to_image(s)


# ---- 구역 종류 ----
def zone_kind(seed, i, j):
    if i in (-1, 0) and j in (-1, 0):                    # 시작 사거리를 둘러싼 네 칸은 서로 다르게
        first = ["parking", "park", "ruins", "camp"]
        random.Random(seed).shuffle(first)
        return first[(i + 1) * 2 + (j + 1)]
    rng = random.Random((i * 83492791) ^ (j * 2971215073) ^ seed ^ 0x5a5a)
    names = list(WEIGHTS)
    return rng.choices(names, [WEIGHTS[n] for n in names])[0]


def zone_rng(seed, i, j, salt=0):
    return random.Random((i * 73856093) ^ (j * 19349663) ^ seed ^ salt)


# ---- 바닥 ----
def paint(seed, i, j):
    """구역 (i, j)의 바닥 그림 한 장. 타일 좌표 (col, row)는 왼쪽 아래가 (0, 0)."""
    kind = zone_kind(seed, i, j)
    rng = zone_rng(seed, i, j, 0x1234)
    s = blank(ZONE_PX, ZONE_PX)

    def tile(name, col, row):
        paste(s, KENNEY / f"{name}.png", col * TILE_PX, ZONE_PX - (row + 1) * TILE_PX)

    def at(x, y):                                        # 안쪽 좌표(world) -> 그림 점
        return (ROAD_W + x) * DOT, ZONE_PX - (ROAD_W + y) * DOT

    def decal(name, x, y):
        img = surface(OWN / f"decal_{name}.png").contents
        px, py = at(x, y)
        paste(s, OWN / f"decal_{name}.png", px - img.w / 2, py - img.h / 2)

    sidewalk = ["tile_sidewalk"] * 8 + ["tile_sidewalk_broken_a", "tile_sidewalk_broken_b", "tile_sidewalk_drain"]
    # 안쪽 바닥
    for col in range(ROAD, TILES):
        for row in range(ROAD, TILES):
            c, r = col - ROAD, row - ROAD                # 0..14
            if kind == "parking":
                name = "tile_road"
                if c in (0, 14) or r in (0, 14):
                    name = rng.choice(sidewalk)
            elif kind == "park":
                name = rng.choice(("tile_grass_a", "tile_grass_a", "tile_grass_b"))
                if c in (6, 7, 8) or r in (7,):
                    name = rng.choice(("tile_dirt_a", "tile_dirt_b", "tile_dirt_a", "tile_dirt_sprouts"))
            elif kind == "ruins":
                name = rng.choice(("tile_concrete", "tile_concrete", "tile_concrete", "tile_gravel",
                                   "tile_sidewalk_broken_a"))
            elif kind == "camp":
                name = rng.choice(("tile_dirt_a", "tile_dirt_b", "tile_dirt_a", "tile_dirt_sprouts"))
                if 4 <= c <= 10 and 4 <= r <= 10:
                    name = "tile_gravel"
            else:                                        # 사거리: 가운데를 가로·세로 길이 지난다
                if c == 7:
                    name = "tile_road_yellow_v" if r != 7 else "tile_road"
                elif r == 7:
                    name = "tile_road_yellow_h"
                elif c in (6, 8) or r in (6, 8):
                    name = "tile_road"
                    if c in (6, 8) and r in (4, 10):
                        name = "tile_road_arrow_up" if c == 8 else "tile_road_arrow_down"
                else:
                    name = rng.choice(sidewalk)
                if (r == 7 and c in (4, 10)):
                    name = "tile_crosswalk_a"
                if (c == 7 and r in (4, 10)):
                    name = "tile_crosswalk_b"
            tile(name, col, row)
    if kind == "parking":                                # 주차 칸 선
        for row_y in (150, 405, 660):
            for k in range(6):
                x, y = at(k * 150 + 30, row_y)
                fill(s, x, y - 40, 3, 80, (176, 176, 168), 150)
            x, y = at(30, row_y)
            fill(s, x, y - 41, 750 * DOT, 3, (176, 176, 168), 110)
        for _ in range(2):
            tile("tile_parking_p", ROAD + rng.randrange(2, 13), ROAD + rng.choice((4, 9)))
    # 길: 왼쪽 세로 길, 아래 가로 길
    for k in range(TILES):
        for n in range(ROAD):
            if k >= ROAD:
                v = (rng.choice(sidewalk) if n in (0, ROAD - 1)
                     else "tile_road_yellow_v" if n == 2 else "tile_road")
                if k in (ROAD, TILES - 1) and 0 < n < ROAD - 1:
                    v = "tile_crosswalk_b"
                tile(v, n, k)
                h = (rng.choice(sidewalk) if n in (0, ROAD - 1)
                     else "tile_road_yellow_h" if n == 2 else "tile_road")
                if k in (ROAD, TILES - 1) and 0 < n < ROAD - 1:
                    h = "tile_crosswalk_a"
                tile(h, k, n)
            else:
                corner = k in (0, ROAD - 1) and n in (0, ROAD - 1)
                tile("tile_sidewalk" if corner else "tile_road", k, n)
    # 장식 층
    if kind == "park":
        for _ in range(9):
            x, y = at(rng.uniform(80, 730), rng.uniform(80, 730))
            paste(s, KENNEY / f"patch_{rng.choice(('grass', 'grass', 'dirt'))}.png", x - 48, y - 48)
        for _ in range(26):
            decal("grass", rng.uniform(40, 770), rng.uniform(40, 770))
    elif kind in ("ruins", "camp"):
        for _ in range(14 if kind == "ruins" else 7):
            decal("rubble", rng.uniform(40, 770), rng.uniform(40, 770))
    if kind == "ruins":                                  # 무너져 떨어진 지붕 조각: 잔해에 반쯤 묻혀 있다
        for _ in range(4):
            wx, wy = rng.uniform(100, 690), rng.uniform(100, 690)
            x, y = at(wx, wy)
            w, h = rng.randrange(34, 62), rng.randrange(22, 44)
            paste(s, KENNEY / f"build_roof_{rng.choice(('red', 'dark', 'grey'))}.png", x, y, (0, 0, w, h))
            for k in range(7):                           # 들쭉날쭉한 가장자리
                fill(s, x + rng.randrange(-6, w), y + rng.choice((-3, h - 5)), rng.randrange(6, 14), 7, (44, 40, 36))
            decal("rubble", wx + rng.uniform(0, 60), wy - rng.uniform(10, 60))
    for _ in range(7):
        decal("blood", rng.uniform(-240, 780), rng.uniform(-240, 780))
    for _ in range(11):
        decal("papers", rng.uniform(-240, 780), rng.uniform(-240, 780))
    for _ in range(2):                                   # 맨홀 (길 위)
        k = rng.randrange(ROAD + 1, TILES - 1)
        if rng.random() < 0.5:
            paste(s, KENNEY / "mark_manhole.png", TILE_PX * rng.choice((1, 3)), ZONE_PX - (k + 1) * TILE_PX)
        else:
            paste(s, KENNEY / "mark_manhole.png", k * TILE_PX, ZONE_PX - (rng.choice((1, 3)) + 1) * TILE_PX)
    for _ in range(26):                                  # 갈라진 금
        x, y = rng.randrange(ZONE_PX), rng.randrange(ZONE_PX)
        dx = rng.choice((-3, 3))
        for _ in range(rng.randrange(5, 16)):
            fill(s, x, y, 3, 2, (22, 22, 22), 150)
            x += dx if rng.random() < 0.75 else 0
            y += rng.choice((-2, 0, 2, 2))
    for _ in range(150):                                 # 부스러기
        c = rng.choice(((150, 146, 132), (40, 36, 32), (96, 74, 52), (120, 120, 112)))
        fill(s, rng.randrange(ZONE_PX), rng.randrange(ZONE_PX), rng.randrange(1, 4), rng.randrange(1, 3), c, 190)
    for _ in range(3):                                   # 기름 자국
        x, y = rng.randrange(20, ZONE_PX - 60), rng.randrange(20, ZONE_PX - 40)
        for w, h in ((40, 10), (28, 18), (14, 24)):
            fill(s, x + (40 - w) // 2, y + (24 - h) // 2, w, h, (8, 8, 8), 45)
    img = to_image(s)
    shade = {"park": (244, 230, 188), "camp": (255, 218, 172), "ruins": (244, 208, 172),
             "street": (246, 218, 184), "parking": (252, 226, 196)}[kind]      # 따뜻하게: 풀색 좀비가 도드라진다
    sdl2.SDL_SetTextureColorMod(img.texture, *shade)
    return img


# ---- 배치 ----
def layout(seed, i, j, add):
    """구역 (i, j)에 놓을 것들을 add(이름, x, y, ...)로 알린다. x, y는 구역 왼쪽 아래에서 world px.
    add는 다른 막는 것과 너무 붙으면 놓지 않는다(몸이 끼지 않게)."""
    kind = zone_kind(seed, i, j)
    rng = zone_rng(seed, i, j)

    def inner(name, x, y, **kw):
        return add(name, ROAD_W + x, ROAD_W + y, **kw)

    def jitter(v, d=14):
        return v + rng.uniform(-d, d)

    def barrels(x, y):
        """폭발통은 모아 둔다."""
        spots = [(0, 0), (30, 3), (13, 24), (-20, 22)]
        if inner("barrel", x, y):
            for dx, dy in spots[1:rng.randrange(3, 5)]:
                inner("barrel", x + dx, y + dy, close=True)

    def scatter(names, n, lo=40, hi=770):
        for _ in range(n):
            inner(rng.choice(names), rng.uniform(lo, hi), rng.uniform(lo, hi))

    cars = [f"car_{c}_{d}" for c in ("green", "grey", "rust") for d in ("up", "down")]
    sides = [f"car_{c}_{d}" for c in ("green", "grey", "rust") for d in ("left", "right")]

    if kind == "parking":
        barrels(*rng.choice(((250, 280), (560, 530), (400, 280))))
        for row_y in (150, 405, 660):
            for k in range(5):
                roll = rng.random()
                if roll < 0.52:
                    name = rng.choice(cars + cars + ["taxi_front", "red_front", "taxi_back"])
                    inner(name, 105 + k * 150, jitter(row_y, 10))
                elif roll < 0.58:
                    inner("crate", 105 + k * 150, row_y)
        inner("lamp2", 30, 280)
        inner("lamp2", 780, 530)
        scatter(("cone", "tires", "trash", "box"), 7)
    elif kind == "park":
        barrels(rng.uniform(560, 700), rng.uniform(100, 280))
        for x, y in ((120, 130), (300, 220), (130, 300), (660, 640), (540, 720), (710, 480),
                     (150, 650), (270, 560), (640, 160), (730, 300), (80, 520), (520, 580)):
            if rng.random() < 0.8:
                big = rng.choice(("tree_round_big", "tree_round_small", "tree_autumn_big",
                                  "tree_autumn_small", "dead_tree", "dead_tree"))
                inner(big, jitter(x, 35), jitter(y, 35))
        for x, y in ((270, 470), (540, 330)):
            inner("bench", x, y)
        for x in (110, 620):
            inner(rng.choice(("fence", "fence_broken")), jitter(x, 20), 40)
            inner(rng.choice(("fence", "fence_broken")), jitter(x, 20), 780)
        for _ in range(2):
            inner("puddle", rng.uniform(100, 700), rng.uniform(100, 700))
        inner("lamp", 320, 330)
        inner("lamp", 500, 480)
        if rng.random() < 0.7:
            inner("crate", rng.uniform(100, 700), rng.uniform(100, 700))
        scatter(("bush",), 16)
        scatter(("trashcan", "trash"), 3)
    elif kind == "ruins":
        barrels(jitter(405, 30), jitter(390, 30))
        houses = ["house_brick", "house_grey", "house_tan", "shop_long", "shop_long",
                  "ruin_brick", "ruin_grey", "ruin_tan"]
        for x, y in ((170, 170), (640, 180), (180, 610), (625, 620)):
            if rng.random() < 0.9:
                if not inner(rng.choice(houses), jitter(x, 18), jitter(y, 24)):
                    inner("house_tan", x, y)
        for x, y in ((405, 90), (405, 700), (80, 395), (730, 395)):     # 골목 어귀의 잔해: 병목
            roll = rng.random()
            if roll < 0.35:
                inner("low_wall", x, y)
            elif roll < 0.65:
                inner("rubble", jitter(x), jitter(y))
        for _ in range(2):
            inner("crate", rng.uniform(280, 530), rng.uniform(260, 540))
        if rng.random() < 0.5:
            inner("puddle", rng.uniform(300, 500), rng.uniform(300, 500))
        scatter(("barrel_broken", "box_open", "trash", "trash", "box", "ac", "tires"), 14)
    elif kind == "camp":
        for x in (150, 660):                             # 둘레: 네 변 가운데가 크게 열려 있다
            inner("fence", x, 60)
            inner(rng.choice(("fence", "fence_broken")), x, 750)
        for y in (140, 215, 590, 665):
            inner("block", 45, y)
            inner("block", 765, y)
        inner("fire", 405, 385)                          # 먼저: 둘레를 비워 둔다
        inner("truck_side", 240, 560)
        inner("car_green_left", 590, 560)
        inner("box_stack", 230, 260)
        inner("box_pair", 290, 215)
        inner("machine", 590, 250)
        for x, y in ((330, 480), (500, 470), (470, 290), (330, 330), (560, 380)):
            if rng.random() < 0.8:
                inner("crate", jitter(x), jitter(y))
        barrels(190, 400)
        inner("block", 405, 150)
        inner("block", 405, 660)
        inner("lamp2", 160, 170)
        inner("lamp2", 660, 660)
        scatter(("box", "box_open", "tires", "cone", "trashcan"), 9, 120, 690)
    else:                                                # 사거리: 차들이 엉켜 있다
        c = 405
        barrels(c + rng.choice((-150, 120)), c + rng.choice((-150, 120)))
        for x, y in ((120, c - 25), (250, c + 40), (600, c - 35), (720, c + 30)):
            if rng.random() < 0.75:
                inner(rng.choice(sides + ["wreck_0", "wreck_2", "truck_side"]), jitter(x, 20), jitter(y, 12))
        for x, y in ((c - 35, 130), (c + 40, 270), (c - 30, 590), (c + 35, 730)):
            if rng.random() < 0.7:
                inner(rng.choice(cars + ["wreck_3", "taxi_back"]), jitter(x, 10), jitter(y, 20))
        for x, y in ((c - 100, c + 105), (c + 105, c - 105)):
            inner(rng.choice(("barrier_o", "barrier_y")), x, y)
        for x, y in ((250, 250), (565, 250), (250, 565), (565, 565)):
            add_name = rng.choice(("light", "sign", "hydrant"))
            inner(add_name, x, y)
        for x, y in ((140, 150), (670, 660)):
            if rng.random() < 0.75:
                inner(rng.choice(("house_tan", "house_grey", "ruin_brick")), x, y)
        inner("lamp", 250, 700)
        inner("lamp", 580, 100)
        if rng.random() < 0.6:
            inner("crate", rng.uniform(80, 250), rng.uniform(550, 750))
        scatter(("cone", "cone", "trash", "box_open", "tires"), 9)

    # 길 위에 버려진 것: 가끔
    if rng.random() < 0.35:
        add(rng.choice(sides + ["wreck_0", "wreck_1", "wreck_2"]), rng.uniform(420, 900), rng.choice((95, 175)))
    if rng.random() < 0.35:
        add(rng.choice(cars), rng.choice((85, 185)), rng.uniform(420, 900))
    if rng.random() < 0.2:
        add(rng.choice(("barricade", "barrier_o", "barrier_y")), rng.uniform(420, 900), rng.uniform(80, 190))
    for _ in range(3):
        add(rng.choice(("cone", "trash", "box", "bush")), rng.uniform(280, 1060), rng.choice((20, 250)))
