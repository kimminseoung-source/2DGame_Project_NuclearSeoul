"""구조 헬기 도트 그림 [임시 코드 그림] (2026-12-11, 탈출 장면). 회전 날개·밧줄은 게임에서 따로 그린다.
    .venv\\Scripts\\python.exe tools/map/helicopter.py   -> assets/areas/field/heli.png (192x96, 왼쪽을 본다)
회전축 = (78, 12), 꼬리 날개 중심 = (177, 33), 옆문 아래 = (82, 66) (rescue.py 와 맞춘다)
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / "assets" / "areas" / "field" / "heli.png"
LINE = (14, 18, 14, 255)
DEEP, DARK, BODY, LIGHT, HIGH = ((44, 58, 40, 255), (66, 84, 56, 255), (100, 124, 80, 255),
                                 (138, 160, 106, 255), (178, 196, 140, 255))
GLASS_D, GLASS, SHINE = (34, 74, 104, 255), (78, 146, 188, 255), (206, 240, 252, 255)
STEEL, STEEL_D, ORANGE, WARM = (160, 168, 174, 255), (92, 98, 104, 255), (242, 150, 44, 255), (255, 226, 140, 255)
SKIN, VEST, HELMET = (222, 170, 128, 255), (214, 92, 44, 255), (226, 226, 214, 255)


def draw():
    img = Image.new("RGBA", (192, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 스키드 (몸통 뒤에): 두 다리와 미끄럼대
    for x in (46, 104):
        d.line([(x, 66), (x - 7, 82)], fill=STEEL_D, width=4)
        d.line([(x - 1, 66), (x - 8, 82)], fill=STEEL, width=2)
    d.line([(20, 77), (28, 83), (128, 83)], fill=STEEL_D, width=5, joint="curve")
    d.line([(20, 76), (28, 82), (128, 82)], fill=STEEL, width=2, joint="curve")
    # 꼬리
    d.polygon([(106, 31), (172, 30), (172, 40), (106, 56)], fill=BODY)
    d.polygon([(106, 47), (172, 37), (172, 40), (106, 56)], fill=DARK)
    d.line([(108, 32), (170, 31)], fill=HIGH, width=2)
    for x in (124, 142, 158):                                 # 판 이음선과 리벳
        d.line([(x, 33), (x, 47 - (x - 124) // 5)], fill=DEEP)
        d.point([(x + 3, 35), (x + 3, 40)], fill=HIGH)
    d.polygon([(164, 38), (178, 6), (188, 8), (183, 40), (172, 45)], fill=BODY)
    d.polygon([(176, 40), (186, 10), (188, 8), (183, 40)], fill=DARK)
    d.polygon([(177, 10), (186, 11), (183, 22), (173, 22)], fill=ORANGE)
    d.polygon([(148, 40), (170, 40), (176, 47), (154, 46)], fill=DARK)     # 수평 날개
    d.line([(150, 41), (170, 41)], fill=LIGHT)
    # 몸통
    hull = [(10, 48), (13, 39), (22, 30), (36, 24), (62, 21), (94, 22), (108, 29), (114, 42),
            (111, 58), (100, 68), (44, 70), (24, 65), (13, 58)]
    d.polygon(hull, fill=BODY)
    d.polygon([(12, 55), (24, 65), (44, 70), (100, 68), (111, 58), (112, 52), (86, 59), (40, 60), (20, 54)], fill=DARK)
    d.polygon([(24, 65), (44, 70), (100, 68), (106, 63), (44, 66)], fill=DEEP)
    d.line([(36, 25), (62, 22), (93, 23), (107, 30)], fill=HIGH, width=2)
    d.line([(22, 61), (50, 63), (104, 61)], fill=LIGHT)
    for x in range(30, 106, 7):
        d.point((x, 57), fill=HIGH)
    # 조종석 유리: 하늘이 비치는 파랑, 틀, 비스듬한 반사, 조종사
    glass = [(13, 46), (16, 39), (24, 32), (36, 27), (50, 25), (49, 46), (30, 49)]
    d.polygon(glass, fill=GLASS)
    d.polygon([(13, 46), (30, 49), (49, 46), (49, 39), (22, 42)], fill=GLASS_D)
    d.ellipse((31, 32, 41, 41), fill=HELMET)                  # 조종사 헬멧·얼굴·어깨
    d.rectangle((31, 37, 36, 41), fill=SKIN)
    d.rectangle((31, 36, 37, 37), fill=LINE)
    d.polygon([(28, 47), (32, 42), (43, 42), (46, 46)], fill=DEEP)
    d.line([(18, 40), (29, 31)], fill=SHINE, width=2)
    d.line([(22, 43), (27, 39)], fill=SHINE)
    d.line([(44, 28), (47, 31)], fill=SHINE, width=2)
    d.line(glass + [glass[0]], fill=LINE, width=1)
    d.line([(27, 31), (25, 49)], fill=LINE, width=2)
    # 열린 옆문: 따뜻한 실내, 손 내미는 구조대원
    d.rectangle((56, 29, 90, 65), fill=LINE)
    d.rectangle((59, 32, 87, 63), fill=(70, 48, 30, 255))
    d.rectangle((59, 32, 87, 38), fill=(104, 72, 40, 255))
    d.rectangle((59, 56, 87, 63), fill=WARM)
    d.rectangle((61, 54, 85, 55), fill=(190, 140, 72, 255))
    d.ellipse((66, 36, 76, 45), fill=HELMET)
    d.rectangle((68, 41, 74, 45), fill=SKIN)
    d.polygon([(64, 46), (78, 46), (80, 59), (63, 59)], fill=VEST)
    d.rectangle((64, 51, 79, 52), fill=HELMET)
    d.line([(77, 49), (86, 56), (88, 62)], fill=VEST, width=3)
    d.rectangle((86, 61, 90, 65), fill=SKIN)
    d.rectangle((91, 28, 104, 65), outline=DEEP)              # 밀어 둔 문짝
    d.rectangle((94, 33, 101, 43), fill=GLASS_D)
    d.line([(95, 41), (100, 35)], fill=GLASS)
    # 구조 표시: 흰 원 안의 주황 십자
    d.ellipse((96, 46, 108, 58), fill=HELMET)
    d.rectangle((101, 48, 103, 56), fill=VEST)
    d.rectangle((98, 51, 106, 53), fill=VEST)
    # 엔진 덮개와 회전축
    d.polygon([(48, 23), (58, 15), (92, 15), (101, 25)], fill=DARK)
    d.line([(59, 16), (91, 16)], fill=LIGHT, width=2)
    for x in (66, 72, 78, 84):
        d.line([(x, 19), (x + 4, 22)], fill=LINE)
    d.rectangle((75, 9, 81, 16), fill=STEEL_D)
    d.rectangle((72, 10, 84, 12), fill=STEEL)
    d.rectangle((104, 33, 114, 36), fill=DEEP)                # 배기구
    d.rectangle((12, 49, 16, 52), fill=WARM)                  # 앞 등
    d.rectangle((111, 44, 114, 47), fill=(240, 70, 50, 255))
    return outlined(img)


def outlined(img):
    """둘레에 어두운 한 점."""
    w, h = img.size
    s = img.load()
    out = img.copy()
    o = out.load()
    for y in range(h):
        for x in range(w):
            if s[x, y][3]:
                continue
            if any(0 <= x + dx < w and 0 <= y + dy < h and s[x + dx, y + dy][3]
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                o[x, y] = LINE
    return out


if __name__ == "__main__":
    draw().save(OUT)
    print(OUT)
