"""벌판 모드의 가독성 그림 [코드로 만든 파생 그림] (2026-12-11, 3차 수정). 원본은 건드리지 않는다.
    .venv\\Scripts\\python.exe tools/map/horde_art.py
- zombie_edge/  : 좀비 시트에 어두운 1px 외곽선 (무리 속에서 낱개가 보이게)
- boss_sheet/   : 좀비 시트를 Scale2x로 두 배 해상도 + 명암 + 어두운 외곽선 + 붉은 테 (보스만 거칠지 않게)
- spitter_edge/ : 침 뱉는 좀비에도 같은 외곽선
- weapons/horde_gun1..4.png : 총 칸의 무기 실루엣 (쌍권총·기관단총·관통 소총·중기관총)
"""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FIELD = ROOT / "assets" / "areas" / "field"
ZOMBIE = ROOT / "assets" / "characters" / "infected_dot"
SPITTER = ROOT / "assets" / "characters" / "previews" / "spitter_trial_v1"
DARK = (8, 10, 6, 235)


def ring(img, cell_w, colour):
    """불투명한 점의 상하좌우 빈 자리에 colour 한 점. 칸(cell_w)을 넘어가지 않는다."""
    w, h = img.size
    src = img.load()
    out = img.copy()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] > 40:
                continue
            left = x % cell_w
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= left + dx < cell_w and 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 110:
                    dst[x, y] = colour
                    break
    return out


def scale2x(img):
    """EPX: 대각선 계단을 부드럽게 하며 두 배."""
    w, h = img.size
    s = img.load()
    out = Image.new("RGBA", (w * 2, h * 2))
    d = out.load()
    for y in range(h):
        for x in range(w):
            p = s[x, y]
            a = s[x, y - 1] if y else p
            b = s[x + 1, y] if x + 1 < w else p
            c = s[x - 1, y] if x else p
            e = s[x, y + 1] if y + 1 < h else p
            d[2 * x, 2 * y] = a if c == a and c != e and a != b else p
            d[2 * x + 1, 2 * y] = b if a == b and a != c and b != e else p
            d[2 * x, 2 * y + 1] = c if e == c and e != b and c != a else p
            d[2 * x + 1, 2 * y + 1] = e if b == e and b != a and e != c else p
    return out


def shade(img):
    """큰 그림의 평평한 면에 명암: 왼쪽 위 가장자리는 밝게, 오른쪽 아래는 어둡게, 면 안은 점무늬."""
    w, h = img.size
    s = img.load()
    out = img.copy()
    d = out.load()

    def solid(x, y):
        return 0 <= x < w and 0 <= y < h and s[x, y][3] > 110

    for y in range(h):
        for x in range(w):
            r, g, b, a = s[x, y]
            if a <= 110:
                continue
            k = 1.0
            if not solid(x - 2, y) or not solid(x, y - 2):
                k = 1.28
            elif not solid(x + 2, y) or not solid(x, y + 2):
                k = 0.68
            elif (x * 7 + y * 13) % 11 == 0:
                k = 0.8
            elif (x * 5 + y * 3) % 17 == 0:
                k = 1.14
            d[x, y] = (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)), a)
    return out


def rim(img):
    """머리·어깨 위쪽 가장자리를 밝게: 겹쳐 선 좀비의 경계가 보인다."""
    out = img.copy()
    s, d = img.load(), out.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = s[x, y]
            if a > 110 and (y == 0 or s[x, y - 1][3] <= 110):
                d[x, y] = (min(255, int(r * 1.3) + 46), min(255, int(g * 1.3) + 52), min(255, int(b * 1.2) + 30), a)
    return out


