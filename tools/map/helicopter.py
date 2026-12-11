"""구조 헬기 도트 그림 [임시 코드 그림] (2026-12-11, 탈출 장면). 회전 날개는 게임에서 따로 돌린다.

    .venv\\Scripts\\python.exe tools/map/helicopter.py   -> assets/areas/field/heli.png (96x48, 왼쪽을 본다)
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[2] / "assets" / "areas" / "field" / "heli.png"
LINE = (18, 22, 18, 255)
DARK, BODY, LIGHT = (66, 84, 56, 255), (104, 128, 82, 255), (150, 172, 116, 255)
GLASS, SHINE = (96, 170, 204, 255), (214, 244, 252, 255)
STEEL, ORANGE, WARM = (150, 158, 164, 255), (242, 150, 44, 255), (255, 232, 150, 255)


def draw():
    img = Image.new("RGBA", (96, 48), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 꼬리: 몸통에서 가늘어지며 뒤로, 끝에 세로 날개
    d.polygon([(46, 15), (84, 19), (84, 23), (46, 28)], fill=BODY)
    d.polygon([(46, 23), (84, 22), (84, 23), (46, 28)], fill=DARK)
    d.polygon([(80, 21), (88, 6), (92, 7), (89, 23), (84, 26)], fill=BODY)
    d.polygon([(87, 8), (91, 8), (89, 18)], fill=ORANGE)
    d.rectangle((72, 22, 80, 24), fill=LIGHT)
    # 몸통: 둥근 앞머리
    d.polygon([(6, 24), (10, 16), (18, 11), (30, 9), (44, 10), (52, 15), (54, 26), (48, 33),
               (22, 34), (11, 31)], fill=BODY)
    d.polygon([(8, 27), (11, 31), (22, 34), (48, 33), (53, 27), (40, 29), (20, 29)], fill=DARK)
    d.line([(19, 12), (30, 10), (43, 11), (50, 15)], fill=LIGHT, width=2)
    # 조종석 유리
    d.polygon([(8, 23), (11, 17), (18, 13), (24, 12), (23, 23)], fill=GLASS)
    d.line([(12, 18), (18, 14)], fill=SHINE, width=2)
    d.line([(17, 13), (16, 23)], fill=LINE, width=1)
    # 열린 옆문: 안에서 따뜻한 불빛
    d.rectangle((28, 14, 42, 30), fill=LINE)
    d.rectangle((30, 16, 40, 29), fill=(78, 54, 30, 255))
    d.rectangle((30, 24, 40, 29), fill=WARM)
    d.rectangle((34, 19, 37, 25), fill=LINE)                 # 손 흔드는 사람
    d.rectangle((34, 16, 37, 19), fill=LINE)
    d.line([(37, 20), (40, 16)], fill=LINE, width=1)
    d.rectangle((43, 18, 49, 21), fill=ORANGE)               # 구조대 띠
    # 엔진 덮개와 회전축
    d.polygon([(26, 10), (30, 5), (43, 5), (47, 11)], fill=DARK)
    d.rectangle((34, 1, 37, 6), fill=STEEL)
    # 스키드
    for x in (20, 42):
        d.line([(x, 33), (x - 3, 41)], fill=STEEL, width=2)
    d.line([(9, 42), (52, 42)], fill=STEEL, width=2)
    d.line([(9, 42), (6, 39)], fill=STEEL, width=2)
    # 검은 테두리
    solid = img.getchannel("A").point(lambda a: 255 if a else 0)
    grown = solid.filter(ImageFilter.MaxFilter(3))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(Image.new("RGBA", img.size, LINE), (0, 0), grown)
    out.alpha_composite(img)
    return out


if __name__ == "__main__":
    draw().save(OUT)
    print("saved", OUT)
