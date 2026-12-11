"""능력 카드 아이콘 [임시 코드 그림] 24x24 (2026-12-10). 기존 총 부품 아이콘과 같은 크기·검은 외곽선.

    .venv\\Scripts\\python.exe tools/map/stat_icons.py   -> assets/ui/icons/24/stat_*.png
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[2] / "assets" / "ui" / "icons" / "24"
LINE = (24, 18, 16, 255)
ORANGE, YELLOW, RED = (242, 150, 44, 255), (250, 212, 90, 255), (204, 52, 40, 255)
WHITE, STEEL, GREEN = (236, 232, 218, 255), (140, 148, 155, 255), (155, 209, 58, 255)


def outlined(img):
    solid = img.getchannel("A").point(lambda a: 255 if a > 200 else 0)
    ring = ImageChops.subtract(solid.filter(ImageFilter.MaxFilter(3)), solid)
    edge = Image.new("RGBA", img.size, LINE)
    edge.putalpha(ring)
    return Image.alpha_composite(edge, img)


def power(d):      # 불꽃
    d.polygon([(12, 2), (17, 9), (19, 15), (15, 21), (8, 21), (5, 15), (8, 8), (10, 11)], fill=ORANGE)
    d.polygon([(12, 10), (15, 15), (13, 19), (10, 19), (9, 15)], fill=YELLOW)


def hands(d):      # 총알 셋 = 연사
    for x in (3, 10, 17):
        d.rectangle((x, 8, x + 3, 19), fill=YELLOW)
        d.polygon([(x, 8), (x + 1, 4), (x + 2, 4), (x + 3, 8)], fill=ORANGE)
        d.line((x, 17, x + 3, 17), fill=LINE)


def legs(d):       # 운동화
    d.polygon([(5, 6), (11, 6), (13, 12), (20, 14), (21, 18), (4, 18)], fill=RED)
    d.rectangle((4, 18, 21, 20), fill=WHITE)
    for x in (10, 12, 14):
        d.line((x, 10, x - 2, 12), fill=WHITE)
    for y in (8, 12):
        d.line((1, y, 3, y), fill=WHITE)


def magnet(d):     # 말굽자석
    d.arc((4, 3, 20, 19), 180, 360, fill=RED, width=5)
    d.rectangle((4, 11, 8, 17), fill=RED)
    d.rectangle((16, 11, 20, 17), fill=RED)
    d.rectangle((4, 18, 8, 21), fill=WHITE)
    d.rectangle((16, 18, 20, 21), fill=WHITE)


def split(d):      # 갈라지는 화살
    for end in ((20, 4), (21, 12), (20, 20)):
        d.line((4, 12) + end, fill=YELLOW, width=2)
        d.rectangle((end[0] - 1, end[1] - 1, end[0] + 1, end[1] + 1), fill=ORANGE)
    d.rectangle((2, 10, 6, 14), fill=STEEL)


def grenade(d):    # 수류탄
    d.ellipse((6, 8, 18, 21), fill=(96, 122, 62, 255))
    d.rectangle((9, 5, 15, 8), fill=STEEL)
    d.line((15, 5, 19, 9), fill=STEEL, width=2)
    d.arc((5, 1, 11, 7), 0, 360, fill=YELLOW)
    d.line((8, 11, 8, 16), fill=GREEN)


def medkit(d):     # 구급 상자
    d.rectangle((8, 3, 16, 7), outline=STEEL, width=2)
    d.rectangle((3, 6, 21, 20), fill=WHITE)
    d.rectangle((10, 8, 14, 18), fill=RED)
    d.rectangle((7, 11, 17, 15), fill=RED)


CYAN, ICE = (74, 200, 240, 255), (200, 246, 255, 255)


def crit(d):       # 조준 십자
    d.ellipse((4, 4, 20, 20), outline=RED, width=2)
    d.line((12, 1, 12, 8), fill=YELLOW, width=2)
    d.line((12, 16, 12, 22), fill=YELLOW, width=2)
    d.line((1, 12, 8, 12), fill=YELLOW, width=2)
    d.line((16, 12, 22, 12), fill=YELLOW, width=2)
    d.rectangle((11, 11, 13, 13), fill=RED)


def frost(d):      # 눈 결정
    for a, b in (((12, 2), (12, 21)), ((3, 7), (21, 17)), ((3, 17), (21, 7))):
        d.line(a + b, fill=CYAN, width=2)
    d.ellipse((9, 9, 15, 15), fill=ICE)


def regen(d):      # 심장
    d.ellipse((3, 5, 12, 14), fill=RED)
    d.ellipse((11, 5, 20, 14), fill=RED)
    d.polygon([(3, 11), (20, 11), (12, 21)], fill=RED)
    d.rectangle((11, 8, 13, 15), fill=WHITE)
    d.rectangle((8, 10, 16, 12), fill=WHITE)


def blades(d):     # 도는 칼날
    d.arc((3, 3, 21, 21), 20, 340, fill=STEEL, width=1)
    for tri in ([(12, 1), (16, 8), (9, 7)], [(22, 15), (15, 17), (18, 11)], [(3, 17), (6, 10), (10, 17)]):
        d.polygon(tri, fill=WHITE)
    d.ellipse((10, 10, 14, 14), fill=ORANGE)


def storm(d):      # 사방으로 나가는 총알
    for end in ((12, 1), (21, 5), (23, 12), (20, 20), (12, 22), (4, 20), (1, 12), (3, 5)):
        d.line((12, 12) + end, fill=YELLOW, width=1)
        d.rectangle((end[0] - 1, end[1] - 1, end[0] + 1, end[1] + 1), fill=ORANGE)
    d.ellipse((8, 8, 16, 16), fill=RED)


def chain(d):      # 이어지는 폭발
    for box, c in (((2, 11, 12, 21), ORANGE), ((10, 3, 22, 15), RED), ((13, 7, 19, 12), YELLOW),
                   ((5, 14, 9, 18), YELLOW)):
        d.ellipse(box, fill=c)


def shock(d):      # 번개 고리
    d.ellipse((2, 2, 22, 22), outline=CYAN, width=2)
    d.polygon([(13, 4), (7, 13), (11, 13), (9, 20), (17, 10), (12, 10), (15, 4)], fill=YELLOW)


def deadeye(d):    # 눈
    d.polygon([(1, 12), (7, 6), (17, 6), (23, 12), (17, 18), (7, 18)], fill=WHITE)
    d.ellipse((8, 7, 16, 17), fill=ORANGE)
    d.ellipse((10, 10, 14, 14), fill=LINE)


def headboom(d):   # 터지는 해골
    for end in ((2, 2), (22, 2), (1, 13), (23, 13), (12, 0)):
        d.line((12, 11) + end, fill=ORANGE, width=2)
    d.ellipse((6, 5, 18, 16), fill=WHITE)
    d.rectangle((9, 15, 15, 20), fill=WHITE)
    for x in (8, 13):
        d.rectangle((x, 9, x + 2, 12), fill=LINE)


def bomber(d):     # 폭탄 가방
    d.rectangle((4, 9, 20, 21), fill=(122, 96, 64, 255))
    d.arc((7, 3, 17, 14), 180, 360, fill=STEEL, width=2)
    d.ellipse((8, 11, 16, 19), fill=(40, 44, 48, 255))
    d.line((14, 12, 18, 7), fill=YELLOW, width=2)


def drone(d):      # 프로펠러 달린 기계
    for x in (2, 15):
        d.rectangle((x, 5, x + 7, 6), fill=WHITE)
        d.line((x + 3, 6, x + 3, 10), fill=STEEL, width=2)
    d.ellipse((5, 9, 19, 19), fill=ORANGE)
    d.ellipse((10, 12, 14, 16), fill=CYAN)


def mine(d):       # 지뢰
    d.ellipse((3, 12, 21, 21), fill=(96, 122, 62, 255))
    d.ellipse((6, 9, 18, 16), fill=(130, 150, 86, 255))
    d.ellipse((10, 6, 14, 11), fill=RED)
    for a, b in (((12, 1), (12, 3)), ((6, 3), (8, 5)), ((18, 3), (16, 5))):
        d.line(a + b, fill=YELLOW, width=2)


def bolt(d):       # 박격포 포탄이 떨어진다
    d.polygon([(8, 9), (16, 9), (12, 21)], fill=(130, 150, 86, 255))
    d.ellipse((8, 5, 16, 13), fill=(130, 150, 86, 255))
    d.polygon([(7, 2), (12, 7), (17, 2), (17, 6), (12, 9), (7, 6)], fill=ORANGE)
    d.line((3, 22, 21, 22), fill=RED, width=2)


def turret(d):     # 삼각대 위의 총
    d.line((12, 13, 5, 22), fill=STEEL, width=2)
    d.line((12, 13, 19, 22), fill=STEEL, width=2)
    d.rectangle((5, 6, 15, 14), fill=(130, 150, 86, 255))
    d.rectangle((15, 8, 22, 11), fill=WHITE)
    d.rectangle((9, 3, 11, 5), fill=RED)


def flash(d):      # 터지는 섬광탄
    for end in ((12, 0), (21, 3), (23, 12), (21, 21), (3, 21), (1, 12), (3, 3), (12, 23)):
        d.line((12, 12) + end, fill=YELLOW, width=1)
    d.rectangle((8, 8, 16, 17), fill=STEEL)
    d.rectangle((10, 5, 14, 8), fill=WHITE)
    d.rectangle((8, 11, 16, 13), fill=LINE)


def fortress(d):   # 포탑 둘
    for x in (1, 13):
        d.rectangle((x, 9, x + 8, 16), fill=ORANGE)
        d.line((x + 4, 16, x + 1, 22), fill=STEEL, width=2)
        d.line((x + 4, 16, x + 7, 22), fill=STEEL, width=2)
        d.rectangle((x + 6, 5, x + 8, 9), fill=WHITE)
    d.polygon([(12, 0), (14, 4), (10, 4)], fill=YELLOW)


def giant(d):      # 큰 총알
    d.rectangle((7, 10, 17, 21), fill=YELLOW)
    d.polygon([(7, 10), (9, 4), (12, 1), (15, 4), (17, 10)], fill=ORANGE)
    d.rectangle((7, 18, 17, 19), fill=LINE)


def blast(d):      # 터지는 총알
    d.polygon([(12, 1), (15, 8), (22, 5), (18, 12), (23, 17), (15, 16), (13, 23), (9, 16), (2, 18), (6, 12), (2, 5), (9, 8)], fill=ORANGE)
    d.ellipse((8, 8, 16, 16), fill=YELLOW)


def armor(d):      # 방패
    d.polygon([(4, 3), (20, 3), (20, 13), (12, 22), (4, 13)], fill=STEEL)
    d.polygon([(7, 6), (17, 6), (17, 12), (12, 18), (7, 12)], fill=CYAN)


def swarm(d):      # 드론 넷
    for x, y in ((3, 3), (14, 3), (3, 14), (14, 14)):
        d.ellipse((x, y, x + 7, y + 7), fill=ORANGE)
        d.rectangle((x + 3, y + 3, x + 4, y + 4), fill=CYAN)
    d.line((8, 12, 16, 12), fill=YELLOW, width=2)
    d.line((12, 8, 12, 16), fill=YELLOW, width=2)


def thunder(d):    # 융단 포격: 포탄 셋
    for x, y in ((1, 4), (9, 1), (17, 5)):
        d.ellipse((x, y, x + 6, y + 6), fill=(130, 150, 86, 255))
        d.polygon([(x, y + 4), (x + 6, y + 4), (x + 3, y + 13)], fill=(130, 150, 86, 255))
    d.polygon([(0, 23), (5, 17), (9, 21), (12, 16), (16, 21), (20, 17), (23, 23)], fill=ORANGE)

ICONS = {"drone": drone, "mine": mine, "bolt": bolt, "giant": giant, "blast": blast, "armor": armor,
         "swarm": swarm, "thunder": thunder, "turret": turret, "flash": flash, "fortress": fortress, "deadeye": deadeye, "headboom": headboom, "power": power, "hands": hands, "legs": legs, "magnet": magnet, "split": split,
         "grenade": grenade, "medkit": medkit, "crit": crit, "frost": frost, "regen": regen,
         "blades": blades, "storm": storm, "chain": chain, "shock": shock}

if __name__ == "__main__":
    for name, paint in ICONS.items():
        img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
        paint(ImageDraw.Draw(img))
        outlined(img).save(OUT / f"stat_{name}.png")
    print("saved", len(ICONS), "->", OUT)
