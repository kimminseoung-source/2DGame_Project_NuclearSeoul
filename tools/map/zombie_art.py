"""벌판 몬스터 도트 그림 [코드로 그린 그림] (2026-12-12 "좀비들 외형도 좀 잘 수정해 봐").
    .venv\\Scripts\\python.exe tools/map/zombie_art.py
관절 몇 개로 몸을 세우고 부위마다 같은 규칙으로 칠한다: 어두운 1px 외곽선, 위에서 오는 빛 3단 명암.
종류는 실루엣으로 구분한다.
    걷는 놈 = 구부정, 두 팔 앞으로 / 달리는 놈 = 깊이 숙이고 두 팔 뒤로 / 덩치 = 땅에 닿는 주먹
    돌진 = 앞으로 난 큰 뿔 / 장갑 = 커다란 네모 방패 / 자폭 = 등의 폭탄과 심지 / 분열 = 부푼 배와 두 번째 머리
    침 = 긴 목과 빛나는 침주머니 / 기는 놈 = 바닥에 붙은 반 토막 / 감염견 = 네 발 / 보스 = 위로 솟은 뿔과 큰 발톱
좌표: x 는 칸 가운데에서 오른쪽(앞), y 는 땅에서 위로. 파일 이름·칸 크기·칸 수는 예전 시트와 같다.
"""
import json
from math import cos, hypot, pi, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
FIELD = ROOT / "assets" / "areas" / "field"
INK = (18, 13, 16, 255)
FRAMES = {"idle": 4, "walk": 12, "attack": 8, "hurt": 3, "down": 5, "crawl": 8}


def tones(r, g, b):
    """(밝은 면, 중간, 그늘). 그늘은 살짝 푸르게."""
    return ((min(255, int(r * 1.25) + 14), min(255, int(g * 1.25) + 14), min(255, int(b * 1.18) + 8), 255),
            (r, g, b, 255),
            (int(r * 0.62), int(g * 0.60), int(b * 0.70), 255))


def far(t):
    """몸 뒤쪽 팔다리: 한 단 어둡게."""
    return tones(*(int(c * 0.68) for c in t[1][:3]))


BONE = tones(206, 196, 164)
BLOOD = (142, 30, 28, 255)
BLOOD_DARK = (92, 18, 22, 255)
SHOE = tones(66, 52, 46)


class Pen:
    """한 칸. 부위를 뒤에서 앞으로 그리면 부위마다 외곽선이 생겨 겹친 곳이 나뉜다."""

    def __init__(self, w, h, ground, k=1.0):
        self.img = Image.new("RGBA", (w, h))
        self.cx, self.ground, self.k = w / 2, ground, k

    def p(self, pt):
        return self.cx + pt[0] * self.k, self.ground - pt[1] * self.k

    def part(self, mask, tone, line=True, flat=False):
        w, h = self.img.size
        m = mask.load()
        d = self.img.load()

        def on(x, y):
            return 0 <= x < w and 0 <= y < h and m[x, y] > 0

        if line:
            for y in range(h):
                for x in range(w):
                    if not on(x, y) and d[x, y][3] and (on(x - 1, y) or on(x + 1, y) or on(x, y - 1) or on(x, y + 1)):
                        d[x, y] = INK
        light, mid, dark = tone
        deep = 2 if self.k > 1.5 else 1
        for y in range(h):
            for x in range(w):
                if not on(x, y):
                    continue
                c = mid
                if not flat:
                    if any(not on(x, y - i) for i in range(1, deep + 1)):
                        c = light
                    elif any(not on(x, y + i) or not on(x + i, y) for i in range(1, deep + 1)):
                        c = dark
                    elif self.k > 1.5 and (x * 7 + y * 13) % 17 == 0:
                        c = dark
                d[x, y] = c

    def _mask(self):
        m = Image.new("L", self.img.size)
        return m, ImageDraw.Draw(m)

    def limb(self, pts, radii, tone, **kw):
        """관절을 잇는 굵은 막대. radii 는 관절마다의 반지름."""
        m, d = self._mask()
        for (a, ra), (b, rb) in zip(zip(pts, radii), zip(pts[1:], radii[1:])):
            (ax, ay), (bx, by) = self.p(a), self.p(b)
            n = max(1, int(hypot(bx - ax, by - ay) * 2))
            for i in range(n + 1):
                t = i / n
                x, y, r = ax + (bx - ax) * t, ay + (by - ay) * t, (ra + (rb - ra) * t) * self.k
                d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        self.part(m, tone, **kw)

    def oval(self, c, rx, ry, tone, **kw):
        m, d = self._mask()
        x, y = self.p(c)
        d.ellipse((x - rx * self.k, y - ry * self.k, x + rx * self.k, y + ry * self.k), fill=255)
        self.part(m, tone, **kw)

    def poly(self, pts, tone, **kw):
        m, d = self._mask()
        d.polygon([self.p(q) for q in pts], fill=255)
        self.part(m, tone, **kw)

    def stroke(self, pts, colour, width=1):
        ImageDraw.Draw(self.img).line([self.p(q) for q in pts], fill=colour, width=max(1, round(width * self.k)))

    def dot(self, pt, colour, w=1, h=1):
        x, y = self.p(pt)
        x, y, s = round(x), round(y), max(1, round(self.k))
        ImageDraw.Draw(self.img).rectangle((x, y, x + w * s - 1, y + h * s - 1), fill=colour)

    def outline(self, colour=INK):
        src = self.img.copy().load()
        d = self.img.load()
        w, h = self.img.size
        for y in range(h):
            for x in range(w):
                if src[x, y][3] > 40:
                    continue
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 110:
                        d[x, y] = colour
                        break


def add(a, b):
    return a[0] + b[0], a[1] + b[1]


