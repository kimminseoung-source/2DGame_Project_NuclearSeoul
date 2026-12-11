"""벌판의 눈에 띄는 장소(랜드마크) 그림 [코드로 만든 그림] (2026-12-12 사용자 "맵도 너무 반복적이지 않으면").
    .venv\\Scripts\\python.exe tools/map/landmark_art.py
assets/areas/field/lm_*.png : 넘어진 버스, 주유기·주유소 간판·떨어진 지붕, 무너진 큰 건물, 검문 초소·모래주머니,
헬기 잔해, 미끄럼틀·그네·뺑뺑이, 보상 상자. 점 크기는 바닥 타일과 같고(1점 = 54/32 world), 어둡고 채도 낮게."""
import random
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / "assets" / "areas" / "field"
LINE = (22, 19, 17, 255)


def new(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def box(d, x0, y0, x1, y1, colour, line=LINE):
    d.rectangle((x0, y0, x1, y1), fill=colour, outline=line)


def grime(img, seed, n, colours=((38, 30, 24), (86, 60, 40), (20, 18, 16))):
    """칠해진 곳에만 얼룩과 녹."""
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    for _ in range(n):
        x, y = rng.randrange(w), rng.randrange(h)
        c = rng.choice(colours)
        for dx in range(rng.randrange(1, 5)):
            for dy in range(rng.randrange(1, 3)):
                if x + dx < w and y + dy < h and px[x + dx, y + dy][3] > 200 and px[x + dx, y + dy][:3] != LINE[:3]:
                    px[x + dx, y + dy] = (*c, 255)


def save(img, name):
    img.save(OUT / f"lm_{name}.png")


def wheel(d, x, y, r):
    d.ellipse((x - r, y - r, x + r, y + r), fill=(28, 26, 25), outline=LINE)
    d.ellipse((x - r // 2, y - r // 2, x + r // 2, y + r // 2), fill=(96, 94, 88), outline=LINE)


def bus():
    """옆으로 누운 버스: 위에는 바닥과 바퀴, 아래에는 지붕선과 깨진 창."""
    img, d = new(196, 76)
    for x in (36, 62, 150):
        wheel(d, x, 11, 10)
    box(d, 8, 14, 186, 26, (52, 46, 40))                        # 드러난 밑바닥
    for x in range(20, 180, 22):
        box(d, x, 17, x + 12, 22, (34, 30, 27))
    d.polygon(((6, 26), (188, 26), (193, 34), (193, 68), (184, 73), (10, 73), (3, 64), (3, 32)),
              fill=(138, 112, 56), outline=LINE)
    d.rectangle((4, 44, 192, 48), fill=(92, 58, 42))             # 띠
    for i, x in enumerate(range(14, 160, 24)):                   # 창
        box(d, x, 52, x + 18, 67, (36, 44, 48))
        if i % 3 == 1:
            d.polygon(((x + 3, 52), (x + 12, 60), (x + 7, 67), (x + 16, 63), (x + 18, 55)), fill=(14, 14, 14))
        else:
            d.line((x + 3, 64, x + 10, 55), fill=(104, 120, 124))
    box(d, 166, 32, 188, 67, (44, 52, 56))                       # 앞유리
    d.line((168, 36, 184, 58), fill=(150, 158, 160))
    d.line((184, 40, 172, 64), fill=(150, 158, 160))
    box(d, 70, 30, 120, 40, (164, 148, 108))                     # 행선판
    for x in range(76, 114, 8):
        d.rectangle((x, 33, x + 4, 37), fill=(52, 44, 32))
    box(d, 5, 56, 10, 66, (130, 44, 34))
    grime(img, 3, 220)
    save(img, "bus")


def pump():
    img, d = new(20, 34)
    box(d, 1, 28, 18, 33, (96, 94, 88))                          # 받침
    box(d, 3, 4, 16, 28, (140, 56, 44))
    box(d, 3, 1, 16, 7, (176, 168, 148))
    box(d, 5, 9, 14, 16, (30, 40, 38))
    d.line((7, 12, 12, 12), fill=(150, 190, 150))
    d.polygon(((9, 19), (13, 25), (5, 25)), fill=(214, 168, 56), outline=LINE)      # 불조심
    d.line((17, 10, 19, 14, 19, 22, 16, 24), fill=LINE)          # 호스
    grime(img, 4, 14)
    save(img, "pump")


def gas_sign():
    img, d = new(44, 88)
    box(d, 19, 30, 24, 87, (92, 92, 88))
    box(d, 2, 2, 41, 36, (150, 66, 46))
    box(d, 6, 6, 37, 22, (186, 174, 146))
    # 기름방울과 주유기 표시
    d.polygon(((15, 8), (20, 16), (18, 20), (12, 20), (10, 16)), fill=(46, 40, 36))
    box(d, 24, 10, 31, 20, (46, 40, 36))
    d.line((32, 12, 34, 14, 34, 19), fill=(46, 40, 36))
    for x in (7, 15, 23, 31):
        box(d, x, 26, x + 5, 31, (206, 178, 96))
    d.polygon(((30, 36), (41, 36), (41, 28), (36, 33)), fill=(0, 0, 0, 0))           # 깨진 귀퉁이
    grime(img, 5, 60)
    save(img, "gas_sign")


def gas_roof():
    """한쪽이 주저앉은 주유소 지붕."""
    img, d = new(150, 62)
    for x, top in ((14, 24), (70, 30), (128, 42)):
        box(d, x, top, x + 6, 61, (110, 108, 100))
    d.polygon(((2, 4), (146, 28), (146, 44), (2, 20)), fill=(150, 142, 122), outline=LINE)
    d.polygon(((2, 20), (146, 44), (146, 50), (2, 26)), fill=(128, 54, 42), outline=LINE)
    for x in range(14, 140, 18):
        y = 4 + x * 24 // 146
        d.line((x, y + 2, x, y + 15), fill=(96, 90, 78))
    d.polygon(((82, 18), (100, 24), (92, 34), (86, 28)), fill=(30, 26, 22), outline=LINE)
    grime(img, 6, 150)
    save(img, "gas_roof")


def collapse():
    """무너진 큰 건물: 층이 드러난 벽, 삐져나온 철근, 앞의 돌무더기."""
    rng = random.Random(7)
    img, d = new(230, 150)
    top = [(8, 40), (28, 22), (52, 30), (60, 8), (96, 12), (104, 52), (126, 66), (140, 44), (152, 24),
           (188, 18), (196, 46), (222, 60)]
    d.polygon([(8, 128)] + top + [(222, 128)], fill=(112, 100, 88), outline=LINE)
    for fy in (50, 82, 112):                                     # 층 바닥
        for x in range(12, 218, 4):
            if img.getpixel((x, fy))[3] and img.getpixel((x, fy - 6))[3]:
                d.rectangle((x, fy, x + 4, fy + 4), fill=(70, 64, 58))
    for fy in (30, 60, 92):                                      # 창
        for x in range(20, 205, 30):
            if img.getpixel((x, fy))[3] and img.getpixel((x + 14, fy))[3]:
                box(d, x, fy, x + 15, fy + 18, (24, 22, 24))
                if rng.random() < 0.5:
                    d.line((x, fy + 4, x + 15, fy + 14), fill=(94, 70, 48), width=3)
    d.polygon(((104, 52), (126, 66), (146, 128), (96, 128), (116, 96)), fill=(36, 30, 28), outline=LINE)   # 갈라진 틈
    for x, y in ((60, 8), (96, 12), (152, 24), (188, 18), (28, 22), (126, 66)):                          # 철근
        for k in (0, 5):
            d.line((x + k, y + 3, x + k + rng.randrange(-6, 7), y - rng.randrange(4, 12)), fill=(96, 62, 44))
    for _ in range(150):                                          # 돌무더기
        x = rng.randrange(2, 216)
        y = rng.randrange(108 + abs(x - 115) // 9, 144)
        w, h = rng.randrange(5, 17), rng.randrange(4, 9)
        box(d, x, y, x + w, y + h, rng.choice(((126, 114, 100), (96, 86, 76), (78, 70, 62), (116, 76, 56))))
    grime(img, 8, 420)
    save(img, "collapse")


def booth():
    img, d = new(46, 62)
    box(d, 4, 18, 41, 61, (86, 94, 74))
    box(d, 1, 9, 44, 19, (60, 66, 52))
    box(d, 9, 25, 36, 39, (34, 42, 46))
    d.line((12, 37, 22, 27), fill=(120, 134, 136))
    box(d, 9, 44, 36, 49, (190, 160, 68))
    for x in range(11, 36, 8):
        d.line((x, 49, x + 4, 44), fill=LINE, width=2)
    box(d, 19, 2, 27, 9, (150, 48, 38))                           # 경광등
    grime(img, 9, 50)
    save(img, "booth")


def sandbags():
    img, d = new(84, 32)
    for row, y in enumerate((20, 11, 2)):
        for x in range(2 + row * 8, 80 - row * 8, 16):
            d.rounded_rectangle((x, y, x + 17, y + 10), 4, fill=((128, 114, 80), (140, 126, 90))[(x // 16) % 2],
                                outline=LINE)
            d.line((x + 4, y + 5, x + 12, y + 5), fill=(96, 84, 58))
    grime(img, 10, 40)
    save(img, "sandbags")


def gate():
    """부러진 차단봉."""
    img, d = new(96, 34)
    box(d, 2, 10, 14, 33, (96, 94, 86))
    box(d, 4, 4, 12, 12, (150, 48, 38))
    for i, x in enumerate(range(14, 76, 10)):
        box(d, x, 14 + i, x + 10, 19 + i, ((176, 60, 46), (196, 190, 170))[i % 2])
    for i, x in enumerate(range(78, 92, 7)):
        box(d, x, 27 + i * 2, x + 7, 31 + i * 2, ((196, 190, 170), (176, 60, 46))[i % 2])
    save(img, "gate")


def heli():
    """추락한 군 헬기: 찌그러진 몸통, 부러진 꼬리, 바닥에 널린 날개."""
    img, d = new(206, 104)
    d.line((6, 20, 104, 52), fill=(40, 42, 40), width=6)          # 뒤쪽 날개
    d.polygon(((118, 62), (178, 48), (184, 58), (122, 84)), fill=(68, 78, 56), outline=LINE)     # 꼬리
    d.polygon(((172, 52), (190, 26), (200, 28), (190, 56)), fill=(60, 68, 50), outline=LINE)
    d.line((178, 24, 204, 40), fill=(40, 42, 40), width=4)
    d.polygon(((24, 62), (40, 42), (82, 32), (116, 42), (128, 66), (116, 88), (46, 92), (26, 82)),
              fill=(78, 90, 62), outline=LINE)
    d.polygon(((28, 63), (42, 46), (60, 42), (62, 68), (30, 74)), fill=(32, 42, 48), outline=LINE)     # 조종석
    d.line((34, 68, 54, 48), fill=(120, 136, 140))
    d.line((46, 70, 58, 62), fill=(120, 136, 140))
    box(d, 74, 52, 102, 82, (26, 24, 22))                         # 열린 문
    box(d, 104, 56, 114, 66, (150, 140, 112))
    d.rectangle((108, 58, 110, 64), fill=(140, 46, 36))
    d.rectangle((106, 60, 112, 62), fill=(140, 46, 36))
    for x in (40, 96):
        d.line((x, 88, x - 6, 100), fill=LINE, width=3)
    d.line((22, 100, 122, 98), fill=(52, 52, 48), width=4)        # 스키드
    box(d, 74, 22, 86, 34, (50, 52, 48))
    d.line((80, 26, 150, 6), fill=(48, 50, 48), width=7)
    d.line((80, 26, 10, 44), fill=(48, 50, 48), width=7)
    grime(img, 11, 230, ((34, 28, 22), (20, 18, 16), (52, 44, 30)))
    save(img, "heli")


def slide():
    img, d = new(66, 58)
    for x in (8, 22):
        box(d, x, 12, x + 3, 57, (92, 96, 100))
    for y in range(18, 56, 8):
        d.line((9, y, 23, y), fill=(130, 132, 134), width=2)
    box(d, 6, 8, 30, 15, (140, 116, 58))
    d.polygon(((28, 10), (60, 46), (65, 50), (63, 56), (52, 52), (26, 18)), fill=(142, 72, 58), outline=LINE)
    d.line((31, 15, 56, 45), fill=(190, 130, 108), width=2)
    box(d, 50, 52, 53, 57, (92, 96, 100))
    grime(img, 12, 45)
    save(img, "slide")


def swing():
    img, d = new(88, 62)
    for x0, x1 in ((4, 14), (84, 74)):
        d.line((x0, 61, x1, 5), fill=(74, 96, 108), width=4)
    d.line((12, 6, 76, 6), fill=(96, 120, 130), width=4)
    for x, y in ((24, 42), (48, 42)):                            # 하나는 타는 중
        d.line((x, 8, x, y), fill=(150, 150, 144))
        d.line((x + 12, 8, x + 12, y), fill=(150, 150, 144))
        box(d, x - 2, y, x + 14, y + 5, (142, 72, 58))
    d.line((66, 8, 70, 30), fill=(150, 150, 144))                 # 끊어진 줄
    grime(img, 13, 25)
    save(img, "swing")


def roundabout():
    img, d = new(56, 36)
    d.ellipse((2, 12, 53, 34), fill=(70, 66, 62), outline=LINE)
    d.ellipse((2, 8, 53, 28), fill=(132, 108, 60), outline=LINE)
    d.pieslice((2, 8, 53, 28), 0, 90, fill=(120, 66, 54), outline=LINE)
    d.pieslice((2, 8, 53, 28), 180, 270, fill=(120, 66, 54), outline=LINE)
    box(d, 26, 2, 29, 18, (150, 150, 144))
    for x, y in ((10, 12), (44, 12), (16, 22), (38, 22)):
        d.line((x, y, x, y - 9), fill=(150, 150, 144), width=2)
        d.line((x, y - 9, 27, 3), fill=(118, 118, 112))
    grime(img, 14, 35)
    save(img, "roundabout")


def cache():
    """보상 상자: 금띠를 두른 군용 상자."""
    img, d = new(32, 26)
    box(d, 1, 8, 30, 25, (66, 80, 54))
    box(d, 0, 3, 31, 11, (88, 104, 70))
    for x in (5, 23):
        box(d, x, 3, x + 3, 25, (226, 180, 62))
    box(d, 12, 9, 19, 17, (255, 214, 90))
    d.rectangle((15, 12, 16, 15), fill=(70, 50, 20))
    d.line((2, 5, 29, 5), fill=(150, 168, 120))
    save(img, "cache")


if __name__ == "__main__":
    for make in (bus, pump, gas_sign, gas_roof, collapse, booth, sandbags, gate, heli, slide, swing,
                 roundabout, cache):
        make()
    print("landmark art:", ", ".join(sorted(p.name for p in OUT.glob("lm_*.png"))))
