"""드물게 섞이는 눈에 띄는 장소 (2026-12-12 사용자 "맵도 너무 반복적이지 않으면 좋을 것 같고").
구역 하나를 통째로 쓴다. 장소마다 보상 상자(cache)가 있어 들를 이유가 있다. 그림: tools/map/landmark_art.py.
zones.py 가 부른다: pick(어느 칸이 어떤 장소인가), layout(서 있는 것), ground(바닥 무늬)."""
import random

from settings import ROOT

ART = ROOT / "assets/areas/field"
CHANCE = 0.12                        # 보통 칸이 장소가 될 확률
# 이름 -> (화면에 뜨는 이름, 바닥을 빌려 올 구역 종류)
KINDS = {"bus": ("넘어진 버스", "street"), "gas": ("버려진 주유소", "parking"),
         "collapse": ("무너진 백화점", "ruins"), "checkpoint": ("뚫린 검문소", "street"),
         "heli": ("추락한 헬기", "park"), "playground": ("놀이터", "park")}
# 시작 둘레의 칸: 이 가운데 세 곳은 반드시 장소 (한 판에 한 번은 만나게)
NEAR = ((1, 0), (1, -1), (-2, 0), (-2, -1), (0, 1), (-1, 1), (0, -2), (-1, -2))
# 서 있는 것: 이름 -> (그림, 막는 상자 반폭, 반높이)
PROPS = {name: (ART / f"lm_{name}.png", w, h) for name, w, h in (
    ("bus", 150, 30), ("pump", 13, 9), ("gas_sign", 8, 7), ("gas_roof", 110, 12), ("collapse", 162, 48),
    ("booth", 32, 17), ("sandbags", 62, 13), ("gate", 70, 9), ("heli", 135, 36), ("slide", 46, 11),
    ("swing", 62, 9), ("roundabout", 38, 14), ("cache", 0, 0))}


def pick(seed, i, j):
    """칸 (i, j)의 장소 이름 또는 None. 시작 사거리를 둘러싼 네 칸에는 없다."""
    if i in (-1, 0) and j in (-1, 0):
        return None
    first = random.Random(seed ^ 0x77aa)
    spots = first.sample(NEAR, 3)
    names = first.sample(list(KINDS), 3)
    if (i, j) in spots:
        return names[spots.index((i, j))]
    rng = random.Random((i * 49979687) ^ (j * 86028121) ^ seed ^ 0x77aa)
    if rng.random() < CHANCE:
        return rng.choice(list(KINDS))
    return None