def mix(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def knee(hip, foot, bend):
    """엉덩이와 발 사이의 무릎(팔꿈치). bend > 0 이면 앞으로 굽는다."""
    mx, my = mix(hip, foot, 0.5)
    return mx + bend, my + abs(bend) * 0.25


def curve(values, t):
    """values = 같은 간격의 열쇠값, t 0..1 사이를 이어 읽는다."""
    x = t * (len(values) - 1)
    i = min(len(values) - 2, int(x))
    return values[i] + (values[i + 1] - values[i]) * (x - i)


# ---- 사람 꼴 --------------------------------------------------------------------------------
def pose_of(spec, pose, i, n):
    """자세 → 관절 위치. 모든 종류가 같은 걸음·공격·피격·쓰러짐을 몸에 맞춰 쓴다."""
    t = i / n
    hip_h, spine, lean = spec["hip"], spec["spine"], spec["lean"]
    stride, lift = spec.get("stride", 5.5), spec.get("lift", 3.0)
    hx, bob, tilt, reach, raise_ = 0.0, 0.0, 0.0, 0.0, 0.0
    gap = spec.get("gap", 1.5)
    feet = [(-gap - 1.0, 0.0), (gap + 1.0, 0.0)]                    # [뒤쪽 다리, 앞쪽 다리]
    if pose in ("walk", "crawl"):
        for j, off in enumerate((pi, 0.0)):
            a = 2 * pi * t + off
            amp = 0.75 if j == 0 else 1.0                          # 뒤 다리는 끈다
            feet[j] = (stride * amp * cos(a), max(0.0, -sin(a)) * lift * amp)
        bob = abs(sin(2 * pi * t)) * spec.get("bob", 1.2)
        tilt = sin(2 * pi * t) * 4
        reach = sin(2 * pi * t) * 1.2
    elif pose == "idle":
        bob = (0, 0.6, 1.0, 0.4)[i % 4]
        tilt = (0, 2, 3, 1)[i % 4]
    elif pose == "attack":
        u = i / (n - 1)
        reach = curve((0, -3, -5, 2, 7, 6, 3, 0), u)
        raise_ = curve((0, 4, 8, 6, -1, -3, -1, 0), u)
        tilt = curve((0, -10, -15, 6, 20, 16, 7, 0), u)
        hx = curve((0, -1, -2, 1, 4, 3.5, 2, 0), u)
        feet = [(-gap - 3.0, 0.0), (gap + 2.0 + max(0.0, hx), 0.0)]
    elif pose == "hurt":
        tilt = (-20, -30, -14)[i]
        hx = (-2.0, -3.0, -1.5)[i]
        raise_ = (5, 7, 3)[i]
        reach = (-4, -6, -2)[i]
    a = radians(lean + tilt)
    hip = (hx + spec.get("hip_x", -1.0), hip_h + bob * 0.7)
    chest = (hip[0] + sin(a) * spine, hip[1] + cos(a) * spine)
    head = add(chest, spec["head_at"])
    if pose == "attack":
        head = add(head, (reach * 0.18, 0))
    if pose == "hurt":
        head = add(head, (-2.0, 0.5))
    shoulder = mix(hip, chest, 0.88)
    arms = []
    for j, (dx, dy) in enumerate(spec["hands"]):                    # [먼 팔, 가까운 팔] 어깨에서 손까지
        swing = reach * (1 if j else 0.7)
        if pose == "walk":
            swing = reach * (1 if j else -1) * spec.get("swing", 1.0)
        arms.append((shoulder[0] + dx + swing, shoulder[1] + dy + raise_ * (1 if j else 0.8)))
    return {"hip": hip, "chest": chest, "head": head, "shoulder": shoulder, "feet": feet, "hands": arms,
            "t": t, "pose": pose, "i": i}


def fallen(joints, spec, i):
    """뒤로 넘어간다: 발목을 축으로 몸 전체를 눕힌다."""
    angle = radians((14, 36, 62, 86, 90)[i])
    drop = (0.0, 0.0, 0.0, 0.0, 0.0)[i]
    shift = (0.0, 2.0, 5.0, 9.0, 9.5)[i]
    thick = spec.get("thick", 3.0)

    def turn(q):
        x, y = q
        nx, ny = x * cos(angle) - y * sin(angle), x * sin(angle) + y * cos(angle)
        flat = 1 - 0.55 * (i / 4)
        if ny > thick * 2:                                          # 누우면 위아래로 납작하게
            ny = thick * 2 + (ny - thick * 2) * flat
        return nx + shift, max(0.5, ny + thick * (i / 4) - drop)

    out = dict(joints)
    for key in ("hip", "chest", "head", "shoulder"):
        out[key] = turn(joints[key])
    out["feet"] = [turn(q) for q in joints["feet"]]
    out["hands"] = [turn(add(q, (-3 * i / 4, 3 * i / 4))) for q in joints["hands"]]
    return out


def torso_point(j, u, v):
    """몸통 위의 점: u 0=골반 1=가슴, v 앞(+)/뒤(-)."""
    hip, chest = j["hip"], j["chest"]
    dx, dy = chest[0] - hip[0], chest[1] - hip[1]
    d = hypot(dx, dy) or 1.0
    x, y = mix(hip, chest, u)
    return x + dy / d * v, y - dx / d * v


def leg(pen, j, side, spec, pants, shoe):
    hip = add(j["hip"], ((-1.2, 0) if side == 0 else (0.8, 0)))
    foot = add(j["feet"][side], (0, 1.2))
    bend = spec.get("knee", 1.6) + j["feet"][side][1] * 0.6
    k = knee(hip, foot, bend)
    r = spec["leg_r"]
    pen.limb([hip, k, foot], [r * 1.2, r, r * 0.75], pants)
    pen.limb([add(foot, (-0.5, -0.1)), add(foot, (2.0, -0.4))], [r * 0.85, r * 0.7], shoe)


def arm(pen, j, side, spec, sleeve, skin, claws=BONE):
    s = add(j["shoulder"], ((-1.0, 0.3) if side == 0 else (0.3, -0.2)))
    h = j["hands"][side]
    e = mix(s, h, 0.5)
    e = add(e, spec.get("elbow", (0.0, -1.8)))
    r = spec["arm_r"]
    pen.limb([s, e], [r * 1.2, r], sleeve)
    pen.limb([e, h], [r * 0.95, r * 0.8], skin)
    fist = spec.get("fist", r * 1.25)
    pen.oval(h, fist, fist, skin)
    d = (h[0] - e[0], h[1] - e[1])
    n = hypot(*d) or 1.0
    ux, uy = d[0] / n, d[1] / n
    for off in (-1.0, 1.0):                                          # 갈고리 손가락
        base = (h[0] + ux * fist - uy * off, h[1] + uy * fist + ux * off)
        pen.stroke([base, (base[0] + ux * 1.6, base[1] + uy * 1.6 - 0.6)], claws[1])


def torso(pen, j, spec, cloth, skin, torn=True):
    wh, wc = spec["waist_r"], spec["chest_r"]
    pen.limb([j["hip"], torso_point(j, 0.5, -0.3), j["chest"]], [wh, (wh + wc) / 2, wc], cloth)
    if not torn:
        return
    for u, v in ((0.02, -wh * 0.7), (-0.06, wh * 0.1), (0.04, wh * 0.8)):      # 찢긴 밑단
        pen.poly([torso_point(j, u + 0.2, v - 1.2), torso_point(j, u + 0.2, v + 1.2), torso_point(j, u - 0.18, v)],
                 cloth, line=False, flat=True)
    pen.poly([torso_point(j, 0.75, wc * 0.9), torso_point(j, 0.55, -wc * 0.1), torso_point(j, 0.22, wc * 0.4),
              torso_point(j, 0.32, wc * 0.95)], skin, line=False)       # 찢어진 구멍의 맨살
    for u in (0.38, 0.54):                                              # 드러난 갈비뼈
        pen.stroke([torso_point(j, u, wc * 0.1), torso_point(j, u + 0.05, wc * 0.75)], BONE[0])
    pen.stroke([torso_point(j, 0.7, -wc * 0.3), torso_point(j, 0.3, -wc * 0.15)], BLOOD)
    pen.dot(torso_point(j, 0.2, wc * 0.3), BLOOD_DARK, 2, 2)
    pen.dot(torso_point(j, 0.85, wc * 0.5), BLOOD)


def head(pen, j, spec, skin, eye=(255, 232, 70, 255), hair=None, mouth=True, at=None, r=None):
    c = at or j["head"]
    r = r or spec["head_r"]
    pen.oval(c, r, r * 1.02, skin)
    if mouth:
        pen.poly([add(c, (r * 0.1, -r * 0.35)), add(c, (r * 1.15, -r * 0.45)), add(c, (r * 0.75, -r * 1.2)),
                  add(c, (r * 0.05, -r * 0.9))], skin)
        pen.stroke([add(c, (r * 0.3, -r * 0.55)), add(c, (r * 1.0, -r * 0.6))], BLOOD_DARK)
        pen.dot(add(c, (r * 0.75, -r * 0.5)), BONE[0])
    if hair:
        pen.poly([add(c, (-r * 1.1, -r * 0.2)), add(c, (-r * 0.9, r * 0.75)), add(c, (-r * 0.1, r * 1.25)),
                  add(c, (r * 0.75, r * 0.85)), add(c, (r * 0.15, r * 0.5)), add(c, (-r * 0.4, r * 0.25))], hair)
    if eye:                                                             # 빛나는 눈
        e = add(c, (r * 0.28, r * 0.28))
        pen.stroke([add(e, (-1.0, 0.1)), add(e, (2.0, 0.1))], INK, 2)
        pen.dot(add(e, (0, 0.6)), eye, 2, 2)
        pen.dot(add(e, (1.0, 0.6)), (255, 255, 226, 255))


# ---- 종류 -----------------------------------------------------------------------------------
BASE = {"hip": 11.0, "spine": 10.0, "lean": 24, "head_at": (3.2, 3.8), "head_r": 4.0, "waist_r": 2.9,
        "chest_r": 3.9, "leg_r": 1.7, "arm_r": 1.3, "hands": [(13.0, 1.8), (13.0, -3.2)], "elbow": (0.0, -1.2), "thick": 3.0}

WALKER_LOOKS = {                       # 옷 색 세 벌 (셔츠, 바지, 머리카락, 살)
    "": ((106, 128, 152), (82, 70, 62), (62, 46, 36), (152, 178, 118)),
    "_b": ((164, 82, 64), (66, 74, 92), (36, 32, 34), (160, 172, 128)),
    "_c": ((182, 160, 108), (60, 66, 54), (104, 70, 42), (138, 170, 130)),
}


def walker(pen, j, spec, look=""):
    shirt, pants, hair, skin = (tones(*c) for c in WALKER_LOOKS[look])
    arm(pen, j, 0, spec, far(shirt), far(skin))
    leg(pen, j, 0, spec, far(pants), far(SHOE))
    leg(pen, j, 1, spec, pants, SHOE)
    torso(pen, j, spec, shirt, skin)
    head(pen, j, spec, skin, hair=hair)
    arm(pen, j, 1, spec, shirt, skin)
    pen.dot(add(j["hands"][1], (0.5, -0.5)), BLOOD, 2, 1)


RUNNER = dict(BASE, hip=10.5, spine=11.0, lean=56, head_at=(3.6, 2.0), head_r=3.4, waist_r=2.0, chest_r=2.9,
              leg_r=1.35, arm_r=1.05, hands=[(-11.5, 3.0), (-11.0, -4.5)], elbow=(0.5, -1.6), stride=10.0,
              lift=5.0, bob=2.0, swing=1.8, knee=2.4, thick=2.4)


def runner(pen, j, spec):
    shirt, pants, skin = tones(196, 84, 56), tones(52, 56, 70), tones(178, 164, 134)
    band = tones(232, 46, 40)
    wave = sin(j["t"] * 4 * pi) * 1.2
    arm(pen, j, 0, spec, far(skin), far(skin))
    leg(pen, j, 0, spec, far(pants), far(SHOE))
    leg(pen, j, 1, spec, pants, SHOE)
    torso(pen, j, spec, shirt, skin)
    head(pen, j, spec, skin, eye=(255, 96, 52, 255))
    h = j["head"]
    pen.limb([add(h, (2.4, 1.8)), add(h, (-2.8, 1.8)), add(h, (-5.5, 5.0 + wave)), add(h, (-10.0, 6.0 - wave))],
             [0.9, 0.9, 0.8, 0.4], band)                                 # 날리는 붉은 머리띠
    arm(pen, j, 1, spec, shirt, skin)


BRUTE = dict(BASE, hip=10.0, spine=12.0, lean=30, head_at=(8.0, 0.4), head_r=3.6, waist_r=3.6, chest_r=7.0,
             leg_r=2.7, arm_r=2.6, fist=3.9, hands=[(10.0, -12.0), (-1.5, -13.5)], elbow=(-1.0, 0.5),
             stride=5.0, lift=2.0, gap=4.0, swing=0.7, knee=1.2, thick=5.0)


def brute(pen, j, spec):
    skin, pants, vest = tones(132, 166, 104), tones(88, 66, 52), tones(214, 204, 180)
    arm(pen, j, 0, spec, far(skin), far(skin))
    leg(pen, j, 0, spec, far(pants), far(SHOE))
    leg(pen, j, 1, spec, pants, SHOE)
    pen.limb([j["hip"], torso_point(j, 0.55, -0.5), j["chest"]], [3.6, 5.6, 7.0], skin)
    pen.oval(torso_point(j, 1.05, -3.5), 5.6, 5.0, skin)                 # 솟은 등 근육
    pen.limb([torso_point(j, 0.0, 0), torso_point(j, 0.4, 0.5)], [3.9, 4.2], vest)       # 터진 러닝셔츠
    pen.limb([torso_point(j, 0.4, 2.0), torso_point(j, 1.1, -3.0)], [1.1, 0.9], vest)
    pen.stroke([torso_point(j, 0.8, 4.5), torso_point(j, 0.55, 1.0)], BLOOD, 1)
    pen.stroke([torso_point(j, 1.2, -6.0), torso_point(j, 0.85, -2.0)], (84, 108, 66, 255))
    pen.dot(torso_point(j, 0.2, 1.0), BLOOD_DARK, 3, 2)
    head(pen, j, spec, tones(170, 190, 128), eye=(255, 210, 40, 255))
    arm(pen, j, 1, spec, skin, skin)
    pen.oval(add(j["shoulder"], (-0.5, 0.8)), 4.2, 3.6, skin)            # 가까운 어깨
    pen.stroke([add(j["shoulder"], (-2.5, 0.0)), add(j["shoulder"], (1.0, 2.5))], BONE[1])


CHARGER = dict(BASE, hip=10.5, spine=11.0, lean=64, head_at=(4.4, -0.6), head_r=3.9, waist_r=2.7, chest_r=5.0,
               leg_r=1.9, arm_r=1.7, fist=2.4, hands=[(5.0, -9.0), (-1.0, -10.5)], elbow=(-2.0, 0.0), stride=7.0,
               lift=4.0, gap=2.5, thick=4.0)


def horn(pen, pts, radii, tone):
    pen.limb(pts, radii, tone)


def charger(pen, j, spec):
    skin, pants = tones(124, 138, 176), tones(52, 50, 64)
    ivory = tones(255, 240, 200)
    h = j["head"]
    horn(pen, [add(h, (2.0, 2.5)), add(h, (7.0, 5.0)), add(h, (8.0, 8.5))], [1.2, 0.8, 0.2], far(ivory))
    arm(pen, j, 0, spec, far(skin), far(skin))
    leg(pen, j, 0, spec, far(pants), far(SHOE))
    leg(pen, j, 1, spec, pants, SHOE)
    for u, size in ((0.45, 5.0), (0.75, 6.0), (1.02, 5.0)):              # 등뼈 가시
        pen.poly([torso_point(j, u - 0.16, -3.0), torso_point(j, u + 0.12, -3.0),
                  torso_point(j, u - 0.14, -4.0 - size)], BONE)
    torso(pen, j, spec, skin, tones(150, 96, 104), torn=False)
    pen.limb([torso_point(j, 0.0, 0), torso_point(j, 0.3, 0)], [3.0, 3.0], pants)
    pen.stroke([torso_point(j, 0.85, 2.5), torso_point(j, 0.5, -0.5)], BLOOD, 1)
    arm(pen, j, 1, spec, skin, skin)
    head(pen, j, spec, skin, eye=(255, 70, 50, 255))
    horn(pen, [add(h, (-1.0, 2.0)), add(h, (-0.5, 6.5)), add(h, (5.0, 9.0)), add(h, (11.0, 8.0)), add(h, (14.0, 11.5))],
         [2.2, 1.9, 1.5, 1.0, 0.15], ivory)                               # 앞으로 크게 휜 뿔 하나


ARMORED = dict(BASE, hip=11.0, spine=10.0, lean=12, head_at=(1.4, 4.6), head_r=3.8, waist_r=3.4, chest_r=4.4,
               leg_r=2.1, arm_r=1.8, hands=[(5.0, -4.0), (8.0, -4.0)], stride=4.0, lift=2.0, swing=0.2, thick=3.6)


def armored(pen, j, spec):
    cloth, steel, skin = tones(62, 72, 92), tones(150, 168, 190), tones(140, 160, 116)
    visor = (110, 220, 255, 255)
    arm(pen, j, 0, spec, far(cloth), far(skin))
    leg(pen, j, 0, spec, far(cloth), far(SHOE))
    leg(pen, j, 1, spec, cloth, SHOE)
    pen.oval(add(mix(j["hip"], j["feet"][1], 0.55), (1.8, 0.5)), 2.0, 2.2, steel)           # 무릎 보호대
    torso(pen, j, spec, cloth, skin, torn=False)
    pen.limb([torso_point(j, 0.45, 1.0), torso_point(j, 0.95, 0.8)], [3.2, 3.8], steel)      # 가슴판
    pen.limb([torso_point(j, 0.08, -2.5), torso_point(j, 0.08, 2.5)], [1.2, 1.2], tones(120, 96, 56))
    h = j["head"]
    head(pen, j, spec, skin, eye=None)
    pen.poly([add(h, (-5.2, -0.8)), add(h, (-4.6, 3.4)), add(h, (-1.6, 5.6)), add(h, (2.4, 5.2)),
              add(h, (5.0, 2.0)), add(h, (5.4, 0.6))], steel)           # 철모
    pen.limb([add(h, (-3.5, 5.0)), add(h, (0.5, 7.0)), add(h, (3.0, 5.4))], [0.7, 1.1, 0.6], tones(214, 62, 46))
    pen.stroke([add(h, (0.2, -0.2)), add(h, (4.6, -0.2))], visor, 1)
    arm(pen, j, 1, spec, cloth, skin)
    pen.oval(add(j["shoulder"], (-1.5, 0.6)), 3.6, 2.8, steel)           # 어깨판
    s = j["hands"][1]
    lay = min(1.0, max(0.0, (j["chest"][1] - j["hip"][1]) / spec["spine"]))
    if j["pose"] == "down" and lay < 0.6:                                # 넘어지면 방패는 바닥에
        pen.poly([(s[0] - 6, 0), (s[0] + 6, 0), (s[0] + 5, 3.5), (s[0] - 5, 3.5)], steel)
        pen.stroke([(s[0] - 4, 1.8), (s[0] + 4, 1.8)], visor)
        return
    x, y = s[0] + 2.5, max(11.5, s[1] - 0.5)
    pen.poly([(x - 3.4, y + 9.5), (x + 3.6, y + 9.5), (x + 4.4, y + 7.5), (x + 4.4, y - 8.5),
              (x + 1.0, y - 10.5), (x - 3.4, y - 8.5)], steel)           # 커다란 네모 방패
    pen.poly([(x - 1.6, y + 7.5), (x + 2.6, y + 7.5), (x + 2.6, y + 4.5), (x - 1.6, y + 4.5)],
             tones(52, 96, 122), flat=True)
    pen.stroke([(x - 1.2, y + 6.8), (x + 1.2, y + 6.8)], visor)
    pen.stroke([(x - 2.8, y + 1.0), (x + 3.8, y + 1.0)], (232, 190, 56, 255), 2)
    for dx, dy in ((-2, 8.4), (3, 8.4), (-2, -7.5), (3, -7.5)):
        pen.dot((x + dx, y + dy), (232, 240, 248, 255))
    pen.stroke([(x - 1, y - 2), (x + 2, y - 5), (x + 1, y - 7)], BLOOD)


BOMBER = dict(BASE, hip=10.5, spine=9.5, lean=34, head_at=(4.6, 2.8), head_r=3.6, waist_r=2.4, chest_r=3.2,
              leg_r=1.5, arm_r=1.2, hands=[(8.0, 6.0), (9.5, 1.0)], elbow=(1.5, -2.5), stride=6.5, lift=3.5)


def bomber(pen, j, spec):
    shirt, pants, skin = tones(214, 150, 62), tones(70, 58, 56), tones(168, 160, 112)
    iron, red = tones(74, 68, 78), tones(220, 54, 38)
    spark = j["i"] % 2
    bx, by = torso_point(j, 0.95, -7.0)
    by = max(7.5, by)
    arm(pen, j, 0, spec, far(shirt), far(skin))
    leg(pen, j, 0, spec, far(pants), far(SHOE))
    pen.oval((bx, by), 7.6, 7.4, iron)                                   # 등에 진 커다란 폭탄
    pen.limb([(bx - 6.6, by - 0.8), (bx + 6.6, by - 0.8)], [1.2, 1.2], red, line=False)
    pen.stroke([(bx - 4.5, by + 4.0), (bx - 2.0, by + 5.6)], (200, 200, 214, 255))
    pen.poly([(bx - 3.0, by + 6.6), (bx + 0.6, by + 6.6), (bx + 0.2, by + 9.4), (bx - 2.6, by + 9.4)], tones(150, 150, 162))
    fuse = [(bx - 1.2, by + 9.4), (bx - 3.0, by + 12.0), (bx - 6.0, by + 12.4)]
    pen.limb(fuse, [0.6, 0.6, 0.6], tones(204, 172, 112))
    fx, fy = fuse[-1]
    arms = ((-3.0, 0), (3.0, 0), (0, 3.0), (0, -3.0)) if spark else ((-2.2, 2.2), (2.2, 2.2), (-2.2, -2.2), (2.2, -2.2))
    for dx, dy in arms:
        pen.stroke([(fx, fy), (fx + dx, fy + dy)], (255, 160, 40, 255))
    pen.dot((fx - 0.5, fy + 0.5), (255, 246, 170, 255), 2, 2)
    leg(pen, j, 1, spec, pants, SHOE)
    torso(pen, j, spec, shirt, skin)
    pen.stroke([torso_point(j, 1.0, -2.0), torso_point(j, 0.35, 3.0)], (40, 28, 26, 255), 2)       # 멜빵
    for v in (0.4, 2.2):                                                 # 배에 두른 다이너마이트
        pen.limb([torso_point(j, 0.1, v + 0.6), torso_point(j, 0.5, v + 0.6)], [0.8, 0.8], red)
        pen.dot(torso_point(j, 0.56, v + 0.6), (255, 220, 90, 255))
    head(pen, j, spec, skin, eye=(255, 120, 40, 255), hair=tones(54, 40, 34))
    arm(pen, j, 1, spec, shirt, skin)


SPLITTER = dict(BASE, hip=10.0, spine=10.0, lean=2, head_at=(0.4, 5.2), head_r=3.5, waist_r=4.4, chest_r=4.2,
                leg_r=2.0, arm_r=1.4, hands=[(9.0, -1.0), (-6.5, -7.0)], stride=3.8, lift=1.8, gap=3.0,
                swing=0.6, thick=5.0)


def splitter(pen, j, spec):
    skin, flesh, pants = tones(150, 136, 150), tones(196, 130, 160), tones(70, 56, 82)
    pus = (196, 244, 104, 255)
    pulse = (0.0, 0.5, 0.9, 0.4)[j["i"] % 4]
    h = j["head"]
    arm(pen, j, 0, spec, far(skin), far(skin))
    leg(pen, j, 0, spec, far(pants), far(SHOE))
    leg(pen, j, 1, spec, pants, SHOE)
    torso(pen, j, spec, tones(96, 82, 122), skin, torn=False)
    bx, by = torso_point(j, 0.42, 4.0)
    by = max(7.6, by)
    pen.oval((bx, by), 8.4 + pulse, 7.2 + pulse * 0.5, flesh)            # 터질 듯 부푼 배
    pen.stroke([(bx - 3, by + 6), (bx - 1, by + 1), (bx + 2, by - 1), (bx + 3, by - 5)], (112, 40, 84, 255))
    pen.stroke([(bx - 1, by + 1), (bx - 5, by - 2)], (112, 40, 84, 255))
    for dx, dy, r in ((3.6, 2.6, 1.9), (-3.4, -3.6, 1.5), (5.4, -2.6, 1.2)):
        pen.oval((bx + dx, by + dy), r, r, tones(176, 224, 92))
        pen.dot((bx + dx - 0.5, by + dy + 0.5), pus)
    second = add(j["shoulder"], (-6.2, 4.4 + pulse))                     # 어깨에서 돋는 두 번째 머리
    pen.limb([add(j["shoulder"], (-2.0, 0.0)), second], [2.6, 2.0], flesh)
    head(pen, j, spec, flesh, eye=(226, 120, 255, 255), at=second, r=3.1)
    head(pen, j, spec, skin, eye=(226, 120, 255, 255))
    pen.dot(add(h, (-2.0, 3.0)), BLOOD, 2, 1)
    arm(pen, j, 1, spec, skin, skin)


SPITTER = dict(BASE, hip=13.0, spine=9.0, lean=18, head_at=(2.2, 10.2), head_r=3.0, waist_r=2.2, chest_r=3.2,
               leg_r=1.25, arm_r=1.0, hands=[(3.0, -10.0), (-4.0, -10.0)], stride=5.5, lift=3.0, thick=2.4)


def spitter_body(pen, j, spec, swell, spray, glow=None):
    """긴 목 + 턱 밑의 커다란 침주머니. glow 가 있으면 빛나는 부분만 거기에 또 그린다."""
    skin, rag, sac = tones(116, 150, 92), tones(100, 82, 62), tones(176, 232, 58)
    h = j["head"]
    neck = mix(j["chest"], h, 0.45)
    arm(pen, j, 0, spec, far(skin), far(skin))
    leg(pen, j, 0, spec, far(rag), far(skin))
    leg(pen, j, 1, spec, rag, skin)
    torso(pen, j, spec, rag, skin)
    for u, r in ((0.55, 2.4), (0.95, 2.8)):                              # 등의 혹
        c = torso_point(j, u, -3.4)
        pen.oval(c, r, r, skin)
        pen.dot(c, sac[0], 2, 1)
    pen.limb([j["chest"], add(neck, (-1.8, 0.5)), h], [2.4, 1.7, 1.7], skin)
    at = add(neck, (3.2 + swell * 0.5, -1.2))
    r = 3.6 + swell
    for p in (pen, glow):
        if p:
            p.oval(at, r, r * 0.95, sac, line=p is pen)
            p.dot(add(at, (-r * 0.4, r * 0.4)), (244, 255, 180, 255), 2, 2)
    pen.stroke([add(at, (-1.0, -r + 1)), add(at, (0.5, 0.0)), add(at, (r - 1.5, 1.0))], (104, 150, 30, 255))
    head(pen, j, spec, skin, eye=(200, 255, 80, 255), mouth=False)
    gape = 1.0 + spray * 2.6                                             # 크게 벌어지는 턱
    pen.poly([add(h, (0.5, 0.2)), add(h, (6.4, 1.0 + gape * 0.5)), add(h, (3.0, -0.6))], skin)
    pen.poly([add(h, (0.2, -1.2)), add(h, (5.4, -1.4 - gape)), add(h, (1.0, -3.4))], skin)
    for p in (pen, glow):
        if p:
            p.stroke([add(h, (2.0, -0.8)), add(h, (4.8, -0.6 - gape * 0.3))], (210, 255, 90, 255), 1)
    arm(pen, j, 1, spec, skin, skin)
    if spray:
        for p in (pen, glow):
            if p:
                m = add(h, (6.0, -0.4))
                p.limb([m, add(m, (3.5, -0.6)), add(m, (7.0, -2.6))], [0.7, 1.3, 0.8], sac, line=False)
                p.dot(add(m, (9.0, -5.0)), sac[0], 2, 2)
    else:
        pen.stroke([add(h, (4.4, -2.2)), add(h, (4.6, -5.0))], sac[1])        # 흐르는 침


BOSS = dict(BASE, hip=11.0, spine=11.0, lean=24, head_at=(6.0, 2.0), head_r=4.0, waist_r=3.4, chest_r=6.0,
            leg_r=2.3, arm_r=1.9, fist=2.5, hands=[(13.0, -2.0), (5.0, -10.5)], elbow=(-1.0, -1.5),
            stride=5.5, lift=2.5, gap=3.5, swing=0.8, thick=5.0)


def boss(pen, j, spec):
    skin, pants, plate = tones(132, 70, 76), tones(58, 38, 48), tones(70, 46, 62)
    ivory = tones(232, 255, 244)
    core, hot = (255, 132, 30, 255), (255, 236, 120, 255)
    pulse = (0.0, 0.3, 0.6, 0.3)[j["i"] % 4]
    h = j["head"]
    horn(pen, [add(h, (1.5, 2.5)), add(h, (7.5, 4.0)), add(h, (10.0, 9.0)), add(h, (8.5, 13.0))], [1.9, 1.4, 0.9, 0.15], far(ivory))
    arm(pen, j, 0, spec, far(skin), far(skin), ivory)
    leg(pen, j, 0, spec, far(pants), far(SHOE))
    leg(pen, j, 1, spec, pants, SHOE)
    for u, dx, dy in ((0.55, -8.0, 1.0), (1.05, -7.0, 7.0)):         # 등에서 솟은 뼈 가시
        root = torso_point(j, u, -3.5)
        tip = (root[0] + dx, max(1.0, root[1] + dy))
        pen.limb([root, tip], [1.7, 0.15], ivory)
    pen.limb([j["hip"], torso_point(j, 0.55, 0), j["chest"]], [3.2, 4.8, 6.0], skin)
    pen.oval(torso_point(j, 1.0, -3.0), 4.8, 4.2, plate)
    pen.limb([torso_point(j, 0.0, 0), torso_point(j, 0.25, 0)], [3.6, 3.6], pants)
    c = torso_point(j, 0.65, 2.6)                                        # 빛나는 가슴 핵
    for u, v in ((1.05, 4.5), (0.15, 3.0), (0.45, -3.0), (1.05, -0.5)):    # 핵에서 뻗는 핏줄
        pen.stroke([c, torso_point(j, u, v)], core, 0.5)
    pen.oval(c, 2.8 + pulse, 2.8 + pulse, (core, core, core))
    pen.oval(c, 1.4 + pulse * 0.6, 1.4 + pulse * 0.6, (hot, hot, hot), line=False)
    head(pen, j, spec, skin, eye=hot)
    horn(pen, [add(h, (-1.5, 2.0)), add(h, (-7.5, 4.0)), add(h, (-9.0, 10.0)), add(h, (-5.5, 15.0))],
         [2.5, 1.9, 1.2, 0.15], ivory)                                    # 위로 휜 큰 뿔 두 개
    arm(pen, j, 1, spec, skin, skin, ivory)
    pen.oval(add(j["shoulder"], (-1.5, 0.6)), 3.8, 3.0, plate)
    hand = j["hands"][1]
    for dx in (-1.0, 3.0):                                          # 큰 발톱
        pen.limb([add(hand, (dx * 0.4, -1.0)), (hand[0] + dx + 1.2, max(0.5, hand[1] - 4.5))], [1.0, 0.15], ivory)


def human(draw, spec, pose, i, n, cell, ground, k=1.0):
    pen = Pen(cell[0], cell[1], ground, k)
    if pose == "down":
        j = fallen(pose_of(spec, "hurt", 0, 3), spec, i)
        j["pose"], j["i"] = "down", i
    else:
        j = pose_of(spec, pose, i, n)
    draw(pen, j, spec)
    if pose == "down" and i >= 3:
        pool = Image.new("RGBA", pen.img.size)
        d = ImageDraw.Draw(pool)
        x, y = pen.p((j["chest"][0], 0))
        w = (7 + (i - 3) * 4) * k
        d.ellipse((x - w, y - 2.2 * k, x + w, y + 1 * k), fill=(112, 18, 22, 235))
        pool.alpha_composite(pen.img)
        pen.img = pool
    pen.outline()
    return pen.img


# ---- 기는 놈 (다리가 없는 반 토막) ------------------------------------------------------------
def crawler_frame(pose, i, n, cell, ground):
    pen = Pen(*cell, ground)
    skin, shirt = tones(158, 182, 120), tones(120, 96, 128)
    t = i / n
    a = sin(2 * pi * t) if pose != "down" else 0.0
    lunge = (0, -1, -2, 0, 4, 3, 2, 0)[i] if pose == "attack" else (-2, -3, -1)[i] if pose == "hurt" else 0
    flat = pose == "down"
    hip = (-7.0 + lunge * 0.5, 2.8)
    chest = (3.0 + lunge, 4.2 if flat else 6.2 + abs(a))
    head_at = (chest[0] + 6.0, 3.8 if flat else chest[1] + 3.4)
    # 끌리는 창자와 척추
    pen.limb([hip, (-12.0, 1.4 + a * 0.5), (-17.0, 2.0 - a * 0.6), (-21.0, 1.0)], [2.0, 1.5, 1.2, 0.8], tones(176, 54, 56))
    pen.limb([(-9.0, 3.4), (-14.5, 4.0 + a)], [1.0, 0.5], BONE)
    for x in (-10.5, -13.0):
        pen.dot((x, 5.0 + a * 0.5), BONE[0], 1, 2)
    far_hand = (chest[0] + 8.0 - a * 5.0, 1.2 + max(0.0, a) * 3.0)
    pen.limb([chest, (far_hand[0] - 4.0, far_hand[1] + 4.0), far_hand], [1.7, 1.3, 1.1], far(skin))
    pen.limb([hip, chest], [2.8, 4.0], shirt)
    pen.stroke([(-3.0, 4.6), (0.0, 6.6)], BONE[0])
    pen.stroke([(-4.6, 3.4), (-1.6, 5.4)], BONE[0])
    pen.dot((-6.0, 3.4), BLOOD, 3, 2)
    j = {"head": head_at}
    head(pen, j, {"head_r": 3.7}, skin, eye=None if flat else (255, 232, 70, 255), hair=tones(48, 38, 34))
    if flat:
        hand, elbow = (15.0, 1.2), (8.0, 1.6)
    else:
        up = max(0.0, -a) if pose in ("walk", "idle") else max(0.0, (0, 2, 4, 3, 0, 0, 0, 0)[i % 8] / 4)
        hand = (chest[0] + 10.0 + a * 4.0 + lunge * 0.6, 1.4 + up * 10.0)
        elbow = (chest[0] + 1.5 + a * 2.0, 9.5 + up * 4.0)           # 높이 든 팔꿈치
    pen.limb([(chest[0] - 1.0, chest[1] + 1.0), elbow, hand], [2.1, 1.5, 1.2], skin)
    pen.oval(hand, 1.8, 1.6, skin)
    for dx, dy in ((2.6, 0.4), (2.4, -1.2), (0.8, -2.0)):
        pen.stroke([hand, (hand[0] + dx, max(0.2, hand[1] + dy))], BONE[0])
    pen.outline()
    return pen.img


# ---- 작은 놈 --------------------------------------------------------------------------------
IMP = dict(BASE, hip=6.0, spine=6.0, lean=14, head_at=(1.6, 6.0), head_r=5.6, waist_r=2.4, chest_r=2.8,
           leg_r=1.4, arm_r=1.1, hands=[(7.5, 2.0), (7.0, -2.0)], stride=4.5, lift=3.0, gap=1.0, thick=3.0, knee=1.0)
IMP_LOOKS = {"green": ((132, 190, 92), (104, 80, 60)), "brown": ((176, 132, 96), (74, 92, 100)),
             "pale": ((200, 206, 196), (128, 70, 96))}


def imp_draw(colour):
    def draw(pen, j, spec):
        skin, cloth = (tones(*c) for c in IMP_LOOKS[colour])
        h = j["head"]
        for dx, tx in ((-2.5, -10.5), (2.0, 1.0)):                       # 뾰족한 귀
            pen.poly([add(h, (dx - 2.0, 1.0)), add(h, (dx + 0.5, 3.5)), add(h, (tx, 8.0 if tx < -5 else 9.0))],
                     far(skin) if dx > 0 else skin)
        arm(pen, j, 0, spec, far(skin), far(skin))
        leg(pen, j, 0, spec, far(cloth), far(skin))
        leg(pen, j, 1, spec, cloth, skin)
        torso(pen, j, spec, cloth, skin, torn=False)
        pen.dot(torso_point(j, 0.5, 0.5), BLOOD, 2, 2)
        head(pen, j, spec, skin, eye=(255, 216, 50, 255))
        pen.dot(add(h, (-2.0, 3.6)), BLOOD, 2, 1)
        pen.stroke([add(h, (-3.0, 3.0)), add(h, (-0.5, 1.8))], BLOOD_DARK)
        arm(pen, j, 1, spec, skin, skin)
    return draw


# ---- 감염견 ---------------------------------------------------------------------------------
def dog_frame(pose, i, n, cell, ground):
    pen = Pen(*cell, ground)
    fur, mange, belly = tones(148, 96, 72), tones(174, 112, 108), tones(112, 72, 60)
    t = i / n
    run = pose == "walk"
    a = sin(2 * pi * t) if run else 0.0
    bob = abs(a) * 2.0 if run else (0, 0.4, 0.8, 0.3)[i % 4] if pose == "idle" else 0.0
    lunge = (0, 3, 5, 2)[i] if pose == "attack" else (-2, -3, -1)[i] if pose == "hurt" else 0
    tip = (0, 0.45, 0.85, 1.0, 1.0)[i] if pose == "down" else 0.0
    h = 9.5 + bob - tip * 6.0
    rear, front = (-8.0 + lunge * 0.4, h), (4.0 + lunge, h + 1.0 - (1.5 if run else 0))
    spread = a * 6.0 if run else 0.0
    paws = [(rear[0] - 2.0 - spread, 1.0 + max(0.0, a) * 3.0), (front[0] + 1.0 + spread, 1.0 + max(0.0, a) * 3.0),
            (rear[0] + 1.0 + spread * 0.7, 1.0 + max(0.0, -a) * 3.0), (front[0] + 4.0 - spread * 0.7, 1.0 + max(0.0, -a) * 3.0)]
    if tip:
        paws = [(p[0] + (3 if k % 2 else -3) * tip, 1.0 + tip * (1.0 + k % 2)) for k, p in enumerate(paws)]

    def dog_leg(k, tone):
        root = rear if k % 2 == 0 else front
        paw = paws[k]
        joint = mix(root, paw, 0.55)
        joint = (joint[0] + (-2.6 if k % 2 == 0 else 1.2), joint[1])
        pen.limb([root, joint, paw], [2.1, 1.1, 0.9], tone)
        pen.limb([paw, (paw[0] + 1.8, paw[1] - 0.2)], [0.9, 0.7], tone)

    dog_leg(0, far(fur))
    dog_leg(1, far(fur))
    wag = sin(4 * pi * t) * 1.5
    pen.limb([rear, (rear[0] - 6.0, rear[1] + 3.0 + wag), (rear[0] - 9.0, rear[1] + 7.0 * (1 - tip) + wag)],
             [1.4, 1.0, 0.4], fur)
    pen.limb([rear, mix(rear, front, 0.5), front], [3.3, 2.8, 4.4], fur)
    for u in (0.1, 0.38, 0.66, 0.94):                                    # 곤두선 등뼈
        x, y = mix(rear, front, u)
        pen.poly([(x - 1.4, y + 2.4), (x + 1.4, y + 2.4), (x - 1.8, y + 6.6)], BONE)
    pen.oval(mix(rear, front, 0.4), 3.4, 2.0, mange, line=False)
    for u in (0.28, 0.42, 0.56):                                         # 드러난 갈비
        x, y = mix(rear, front, u)
        pen.stroke([(x, y + 1.4), (x - 0.8, y - 1.6)], BONE[0])
    pen.dot(mix(rear, front, 0.1), BLOOD, 2, 2)
    head_c = (front[0] + 6.0, max(3.4, front[1] + 2.4 - (2.0 if run else 0) - tip * 1.0))
    pen.limb([front, head_c], [3.4, 2.8], fur)
    pen.poly([(head_c[0] - 2.6, head_c[1] + 1.5), (head_c[0] + 0.4, head_c[1] + 2.5),
              (head_c[0] - 3.6, head_c[1] + 7.0)], fur)                  # 귀
    gape = (1.0, 3.2, 4.0, 2.0)[i] if pose == "attack" else 1.2
    pen.oval(head_c, 3.4, 3.0, fur)
    pen.limb([(head_c[0] + 1.0, head_c[1] + 0.2), (head_c[0] + 7.0, head_c[1] - 0.2)], [1.9, 1.1], belly)
    pen.limb([(head_c[0] + 0.5, head_c[1] - 1.8), (head_c[0] + 5.4, max(0.8, head_c[1] - 1.6 - gape))], [1.1, 0.7], mange)
    pen.stroke([(head_c[0] + 2.0, head_c[1] - 1.4), (head_c[0] + 6.4, head_c[1] - 1.4)], BLOOD)
    for x in (3.4, 5.6):
        pen.dot((head_c[0] + x, head_c[1] - 1.2), BONE[0])
    if pose != "down" or i < 2:
        pen.dot((head_c[0] + 0.6, head_c[1] + 1.4), (255, 60, 40, 255), 2, 2)
        pen.dot((head_c[0] + 1.6, head_c[1] + 1.4), (255, 214, 150, 255))
    dog_leg(2, fur)
    dog_leg(3, fur)
    pen.outline()
    return pen.img


# ---- 저장 -----------------------------------------------------------------------------------
def strip(frames):
    w, h = frames[0].size
    out = Image.new("RGBA", (w * len(frames), h))
    for i, f in enumerate(frames):
        out.paste(f, (i * w, 0))
    return out


def save(name, sheets, cell, person, feet):
    out = FIELD / name
    out.mkdir(exist_ok=True)
    for pose, frames in sheets.items():
        strip(frames).save(out / f"{pose}.png")
    meta = {"_size": {"cell": list(cell), "person_px": person, "feet": feet}}
    (out / "look.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(name, {p: len(f) for p, f in sheets.items()})


def people(name, draw, spec):
    cell, ground = (64, 48), 44
    sheets = {pose: [human(draw, spec, "walk" if pose == "crawl" else pose, i, n, cell, ground) for i in range(n)]
              for pose, n in FRAMES.items()}
    sheets["crawl"] = [crawler_frame("walk", i, 8, cell, ground) for i in range(8)]
    save(name, sheets, cell, 32, 3)


def boss_sheets():
    """보스: 두 배 해상도 + 붉은 테."""
    cell, ground = (128, 96), 87

    def one(pose, i, n):
        img = human(boss, BOSS, pose, i, n, cell, ground, k=1.9)
        for colour in (INK, (255, 52, 30, 235)):
            pen = Pen(*cell, ground)
            pen.img = img
            pen.outline(colour)
        return img

    sheets = {pose: [one("walk" if pose == "crawl" else pose, i, n) for i in range(n)] for pose, n in FRAMES.items()}
    save("boss_sheet", sheets, cell, 64, 6)


def spitter_images():
    """침 좀비: 64x64 낱장, 땅은 58째 줄. _glow 는 게임이 공격 때 겹치는 빛나는 부분."""
    out = FIELD / "spitter_edge"
    out.mkdir(exist_ok=True)
    poses = {"idle": ("idle", 0, 4, 0.0, 0), "walk_a": ("walk", 1, 12, 0.0, 0), "walk_b": ("walk", 7, 12, 0.0, 0),
             "windup": ("attack", 2, 8, 2.2, 0), "release": ("attack", 4, 8, 0.4, 1), "recover": ("attack", 6, 8, -0.6, 0),
             "hurt": ("hurt", 1, 3, 0.0, 0), "down": ("down", 4, 5, -1.2, 0)}
    for name, (pose, i, n, swell, spray) in poses.items():
        glow = Pen(64, 64, 57)
        human(lambda pen, j, spec: spitter_body(pen, j, spec, swell, spray, glow), SPITTER, pose, i, n, (64, 64), 57).save(
            out / f"{name}.png")
        glow.img.save(out / f"{name}_glow.png")
    print("spitter_edge", len(poses))


def build():
    for look in WALKER_LOOKS:
        people(f"zombie_edge{look}", lambda pen, j, spec, look=look: walker(pen, j, spec, look), BASE)
    for name, draw, spec in (("runner", runner, RUNNER), ("brute", brute, BRUTE), ("charger", charger, CHARGER),
                             ("armored", armored, ARMORED), ("bomber", bomber, BOMBER), ("splitter", splitter, SPLITTER)):
        people(f"mon_{name}", draw, spec)
    cell, ground = (64, 48), 44
    save("mon_crawler", {pose: [crawler_frame(pose, i, n, cell, ground) for i in range(n)]
                         for pose, n in (("walk", 8), ("idle", 8), ("attack", 8), ("hurt", 3), ("down", 1))}, cell, 32, 3)
    for colour in IMP_LOOKS:
        save(f"mon_imp_{colour}", {pose: [human(imp_draw(colour), IMP, "walk" if pose == "walk" else pose, i, n,
                                                (48, 48), 44) for i in range(n)]
                                   for pose, n in (("walk", 4), ("idle", 7), ("attack", 4), ("hurt", 3), ("down", 5))},
             (48, 48), 32, 3)
    save("mon_dog", {pose: [dog_frame(pose, i, n, (48, 34), 30) for i in range(n)]
                     for pose, n in (("walk", 5), ("idle", 4), ("attack", 4), ("hurt", 3), ("down", 5))},
         (48, 34), 32, 3)
    spitter_images()
    boss_sheets()


if __name__ == "__main__":
    build()
