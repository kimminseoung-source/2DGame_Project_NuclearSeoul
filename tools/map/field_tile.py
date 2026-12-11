"""벌판 바닥 타일 [임시 코드 그림] (2026-12-10 뱀서 모드). 끝없이 이어 붙여도 이음매가 없다.

    .venv\\Scripts\\python.exe tools/map/field_tile.py   -> assets/areas/field/ground_tile.png, decal_*.png

색은 아트 바이블의 "세상" 회청색(#3A434D·#525C66, 아스팔트·콘크리트). 흙색은 바탕에 쓰지 않는다
(주인공의 붉은색이 떠 보이게). 바닥은 대비를 낮게 둔다.
"""
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[2] / "assets" / "areas" / "field"
N = 256                                  # 타일 한 변 (캔버스 점)
BASE = (55, 62, 72)
# 2026-12-11 "전체가 탁한 남회색": 다 그린 뒤 밝게, 푸른 기를 덜고 따뜻하게
LIFT = (1.52, 1.42, 1.22)


def wrap_px(img, x, y, colour):
    img.putpixel((x % N, y % N), colour + (255,))


def blob(img, rng, cx, cy, r, colour):
    for y in range(-r, r + 1):
        for x in range(-r * 2, r * 2 + 1):
            if (x / (2 * r)) ** 2 + (y / r) ** 2 <= 1 - rng.random() * 0.45:
                wrap_px(img, cx + x, cy + y, colour)


def ground():
    rng = random.Random(11)
    img = Image.new("RGBA", (N, N), BASE + (255,))
    for colour, count, r in (((50, 57, 66), 70, 7), ((61, 69, 79), 55, 6), ((59, 61, 63), 20, 9)):
        for _ in range(count):
            blob(img, rng, rng.randrange(N), rng.randrange(N), rng.randint(2, r), colour)
    for _ in range(1800):                # 자갈 점
        x, y = rng.randrange(N), rng.randrange(N)
        wrap_px(img, x, y, rng.choice(((74, 83, 93), (40, 46, 55), (69, 73, 77))))
    for _ in range(46):                  # 마른 풀
        x, y = rng.randrange(N), rng.randrange(N)
        c = rng.choice(((92, 96, 74), (80, 86, 66), (106, 98, 74)))
        for dx in (-3, -1, 1, 3):
            for k in range(rng.randint(2, 5)):
                wrap_px(img, x + dx + (dx > 0) * (k // 3) - (dx < 0) * (k // 3), y - k, c)
    for _ in range(9):                   # 갈라진 금
        x, y = rng.randrange(N), rng.randrange(N)
        for _ in range(rng.randint(10, 30)):
            wrap_px(img, x, y, (33, 38, 46))
            x += rng.choice((1, 1, 0, -1))
            y += rng.choice((1, 0, 0, -1))
    r, g, b, a = img.split()
    r, g, b = (band.point(lambda v, k=k: min(255, round(v * k))) for band, k in zip((r, g, b), LIFT))
    return Image.merge("RGBA", (r, g, b, a))


def decal(kind, seed):
    """바닥에 납작하게 놓이는 장식 (지나다닐 수 있다)."""
    rng = random.Random(seed)
    img = Image.new("RGBA", (96, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if kind == "rubble":               # 벽돌 무더기
        for _ in range(26):
            x, y = rng.randrange(20, 70), rng.randrange(24, 46)
            w, h = rng.randint(4, 10), rng.randint(3, 6)
            c = rng.choice(((122, 74, 56), (104, 100, 94), (136, 88, 62)))
            d.rectangle((x, y, x + w, y + h), fill=c + (255,), outline=(40, 32, 28, 255))
    elif kind == "blood":                # 오래된 핏자국
        for _ in range(16):
            x, y = 48 + rng.randint(-24, 24), 32 + rng.randint(-10, 10)
            r = rng.randint(2, 8)
            d.ellipse((x - r, y - r // 2, x + r, y + r // 2), fill=(82, 30, 26, 190))
    elif kind == "papers":               # 흩어진 종이·쓰레기
        for _ in range(4):
            x, y = rng.randrange(24, 68), rng.randrange(20, 42)
            d.polygon([(x, y), (x + 4, y + 1), (x + 3, y + 3), (x - 1, y + 2)], fill=(150, 142, 122, 120))
    elif kind == "grass":                # 풀숲
        for _ in range(70):
            x, y = 48 + int(rng.gauss(0, 14)), 36 + int(rng.gauss(0, 6))
            c = rng.choice(((104, 112, 62), (82, 94, 52), (130, 122, 70)))
            d.line((x, y, x + rng.randint(-2, 2), y - rng.randint(3, 8)), fill=c + (255,))
    return img


KINDS = ("rubble", "blood", "papers", "grass")
EDGE = (255, 232, 176)                   # 주인공 테두리 색


def hero_outlines():
    """라이플 그림마다 둘레 2점의 밝은 테두리만 담은 그림 (게임에서 주인공 뒤에 깐다)."""
    art = OUT.parents[1] / "characters/previews/hero_rifle_lr_v1"
    dest = OUT / "hero_outline"
    dest.mkdir(exist_ok=True)
    for side in ("right", "left"):
        for state, count in (("aim", 1), ("walk", 8), ("fire", 3)):
            for i in range(count):
                src = Image.open(art / side / state / f"{i:02d}.png").convert("RGBA")
                solid = src.getchannel("A").point(lambda a: 255 if a > 40 else 0)
                grown = solid.filter(ImageFilter.MaxFilter(5))
                ring = Image.new("RGBA", src.size, EDGE + (0,))
                ring.putalpha(ImageChops.subtract(grown, solid).point(lambda a: 235 if a else 0))
                ring.save(dest / f"{side}_{state}_{i}.png")

def pistol_outlines():
    """권총 그림(시험 스위치 BUSAN_LOOK=pistol)의 테두리. 그림 점이 더 커서 둘레는 1점."""
    art = OUT.parents[1] / "characters/previews/hero_pistol_gait_v4/identity"
    dest = OUT / "hero_outline_pistol"
    dest.mkdir(exist_ok=True)
    names = ["low", "raise", "aim", "recoil", "settle", "hurt"]
    names += [f"{g}_{i}" for g in ("walk", "aim_walk") for i in range(8)]
    for name in names:
        folder = art / "refinement" if name[-2:] in ("_2", "_6") else art
        src = Image.open(folder / f"{name}.png").convert("RGBA")
        solid = src.getchannel("A").point(lambda a: 255 if a > 40 else 0)
        grown = solid.filter(ImageFilter.MaxFilter(3))
        ring = Image.new("RGBA", src.size, EDGE + (0,))
        ring.putalpha(ImageChops.subtract(grown, solid).point(lambda a: 235 if a else 0))
        ring.save(dest / f"{name}.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    ground().save(OUT / "ground_tile.png")
    for i, kind in enumerate(KINDS):
        decal(kind, 40 + i).save(OUT / f"decal_{kind}.png")
    hero_outlines()
    pistol_outlines()
    print("saved", OUT)
