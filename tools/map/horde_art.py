"""벌판 모드의 가독성 그림 [코드로 만든 파생 그림] (2026-12-11, 3차 수정). 원본은 건드리지 않는다.
    .venv\\Scripts\\python.exe tools/map/horde_art.py
- zombie_edge/  : 좀비 시트에 어두운 1px 외곽선 (무리 속에서 낱개가 보이게)
- boss_sheet/   : 좀비 시트를 Scale2x로 두 배 해상도 + 명암 + 어두운 외곽선 + 붉은 테 (보스만 거칠지 않게)
- spitter_edge/ : 침 뱉는 좀비에도 같은 외곽선
- mon_*/       : 종류별 실루엣 시트 (폭탄 배낭·부푼 배·철판·긴 팔·덩치·숙인 몸·기는 놈·작은 변종·감염견)
- weapons/horde_gun1..4.png : 총 칸의 무기 실루엣 (쌍권총·기관단총·관통 소총·중기관총)
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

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


# ---- 종류별 실루엣 (2026-12-12 "몬스터를 더 다양하게") -----------------------------------------
CC0 = ROOT / "assets" / "cc0_monsters"
INK = (16, 14, 14, 255)


def anchors(f):
    """한 칸에서 (몸통 가운데, 머리 위쪽): 밝은 셔츠 점과 맨 윗줄로 찾는다."""
    px_ = f.load()
    box = f.getbbox()
    if box is None:
        return None
    shirt = [(x, y) for y in range(box[1], box[3]) for x in range(box[0], box[2])
             if px_[x, y][3] > 110 and px_[x, y][0] > 170 and px_[x, y][1] > 170]
    if shirt:
        torso = (sum(p[0] for p in shirt) // len(shirt), sum(p[1] for p in shirt) // len(shirt))
    else:
        torso = ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2)
    top = [x for y in range(box[1], min(box[3], box[1] + 4)) for x in range(box[0], box[2]) if px_[x, y][3] > 110]
    return torso, ((min(top) + max(top)) // 2, box[1]), box


def oval(d, x, y, rx, ry, fill):
    d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=fill, outline=INK)


def bomber(f, a):
    """등에 진 커다란 폭탄과 불붙은 심지."""
    (tx, ty), _, box = a
    out = Image.new("RGBA", f.size)
    d = ImageDraw.Draw(out)
    bx, by = tx - 7, ty - 2
    oval(d, bx, by, 7, 7, (58, 52, 56, 255))
    d.rectangle((bx - 6, by - 1, bx + 6, by + 1), fill=(214, 52, 34, 255))
    d.rectangle((bx - 4, by - 5, bx - 3, by - 4), fill=(150, 150, 160, 255))
    d.line((bx - 2, by - 7, bx - 4, by - 10, bx - 2, by - 12), fill=(200, 170, 110, 255))
    d.rectangle((bx - 3, by - 14, bx - 1, by - 12), fill=(255, 224, 70, 255))
    out.alpha_composite(f)
    ImageDraw.Draw(out).line((tx - 2, ty - 4, tx + 3, ty + 3), fill=(214, 52, 34, 255))    # 멜빵
    return out


def splitter(f, a):
    """터질 듯 부푼 배: 옆으로도 넓다."""
    (tx, ty), _, box = a
    out = f.copy()
    d = ImageDraw.Draw(out)
    cx, cy = tx + 3, ty + 5
    oval(d, cx, cy, 10, 7, (176, 128, 158, 255))
    d.ellipse((cx - 6, cy - 6, cx + 3, cy), fill=(212, 166, 190, 255))
    for dx, dy in ((5, 1), (-5, 3), (1, 5), (7, -3)):
        d.rectangle((cx + dx - 1, cy + dy - 1, cx + dx, cy + dy), fill=(190, 240, 110, 255))
    d.line((cx - 3, cy - 2, cx, cy + 2, cx + 4, cy + 3), fill=(120, 60, 100, 255))
    return out


def armored(f, a):
    """철모 + 가슴 철판 + 커다란 어깨 판."""
    (tx, ty), (hx, hy), box = a
    out = f.copy()
    d = ImageDraw.Draw(out)
    steel, light, dim = (126, 140, 160, 255), (208, 222, 238, 255), (74, 84, 102, 255)
    d.polygon(((tx - 6, ty - 5), (tx + 5, ty - 5), (tx + 6, ty + 2), (tx + 2, ty + 7), (tx - 5, ty + 5)),
              fill=steel, outline=INK)
    d.line((tx - 4, ty - 3, tx + 3, ty - 3), fill=light)
    d.line((tx - 3, ty + 2, tx + 4, ty + 2), fill=dim)
    oval(d, tx - 5, ty - 2, 5, 4, dim)                       # 어깨
    d.line((tx - 8, ty - 4, tx - 3, ty - 5), fill=light)
    d.pieslice((hx - 6, hy - 2, hx + 6, hy + 9), 180, 360, fill=steel, outline=INK)      # 철모
    d.rectangle((hx - 7, hy + 3, hx + 7, hy + 4), fill=dim, outline=INK)
    d.line((hx - 3, hy, hx, hy - 1), fill=light)
    d.rectangle((hx + 2, hy + 5, hx + 6, hy + 5), fill=(255, 70, 50, 255))                 # 눈구멍
    return out


def charger(f, a):
    """바닥까지 닿는 긴 팔과 갈고리 발톱, 등의 가시."""
    (tx, ty), _, box = a
    feet = box[3] - 1
    out = Image.new("RGBA", f.size)
    d = ImageDraw.Draw(out)
    hump = (tx - 5, ty - 3)
    for dx, dy in ((-11, -4), (-9, -9), (-4, -11)):          # 가시
        d.polygon(((hump[0] + dx, hump[1] + dy), (hump[0] - 1, hump[1] + 1), (hump[0] + 3, hump[1] - 3)),
                  fill=(222, 214, 190, 255), outline=INK)
    oval(d, hump[0], hump[1], 6, 6, (92, 104, 96, 255))
    far = (tx - 6, min(feet, ty + 13))
    d.line((tx - 3, ty, tx - 9, ty + 5, *far), fill=(100, 112, 92, 255), width=3)
    out.alpha_composite(f)
    d = ImageDraw.Draw(out)
    hand = (min(f.width - 4, tx + 13), min(feet - 1, ty + 12))
    arm = (tx + 1, ty - 1, tx + 9, ty + 3, *hand)
    d.line(arm, fill=INK, width=5, joint="curve")
    d.line(arm, fill=(176, 196, 152, 255), width=3, joint="curve")
    oval(d, hand[0], hand[1], 2, 2, (176, 196, 152, 255))
    for dx in (-1, 2, 4):
        d.line((hand[0] + dx, hand[1] + 1, hand[0] + dx + 1, hand[1] + 3), fill=(240, 232, 210, 255))
    return out


def brute(f, a):
    """역삼각형 덩치: 윗몸이 넓고 주먹이 크다."""
    (tx, ty), _, box = a
    waist = ty + 6
    if box[3] - box[1] < 20:                                 # 누운 그림은 전체를 조금 두껍게만
        return f
    top = f.crop((0, 0, f.width, waist))
    wide = top.resize((round(f.width * 1.5), waist), Image.NEAREST)
    out = Image.new("RGBA", f.size)
    out.alpha_composite(f.crop((0, waist, f.width, f.height)), (0, waist))
    shift = tx - round(tx * 1.5)
    layer = Image.new("RGBA", f.size)
    layer.paste(wide, (shift, 0))
    out.alpha_composite(layer)
    d = ImageDraw.Draw(out)
    skin, dark = (150, 176, 128, 255), (96, 118, 86, 255)
    oval(d, tx - 6, ty - 3, 5, 3, skin)                      # 어깨 근육
    for sx, hx, col in ((tx - 8, tx - 10, dark), (tx + 4, tx + 10, skin)):
        d.line((sx, ty - 2, hx, ty + 8), fill=INK, width=6)
        d.line((sx, ty - 2, hx, ty + 8), fill=col, width=4)
        oval(d, hx, ty + 10, 3, 3, col)
        d.line((hx - 1, ty + 12, hx + 2, ty + 12), fill=INK)
    return out


def runner(f, a):
    """앞으로 깊이 숙인 마른 몸 + 붉은 머리띠."""
    (tx, ty), (hx, hy), box = a
    if box[3] - box[1] < 20:
        return f
    waist = ty + 7
    out = Image.new("RGBA", f.size)
    for y in range(box[1], box[3]):
        lean = max(0, round((waist - y) * 0.55))
        out.paste(f.crop((0, y, f.width, y + 1)), (lean, y))
    d = ImageDraw.Draw(out)
    x = hx + max(0, round((waist - hy - 3) * 0.55))
    d.line((x - 4, hy + 3, x + 3, hy + 3), fill=(224, 44, 36, 255))
    d.line((x - 4, hy + 3, x - 10, hy + 6), fill=(224, 44, 36, 255), width=2)               # 날리는 끈
    return out


def variant(img, cell_w, change):
    out = Image.new("RGBA", img.size)
    for i in range(img.width // cell_w):
        f = img.crop((i * cell_w, 0, (i + 1) * cell_w, img.height))
        a = anchors(f)
        out.paste(change(f, a) if a else f, (i * cell_w, 0))
    return out


def save_look(name, sheets, cell, feet):
    out = FIELD / name
    out.mkdir(exist_ok=True)
    for pose, img in sheets.items():
        ring(img, cell[0], DARK).save(out / f"{pose}.png")
    meta = {"_size": {"cell": list(cell), "person_px": 32, "feet": feet}}
    (out / "look.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(name, sorted(sheets))


def strip(frames):
    w, h = frames[0].size
    out = Image.new("RGBA", (w * len(frames), h))
    for i, f in enumerate(frames):
        out.paste(f, (i * w, 0))
    return out


def fall(f, turns, feet=3, squash=1.0):
    """서 있는 칸 하나를 돌려 눕힌 칸들 (CC0 그림에는 쓰러지는 동작이 없다)."""
    body = f.crop(f.getbbox())
    out = []
    for angle in turns:
        r = body.rotate(angle, Image.NEAREST, expand=True)
        r = r.crop(r.getbbox())
        if abs(angle) >= 90 and squash != 1.0:
            r = r.resize((r.width, max(1, round(r.height * squash))), Image.NEAREST)
        if r.width > f.width - 2 or r.height > f.height - feet - 1:
            r.thumbnail((f.width - 2, f.height - feet - 1), Image.NEAREST)
        cell = Image.new("RGBA", f.size)
        cell.alpha_composite(r, ((f.width - r.width) // 2, f.height - feet - r.height))
        out.append(cell)
    return strip(out)


def monsters():
    meta = json.loads((ZOMBIE / "look.json").read_text(encoding="utf-8"))
    cell_w, cell_h = meta["_size"]["cell"]
    feet = meta["_size"]["feet"]
    raw = {p.stem: Image.open(p).convert("RGBA") for p in ZOMBIE.glob("*.png")}
    for name, change in (("bomber", bomber), ("splitter", splitter), ("armored", armored),
                         ("charger", charger), ("brute", brute), ("runner", runner)):
        save_look(f"mon_{name}", {pose: variant(rim(img), cell_w, change) for pose, img in raw.items()},
                  (cell_w, cell_h), feet)
    # 기어다니는 놈: 늘 바닥에 붙어 있다 (원본의 기는 동작을 걷기로)
    crawl, down = rim(raw["crawl"]), rim(raw["down"])
    lying = down.crop((down.width - cell_w, 0, down.width, cell_h))
    save_look("mon_crawler", {"walk": crawl, "idle": crawl, "attack": crawl, "hurt": crawl.crop((0, 0, cell_w * 3, cell_h)),
                              "down": lying}, (cell_w, cell_h), feet)
    # 작은 변종 (CC0 좀비 세 색)
    for colour in ("green", "brown", "pale"):
        walk = Image.open(CC0 / f"zombie_{colour}_walk.png").convert("RGBA")
        idle = Image.open(CC0 / f"zombie_{colour}_idle.png").convert("RGBA")
        one = idle.crop((0, 0, 48, 48))
        save_look(f"mon_imp_{colour}", {"walk": walk, "idle": idle, "attack": walk,
                                        "hurt": fall(one, (8, 14, 8)), "down": fall(one, (0, 30, 65, 90, 90))}, (48, 48), 3)
    # 감염견
    run = Image.open(CC0 / "infected_dog_run.png").convert("RGBA")
    bark = Image.open(CC0 / "infected_dog_bark.png").convert("RGBA")
    idle = Image.open(CC0 / "infected_dog_idle.png").convert("RGBA")
    one = idle.crop((0, 0, 48, 34))
    save_look("mon_dog", {"walk": run, "idle": idle, "attack": bark, "hurt": bark.crop((0, 0, 144, 34)),
                          "down": fall(one, (0, 20, 160, 180, 180), squash=0.75)}, (48, 34), 3)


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
    monsters()