def layout(name, inner, rng, scatter):
    """inner(이름, x, y, close=False): 안쪽(810x810) 좌표에 놓는다."""
    def put(what, x, y):
        inner(what, x, y, close=True)

    if name == "bus":
        put("bus", 405, 470)
        put("cache", 405, 345)
        put("wreck_0", 150, 380)
        put("car_rust_up", 660, 560)
        put("car_grey_left", 610, 290)
        for x in (215, 285, 525, 595):
            put("cone", x, 380 - abs(x - 405) // 4)
        put("barrel", 200, 520)
        put("barrel", 230, 525)
        put("crate", 560, 640)
        put("lamp", 140, 650)
        put("lamp", 680, 150)
        scatter(("box", "box_open", "trash", "tires"), 10)
    elif name == "gas":
        put("gas_roof", 405, 590)
        put("gas_sign", 150, 600)
        put("house_tan", 650, 650)
        for x in (285, 405, 525):                      # 터지는 주유기
            put("pump", x, 440)
        put("cache", 405, 530)
        put("car_grey_left", 250, 300)
        put("taxi_front", 590, 320)
        put("barrel", 725, 505)
        put("barrel", 752, 492)
        put("tires", 160, 470)
        put("lamp2", 90, 200)
        put("lamp2", 720, 200)
        scatter(("cone", "trashcan", "box", "trash"), 8)
    elif name == "collapse":
        put("collapse", 405, 540)
        put("ruin_grey", 110, 330)
        put("ruin_tan", 680, 300)
        put("rubble", 250, 430)
        put("rubble", 560, 425)
        put("rubble", 330, 280)
        put("low_wall", 520, 140)
        put("cache", 405, 410)
        put("crate", 200, 160)
        put("barrel", 640, 130)
        put("barrel", 668, 134)
        scatter(("barrel_broken", "box_open", "trash", "box", "ac"), 16)
    elif name == "checkpoint":
        put("booth", 210, 520)
        put("booth", 600, 290)
        put("gate", 320, 505)
        put("gate", 490, 305)
        for x, y in ((170, 610), (320, 615), (640, 200), (490, 195), (700, 520), (110, 290)):
            put("sandbags", x, y)
        put("truck_side", 580, 560)
        put("barrier_y", 250, 300)
        put("barrier_o", 560, 480)
        put("cache", 405, 405)
        put("barrel", 150, 460)
        put("barrel", 665, 360)
        put("crate", 290, 205)
        put("lamp2", 120, 700)
        put("lamp2", 690, 100)
        scatter(("cone", "cone", "box", "box_open"), 12)
    elif name == "heli":
        put("heli", 420, 470)
        inner("fire", 250, 520)
        inner("fire", 590, 420)
        inner("fire", 470, 600)
        put("cache", 330, 370)
        for _ in range(7):
            put("dead_tree", rng.choice((rng.uniform(40, 170), rng.uniform(640, 770))), rng.uniform(40, 770))
        put("crate", 520, 330)
        put("crate", 240, 650)
        put("barrel", 580, 560)
        put("barrel", 606, 548)
        scatter(("box_open", "barrel_broken", "tires", "trash"), 12)
    else:                                              # 놀이터
        put("slide", 270, 520)
        put("swing", 540, 545)
        put("roundabout", 405, 330)
        put("bench", 160, 190)
        put("bench", 650, 190)
        put("cache", 405, 470)
        for x, y in ((90, 700), (250, 720), (560, 720), (720, 690), (80, 420), (730, 400), (400, 730)):
            put(rng.choice(("tree_round_big", "tree_autumn_big", "tree_round_small", "dead_tree")), x, y)
        for x in (190, 600):
            put("fence_broken", x, 90)
        put("lamp", 405, 120)
        scatter(("bush", "bush", "trash", "box"), 14)


def ground(name, rect, decal, rng):
    """바닥 무늬. rect(x, y, w, h, 색, 진하기): 안쪽 좌표의 왼쪽 아래 기준 world 크기."""
    def oval(cx, cy, w, h, colour, alpha):
        for share_w, share_h in ((1.0, 0.45), (0.86, 0.72), (0.62, 0.92), (0.34, 1.0)):
            rect(cx - w * share_w / 2, cy - h * share_h / 2, w * share_w, h * share_h, colour, alpha)

    if name == "bus":                                  # 미끄러진 바퀴 자국
        for y in (440, 485):
            for k in range(0, 620, 26):
                rect(560 + k * -0.82, y - k * 0.2, 30, 9, (14, 12, 12), 120)
        oval(380, 440, 420, 150, (10, 8, 8), 45)
    elif name == "gas":
        rect(210, 390, 390, 100, (150, 144, 128), 225)     # 주유기 받침
        for k in range(210, 600, 30):
            rect(k, 390, 15, 8, (214, 176, 62), 230)
            rect(k, 482, 15, 8, (214, 176, 62), 230)
        for _ in range(7):
            oval(rng.uniform(220, 600), rng.uniform(280, 400), rng.uniform(40, 100), rng.uniform(20, 44),
                 (8, 8, 12), 85)
    elif name == "collapse":
        oval(405, 450, 560, 220, (70, 62, 54), 120)
        for _ in range(26):
            decal("rubble", rng.uniform(150, 660), rng.uniform(260, 520))
    elif name == "checkpoint":
        for y in (250, 555):                           # 정지선
            for k in range(60, 750, 46):
                rect(k, y, 26, 12, (214, 176, 62), 200)
        rect(60, 275, 700, 6, (200, 196, 180), 120)
        rect(60, 540, 700, 6, (200, 196, 180), 120)
    elif name == "heli":
        oval(420, 460, 520, 250, (16, 12, 10), 90)
        oval(420, 465, 340, 150, (12, 9, 8), 110)
        for k in range(0, 330, 22):                    # 끌려온 고랑
            rect(560 + k * 0.7, 440 - k, 40, 18, (30, 20, 12), 150)
        for _ in range(16):
            decal("rubble", rng.uniform(220, 640), rng.uniform(330, 580))
    else:                                              # 놀이터: 테두리를 두른 모래밭
        rect(150, 270, 510, 360, (92, 70, 48), 255)
        rect(166, 286, 478, 328, (176, 150, 104), 255)
        for _ in range(190):
            rect(rng.uniform(170, 630), rng.uniform(290, 600), 7, 4,
                 rng.choice(((148, 122, 82), (196, 172, 124))), 255)
