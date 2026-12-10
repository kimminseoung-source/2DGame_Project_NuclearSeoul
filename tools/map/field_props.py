"""벌판 소품 [임시 코드 그림] (2026-12-10 "맵에 이것저것 넣고 가능하게끔").

    .venv\\Scripts\\python.exe tools/map/field_props.py   -> assets/areas/field/prop_*.png

크기는 게임의 점(캔버스 px) 단위. 왼쪽 위가 밝게. 아트 바이블: 배경 소품은 검은 테두리 대신 명암
(가장자리 1점은 그 자리 색을 어둡게), 발밑 그림자는 회청색 점무늬. 버려진 차는 기존 wreck 그림을 쓴다.
"""
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[2] / "assets" / "areas" / "field"
LINE = (27, 32, 38, 255)             # #1B2026


def outlined(img):
    solid = img.getchannel("A").point(lambda a: 255 if a > 200 else 0)
    ring = ImageChops.subtract(solid.filter(ImageFilter.MaxFilter(3)), solid)
    out = img.copy()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            if not ring.getpixel((x, y)):
                continue
            near = [img.getpixel((i, j)) for i, j in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                    if 0 <= i < w and 0 <= j < h and solid.getpixel((i, j))]
            if near:
                r, g, b = (round(sum(c[k] for c in near) / len(near) * 0.42) for k in range(3))
                out.putpixel((x, y), (r, g, b, 255))
    return out


def shadow(d, box):
    d.ellipse(box, fill=(0, 0, 0, 90))


