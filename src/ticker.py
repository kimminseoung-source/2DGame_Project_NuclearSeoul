"""벌판 모드의 알림 띠 (2026-12-12 사용자 "화면 안에 글자가 너무 크게 뜸, 가운데를 거의 다 가림").

규칙
- 게임 중에는 화면 가운데 40%(CENTER)에 알림 글자·배너를 두지 않는다.
- 무기 진화·임무·웨이브 예고·보스·구역 이름·보급·강화 알림은 모두 HUD 아래의 한 줄(Y)에 차례로 뜬다.
- 한 번에 하나, SHOW초(밀려 있으면 SHORT초). 글자는 본문 크기.
- 게임 중 글자 크기는 세 가지뿐: 제목(굵게 2배) · 본문(굵게) · 작은 글(보통).
"""
from math import cos, sin

import map_events
import pixel_ui as px
import ui

TITLE = {"bold": True, "scale": 2}
BODY = {"bold": True}
SMALL = {"bold": False}

CENTER = (192, 108, 448, 252)       # 640x360에서 가로·세로 가운데 40%
Y = 43                              # 띠의 윗변 (시계 바로 아래. 뜬 동안 임무 칸은 비킨다)
H = 18
SHOW, SHORT = 1.8, 1.5              # s
WAITING = 4                         # 기다리는 알림이 이보다 많으면 오래된 것부터 버린다
GOLD, PAPER = (255, 208, 70), (236, 228, 206)


class Ticker:
    def __init__(self):
        self.now = None             # [제목, 덧말, 지난 s, 보일 s, 색, 화살표 각도 또는 None]
        self.waiting = []
        self.shown = []             # 점검용: 지금까지 띄운 제목

    def push(self, title, sub="", colour=GOLD, urgent=False, idle=False, arrow=None):
        """urgent: 지금 것을 밀어내고 바로. idle: 비어 있을 때만(구역 이름처럼 놓쳐도 되는 것)."""
        item = [title, sub, 0.0, SHOW, colour, arrow]
        if idle and (self.now is not None or self.waiting):
            return
        self.waiting = [w for w in self.waiting if w[0] != title]
        if self.now is None:
            self._start(item)
        elif urgent:
            if self.now[2] < 0.5:                      # 방금 뜬 것은 뒤에 다시
                self.waiting.insert(0, [*self.now[:2], 0.0, SHORT, *self.now[4:]])
            self._start(item)
        else:
            self.waiting.append(item)
        del self.waiting[WAITING:]

    def _start(self, item):
        self.now = item
        self.shown.append(item[0])
        del self.shown[:-60]

    def clear(self):
        self.now, self.waiting = None, []

    def update(self, dt):
        if self.now is None:
            return
        self.now[2] += dt
        if self.now[2] >= (SHORT if self.waiting else self.now[3]):
            self.now = None
            if self.waiting:
                self._start(self.waiting.pop(0))

    def rect(self):
        """지금 띠가 차지하는 (l, t, r, b), 없으면 None."""
        if self.now is None:
            return None
        title, sub, _, _, _, arrow = self.now
        w = px.width(title, bold(title)) + (px.width(sub) + 10 if sub else 0) + (22 if arrow is not None else 0) + 18
        w = min(620, w)
        return 320 - w // 2, Y, 320 + w // 2, Y + H - 1

    def draw(self):
        if self.now is None:
            return
        title, sub, age, _, colour, arrow = self.now
        l, t, r, b = self.rect()
        drop = round(max(0.0, 1 - age / 0.15) * 4)          # 살짝 내려오며 나타난다
        t, b = t - drop, b - drop
        ui.panel(l, t, r, b, hot=age < 0.5)
        px.rect(l + 3, t + 4, l + 4, b - 4, colour)
        x = l + 9
        px.text(x, t + 3, title, colour, bold=bold(title))
        x += px.width(title, bold(title)) + 10
        if sub:
            px.text(x, t + 3, sub, PAPER, **SMALL)
        if arrow is not None:                               # 무리가 오는 쪽
            nudge = 2 * sin(age * 10)
            map_events.arrow(r - 13 + cos(arrow) * nudge, t + 9 - sin(arrow) * nudge, -arrow, colour)


def bold(s):
    """굵은 글꼴의 "총"은 "층", "통"은 "동"처럼 보인다: 그 글자가 있으면 보통 글꼴."""
    return not ("총" in s or "통" in s)


def hits_center(l, t, r, b):
    cl, ct, cr, cb = CENTER
    return l < cr and r > cl and t < cb and b > ct


def outside(x, y, text, bold=True):
    """가운데 x에 놓을 글자(위 y)가 화면 가운데에 걸리면 위나 아래로 비켜 놓을 y."""
    half = px.width(text, bold) // 2
    if not hits_center(x - half, y, x + half, y + 12):
        return y
    return CENTER[1] - 13 if y < 180 else CENTER[3] + 2
