"""시작 화면 배경 + HUD 틀 7종 (2026-12-02, [예외·사용자 승인 12-02] Claude 코드 그림).

요청서: docs/collab/requests/2026-12-02_시작배경_HUD틀.md. 표준 라이브러리만 사용.
실행: python tools/sprites/draw_ui_frames_v1.py
"""
import random
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / "assets" / "ui"

def H(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5)) + (255,)

BG0, BG1 = H("#1B2026"), H("#262D35")
M0, M1, M2 = H("#3A434D"), H("#525C66"), H("#6E7780")
L0, L1 = H("#8C949B"), H("#B4B8B8")
RUST, WOOD = H("#5A4A3C"), H("#7A6048")
ACC, ACC2 = H("#D9822B"), H("#F2B544")
PAPER, INK = H("#E6E0D2"), H("#22201E")
CLEAR = (0, 0, 0, 0)


def save_png(path, w, h, px):
    raw = b"".join(b"\0" + bytes(c for x in range(w) for c in px[y][x]) for y in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- frames
C = 6  # corner size (src/ui.py FRAME_CORNER)

MATS = {  # outline, light rim, dark rim, fill
    "hud": (INK, M2, BG1, M0),
    "gun": (INK, M2, BG1, M0),
    "board": (INK, WOOD, BG1, RUST),
    "paper": (M0, PAPER, L0, PAPER),
    "note": (M0, PAPER, L0, PAPER),
    "tag": (M0, PAPER, L0, PAPER),
    "cloth": (BG0, M1, BG0, BG1),
}


def frame(name, w=24, h=24):
    ol, lt, dk, fill = MATS[name]
    px = [[fill] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            d = min(x, y, w - 1 - x, h - 1 - y)
            if d == 0:
                px[y][x] = ol
            elif d == 1:
                px[y][x] = lt if (y == 1 or x == 1) and not (y == h - 2 or x == w - 2) else dk
    for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):  # rounded corners
        px[y][x] = CLEAR
    corners = ((2, 2), (w - 4, 2), (2, h - 4), (w - 4, h - 4))  # 2x2 detail spot inside each corner
    def put(x, y, c):
        px[y][x] = c
    if name in ("hud", "gun"):
        for cx, cy in corners:  # rivets
            put(cx, cy, L1); put(cx + 1, cy, L0); put(cx, cy + 1, L0); put(cx + 1, cy + 1, BG1)
        # tape across top-left corner (diagonal strip), rust dots bottom-right / top-right
        for i in range(5):
            put(1 + i, 4 - i if 4 - i >= 1 else 1, ACC)
            put(1 + i, 5 - i, ACC2 if i % 2 else ACC)
        for x, y in ((w - 3, h - 2), (w - 5, h - 3), (w - 2, 3), (2, h - 2)):
            put(x, y, RUST)
    elif name == "board":
        for cx, cy in corners:  # nails
            put(cx, cy, L0); put(cx + 1, cy + 1, BG1)
        for x, y in ((3, 4), (4, 4), (w - 5, h - 5), (w - 4, h - 5)):  # grain flecks
            put(x, y, WOOD)
    elif name in ("paper", "note", "tag"):
        # folded corner bottom-right
        put(w - 2, h - 2, CLEAR); put(w - 1, h - 2, CLEAR); put(w - 2, h - 1, CLEAR)
        put(w - 3, h - 2, L0); put(w - 2, h - 3, L0); put(w - 3, h - 3, L1)
        put(2, 2, ACC) if name == "tag" else put(3, 2, L1)  # tag: string hole accent / paper: smudge
        if name == "note":
            put(w - 4, 2, ACC); put(w - 3, 2, ACC)  # bit of tape
    elif name == "cloth":
        for cx, cy in corners:  # stitches
            put(cx, cy, M1); put(cx + 1, cy + 1, M1)
    return w, h, px


# ---------------------------------------------------------------- title background
def title_bg():
    W, Hh = 640, 360
    rnd = random.Random(1202)
    px = [[BG0] * W for _ in range(Hh)]
    HOR = 214
    # sky bands (darkest top)
    for y in range(HOR):
        c = BG0 if y < 120 else BG1 if y < 180 else M0 if y < 204 else M1
        if 116 <= y < 124 and (y + 0) % 2:  # dithered band edges
            c = BG1
        px[y] = [c] * W
    for y in range(176, 184):
        for x in range(W):
            if (x + y) % 2 == 0:
                px[y][x] = M0
    for y in range(200, 208):
        for x in range(W):
            if (x + y) % 2 == 0:
                px[y][x] = M1
    # stars (outside title box)
    for _ in range(70):
        x, y = rnd.randrange(W), rnd.randrange(110)
        if not (150 <= x <= 490 and 30 <= y <= 140):
            px[y][x] = L0 if rnd.random() < .7 else M2
    # moon top-right
    for y in range(24, 46):
        for x in range(548, 570):
            if (x - 559) ** 2 + (y - 35) ** 2 <= 100 and not ((x - 564) ** 2 + (y - 31) ** 2 <= 70):
                px[y][x] = L1
    # buildings: 3 layers, nearer = darker & taller, nearer ones pushed to the sides
    def skyline(color, base, xmin, xmax, hmin, hmax, wmin, wmax, windows):
        x = xmin
        while x < xmax:
            bw = rnd.randint(wmin, wmax)
            top = base - rnd.randint(hmin, hmax)
            broken = rnd.random() < .5
            for xx in range(x, min(x + bw, W)):
                t = top + (rnd.randint(0, 6) if broken and xx > x + bw // 2 else 0)
                for yy in range(max(t, 0), base):
                    px[yy][xx] = color
            if windows:
                for wy in range(top + 6, base - 6, 9):
                    for wx in range(x + 3, min(x + bw - 3, W - 2), 7):
                        if rnd.random() < .05:
                            px[wy][wx] = ACC; px[wy][wx + 1] = ACC
                        elif rnd.random() < .3:
                            px[wy][wx] = BG0
            x += bw + rnd.randint(0, 3)
    skyline(M0, HOR, 0, W, 20, 60, 14, 34, False)          # far, full width, low
    skyline(BG1, HOR + 4, 0, 150, 70, 150, 22, 46, True)    # mid left
    skyline(BG1, HOR + 4, 490, W, 70, 150, 22, 46, True)    # mid right
    skyline(BG0, HOR + 20, 0, 140, 140, 200, 30, 60, True)  # near left
    skyline(BG0, HOR + 20, 500, W, 140, 200, 30, 60, True)  # near right
    # ground + road to the south (vanishing at centre horizon)
    for y in range(HOR, Hh):
        t = (y - HOR) / (Hh - HOR)
        half = 6 + t * 190
        for x in range(W):
            if y >= HOR + 20 or 140 <= x < 500:
                px[y][x] = BG1 if abs(x - 320) <= half else BG0
        if y < 228 and (y // 3) % 2 == 0:  # centre dashes only far away (menu area stays clear)
            px[y][320] = M2
        for s in (-1, 1):  # road edge lines
            ex = int(320 + s * half)
            if 0 <= ex < W:
                px[y][ex] = M0
    # cracks on road outside menu box
    for _ in range(40):
        x, y = rnd.randrange(130, 510), rnd.randrange(HOR + 10, Hh)
        if not (210 <= x <= 430 and 222 <= y <= 348):
            px[y][x] = BG0
    # abandoned car, left of road, silhouette + one dead amber light
    def car(x0, y0, flip=False):
        body = ["....#########.......",
                "...###########......",
                "..##..##..###.#.....",
                "####################",
                "####################",
                "####################",
                ".##.........##......",
                ".##.........##......"]
        s = 2
        for r, row in enumerate(body):
            for c, ch in enumerate(row):
                if ch == "#":
                    cx = (len(row) - 1 - c) if flip else c
                    for dy in range(s):
                        for dx in range(s):
                            px[y0 + r * s + dy][x0 + cx * s + dx] = M1 if r < 3 else M0
        lx = x0 + (1 if flip else (len(body[0]) - 1) * s)
        px[y0 + 3 * s][lx] = ACC
    car(108, 296)
    car(486, 250, flip=True)
    # street lamp right
    for y in range(150, 286):
        px[y][470] = INK
    for x in range(462, 471):
        px[150][x] = INK
    px[151][462] = ACC2; px[151][463] = ACC2; px[152][462] = ACC
    # power lines sagging across top (outside title box vertical span is fine — thin)
    for x in range(0, 150):
        y = 150 + int(((x - 75) ** 2) / 600)
        px[y][x] = INK
    for x in range(490, W):
        y = 140 + int(((x - 565) ** 2) / 700)
        px[y][x] = INK
    return W, Hh, px


if __name__ == "__main__":
    save_png(UI / "title_bg.png", *title_bg())
    for n in ("hud", "gun", "board", "paper", "note", "cloth"):
        save_png(UI / "frames" / f"{n}.png", *frame(n))
    save_png(UI / "frames" / "tag.png", *frame("tag", 24, 14))
    print("saved", UI)