def new(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def crate():
    img, d = new(22, 22)
    d.rectangle((3, 6, 18, 19), fill=(142, 98, 52, 255))
    d.rectangle((3, 2, 18, 7), fill=(176, 128, 70, 255))
    for x in (3, 10, 18):
        d.line((x, 7, x, 19), fill=(96, 64, 34, 255))
    d.line((4, 18, 17, 8), fill=(190, 142, 82, 255), width=2)
    d.rectangle((3, 7, 18, 8), fill=(86, 56, 30, 255))
    d.rectangle((8, 3, 13, 5), fill=(232, 228, 214, 255))
    d.line((10, 3, 10, 5), fill=(196, 52, 40, 255))
    d.line((9, 4, 11, 4), fill=(196, 52, 40, 255))
    return outlined(img)


def barrel():
    img, d = new(16, 22)
    d.rectangle((2, 4, 13, 19), fill=(217, 130, 43, 255))
    d.ellipse((2, 16, 13, 21), fill=(178, 100, 32, 255))
    d.ellipse((2, 1, 13, 6), fill=(242, 181, 68, 255))
    d.rectangle((3, 5, 4, 18), fill=(240, 170, 70, 255))
    for y in (8, 15):
        d.line((2, y, 13, y), fill=(96, 54, 22, 255))
    d.polygon([(8, 9), (11, 14), (5, 14)], fill=(244, 196, 52, 255))
    d.point((8, 12), fill=LINE)
    d.point((8, 13), fill=LINE)
    return outlined(img)


def barricade():
    img, d = new(44, 22)
    for x in (4, 36):
        d.rectangle((x, 8, x + 3, 19), fill=(96, 92, 86, 255))
    for y in (5, 12):
        d.rectangle((1, y, 42, y + 4), fill=(180, 184, 184, 255))
        for x in range(3, 40, 10):
            d.polygon([(x, y), (x + 4, y), (x + 1, y + 4), (x - 3, y + 4)], fill=(190, 112, 40, 255))
    return outlined(img)


def tree(seed):
    rng = random.Random(seed)
    img, d = new(46, 60)
    d.rectangle((20, 30, 25, 57), fill=(86, 62, 44, 255))
    d.line((21, 31, 21, 56), fill=(116, 86, 60, 255))
    for bx, by, ex, ey in ((22, 36, 8, 22), (23, 32, 37, 16), (22, 30, 20, 6), (23, 40, 36, 32), (21, 26, 11, 9)):
        d.line((bx, by, ex, ey), fill=(86, 62, 44, 255), width=3)
        for _ in range(3):
            tx, ty = ex + rng.randint(-8, 8), ey + rng.randint(-8, 4)
            d.line((ex, ey, tx, ty), fill=(96, 70, 48, 255))
    for _ in range(26):
        x, y = rng.randint(6, 40), rng.randint(3, 28)
        d.rectangle((x, y, x + 2, y + 1), fill=rng.choice(((158, 112, 48, 255), (128, 96, 44, 255), (180, 132, 56, 255))))
    return outlined(img)


def bush(seed):
    rng = random.Random(seed)
    img, d = new(30, 20)
    for colour, count, lift in (((58, 74, 40, 255), 9, 0), ((82, 102, 50, 255), 8, -2), ((112, 128, 62, 255), 5, -4)):
        for _ in range(count):
            x, y = rng.randint(7, 22), rng.randint(10, 14) + lift
            r = rng.randint(3, 5)
            d.ellipse((x - r, y - r + 1, x + r, y + r - 1), fill=colour)
    return outlined(img)


def rubble(seed):
    rng = random.Random(seed)
    img, d = new(36, 24)
    for _ in range(18):
        x, y = rng.randint(2, 26), rng.randint(6, 16)
        w, h = rng.randint(5, 9), rng.randint(4, 7)
        c = rng.choice(((136, 128, 116, 255), (112, 104, 96, 255), (146, 84, 62, 255)))
        d.rectangle((x, y, x + w, y + h), fill=c, outline=LINE)
        d.line((x + 1, y + 1, x + w - 1, y + 1), fill=tuple(min(255, v + 26) for v in c[:3]) + (255,))
    return outlined(img)


def puddle():
    img, d = new(66, 34)
    d.ellipse((2, 6, 52, 30), fill=(46, 74, 40, 200))
    d.ellipse((24, 2, 64, 24), fill=(46, 74, 40, 200))
    d.ellipse((8, 9, 48, 26), fill=(86, 130, 50, 215))
    d.ellipse((30, 6, 58, 20), fill=(86, 130, 50, 215))
    for x, y in ((18, 15), (38, 12), (44, 19), (26, 21)):
        d.ellipse((x, y, x + 3, y + 2), fill=(190, 226, 96, 230))
    return img


PROPS = {"crate": crate(), "barrel": barrel(), "barricade": barricade(), "tree": tree(3), "bush": bush(5),
         "rubble": rubble(9), "puddle": puddle()}

def shadow():
    """소품 발밑 그림자 (가운데가 진하고 가장자리가 옅은 타원)."""
    img, d = new(64, 20)
    d.ellipse((0, 0, 63, 19), fill=(27, 32, 38, 210))
    for y in range(20):                              # 가장자리는 점무늬(디더링)
        for x in range(64):
            if ((x - 31.5) / 25) ** 2 + ((y - 9.5) / 7) ** 2 > 1 and (x + y) % 2:
                img.putpixel((x, y), (0, 0, 0, 0))
    return img


def hero_disc():
    """주인공 발밑 발판: 어두운 테 안에 밝은 주황(아트 바이블 불빛·강조색) 고리와 옅은 빛."""
    img, d = new(48, 24)
    d.ellipse((0, 0, 47, 23), fill=(20, 24, 30, 150))
    d.ellipse((2, 1, 45, 22), fill=(242, 181, 68, 255))
    d.ellipse((5, 3, 42, 20), fill=(250, 222, 150, 120))
    return img


def hero_ring():
    """발판의 테두리만: 좀비 위에 한 번 더 옅게 그린다."""
    img, d = new(48, 24)
    d.ellipse((2, 1, 45, 22), outline=(242, 181, 68, 255), width=2)
    return img


if __name__ == "__main__":
    hero_disc().save(OUT / "hero_disc.png")
    hero_ring().save(OUT / "hero_ring.png")
    for name, img in PROPS.items():
        img.save(OUT / f"prop_{name}.png")
    shadow().save(OUT / "shadow.png")
    print("saved", len(PROPS), "->", OUT)