def zombie_sheets():
    meta = json.loads((ZOMBIE / "look.json").read_text(encoding="utf-8"))
    cell_w, cell_h = meta["_size"]["cell"]
    edge, boss = FIELD / "zombie_edge", FIELD / "boss_sheet"
    edge.mkdir(exist_ok=True)
    boss.mkdir(exist_ok=True)
    for path in ZOMBIE.glob("*.png"):
        img = Image.open(path).convert("RGBA")
        ring(rim(img), cell_w, DARK).save(edge / path.name)
        big = shade(scale2x(img))
        big = ring(big, cell_w * 2, (14, 6, 6, 255))
        big = ring(big, cell_w * 2, (14, 6, 6, 255))
        ring(big, cell_w * 2, (255, 46, 30, 235)).save(boss / path.name)
    (edge / "look.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    meta["_size"] = {"cell": [cell_w * 2, cell_h * 2], "person_px": meta["_size"]["person_px"] * 2,
                     "feet": meta["_size"]["feet"] * 2}
    (boss / "look.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


def spitter_images():
    out = FIELD / "spitter_edge"
    out.mkdir(exist_ok=True)
    for name in ("idle", "walk_a", "walk_b", "windup", "release", "recover", "hurt", "down"):
        img = Image.open(SPITTER / f"{name}.png").convert("RGBA")
        ring(img, img.width, DARK).save(out / f"{name}.png")
        Image.open(SPITTER / f"{name}_glow.png").save(out / f"{name}_glow.png")


def guns():
    """9x4 권총 그림과 같은 점 크기. '#' 몸, '+' 밝은 윗면, 'o' 손잡이."""
    shapes = {
        1: ("++++++++.....", "########.....", ".oo#.........", ".oo..++++++++", ".....########",
            "......oo#....", "......oo....."),
        2: ("...+++++++++.....", "oo###########++++", "oo###########....", "...oo#.##........",
            "...oo..##........", ".......##........"),
        3: (".......++++++............", ".......#....#............", "ooo+++++++++++++++.......",
            "oooo#####################", "oo..##########...........", "....oo..##...............",
            "....oo..##..............."),
        4: ("........++++++++..............", "ooo+++++########++++++++++++..", "oooo##########################",
            "oooo##########++++++++++++++..", "oo....oo.#####......##..#.....", "......oo.#####.....#.....#....",
            ".........#####....#.......#..."),
    }
    colours = {"#": (150, 158, 166, 255), "+": (214, 222, 228, 255), "o": (150, 108, 68, 255)}
    for n, rows in shapes.items():
        w = max(len(r) for r in rows)
        img = Image.new("RGBA", (w + 2, len(rows) + 2))
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c in colours:
                    img.putpixel((x + 1, y + 1), colours[c])
        ring(img, img.width, (18, 14, 12, 255)).save(ROOT / "assets" / "weapons" / f"horde_gun{n}.png")


if __name__ == "__main__":
    zombie_sheets()
    spitter_images()
    guns()
    print("ok")


def glow():
    """가로등·모닥불 아래의 둥근 따뜻한 빛 (게임에서 더하기로 겹친다)."""
    img = Image.new("RGBA", (128, 128))
    for y in range(128):
        for x in range(128):
            d = (((x - 63.5) / 63.5) ** 2 + ((y - 63.5) / 63.5) ** 2) ** 0.5
            f = max(0.0, 1 - d)
            f = int(f ** 1.4 * 10 + ((x + y) % 2) * 0.5) / 10          # 도트풍 계단
            img.putpixel((x, y), (255, 188, 104, int(255 * min(1.0, f))))
    img.save(FIELD / "glow.png")


if __name__ == "__main__":
    glow()


def aux():
    """보조 무기: 주인공(32점)의 40~60% 키. 포탑 18점, 드론 13점, 지뢰 13점. 밝은 외곽선 안에 어두운 선."""
    c = {"K": (22, 22, 22, 255), "g": (112, 132, 80, 255), "G": (160, 182, 112, 255), "s": (150, 158, 164, 255),
         "S": (214, 222, 228, 255), "o": (242, 150, 44, 255), "b": (40, 70, 92, 255), "B": (140, 235, 255, 255),
         "r": (255, 80, 52, 255), "l": (120, 255, 120, 255), "d": (96, 104, 112, 255)}
    shapes = {
        "turret": ("....ll..........", "....ll..........", "..GGGGGG........", ".GGGGGGGG.......",
                   ".ggKKgggsssssss.", ".ggKKgggKKKKKKK.", ".ggggggg........", "..ggggg.........",
                   "....dd..........", "...dddd.........", "..dd.d.dd.......", ".dd..d..dd......",
                   "dd...d...dd.....", "K....K....K....."),
        "drone_a": ("SSSSSSS.....SSSSSSS", "...d...........d...", "...d...ooooo...d...", "...ddddooooodddd...",
                    "......oobbboo......", "......oobBboo......", "......oobbboo......", ".......ooooo.......",
                    "........K.K........", ".......KK.KK......."),
        "drone_b": ("..SSS.........SSS..", "...d...........d...", "...d...ooooo...d...", "...ddddooooodddd...",
                    "......oobbboo......", "......oobBboo......", "......oobbboo......", ".......ooooo.......",
                    "........K.K........", ".......KK.KK......."),
        "mine_a": ("....rr.....", "....rr.....", ".....K.....", ".....K.....", "...ggggg...", ".gGGGGGGGg.",
                   "gggggggggggg"[:11], "gKgKgKgKgKg", ".KKKKKKKKK."),
        "mine_b": ("....KK.....", "....KK.....", ".....K.....", ".....K.....", "...ggggg...", ".gGGGGGGGg.",
                   "ggggggggggg", "gKgKgKgKgKg", ".KKKKKKKKK."),
    }
    for name, rows in shapes.items():
        w = max(len(r) for r in rows)
        img = Image.new("RGBA", (w + 4, len(rows) + 4))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in c:
                    img.putpixel((x + 2, y + 2), c[ch])
        img = ring(img, img.width, (10, 12, 8, 255))
        ring(img, img.width, (255, 214, 110, 210)).save(FIELD / f"aux_{name}.png")
        print(name, img.size)


if __name__ == "__main__":
    aux()
