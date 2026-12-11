"""벌판 모드의 가독성 그림 [코드로 만든 파생 그림] (2026-12-11, 3차 수정). 원본은 건드리지 않는다.
    .venv\\Scripts\\python.exe tools/map/horde_art.py
- zombie_edge*/ mon_*/ spitter_edge/ boss_sheet/ : 몬스터 시트. 그리는 코드는 zombie_art.py
- weapons/horde_gun1..4.png : 총 칸의 무기 실루엣 (쌍권총·기관단총·관통 소총·중기관총)
"""
from pathlib import Path

from PIL import Image

import zombie_art

ROOT = Path(__file__).resolve().parents[2]
FIELD = ROOT / "assets" / "areas" / "field"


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
    zombie_art.build()          # 좀비·감염견·보스 시트
    guns()
    glow()
    aux()
    print("ok")
