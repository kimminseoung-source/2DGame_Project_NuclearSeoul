"""벌판 모드의 시간표형 웨이브 (2026-12-12 사용자 "나오는 패턴도 지루하지 않게").
약 1분마다 모양이 다른 무리가 하나씩 온다. 시작 WARN초 전에 화면 위에 이름과 방향 화살표로 알린다.
화면은 흔들지 않는다(사용자 멀미). horde.Waves 가 하나 들고 update 를 부른다.

    rush     한쪽에서 돌진하는 무리 (달리는 놈 섞임)
    dogs     감염견 떼: 빠르고 낮게, 한 덩어리로
    ring     원형 포위: 빈 곳 하나 (화살표 = 빈 곳)
    bombers  자폭병이 한 줄로 걸어온다: 앞놈을 쏘면 줄줄이 터진다
    escort   엘리트 덩치 + 호위
    snipers  침 뱉는 놈 저격조
    rest     잠깐 쉬는 구간: 새 좀비가 거의 안 나온다
"""
import random
from math import ceil, cos, hypot, pi, sin

import map_events
import pixel_ui as px

# (시작 s, 이름). 간격 50~70초. 새 종류 알림(specials.SCHEDULE: 75·150·230·320)과 겹치지 않게.
TABLE = ((42.0, "rush"), (100.0, "dogs"), (165.0, "ring"), (215.0, "rest"), (265.0, "bombers"),
         (335.0, "escort"), (390.0, "snipers"), (445.0, "dogs"), (505.0, "ring"), (558.0, "rush"))
WARN = 3.0                   # s: 예고
SHOW_AFTER = 1.0             # s: 시작한 뒤에도 잠깐 남는다
REST_TIME = 11.0             # s
RING_GAP = 1.5               # radian: 포위의 틈 (약 86도)
TITLE = {"rush": ("돌진 무리!", (255, 150, 60)), "dogs": ("감염견 떼!", (255, 96, 80)),
         "ring": ("포위! 빈 곳으로", (255, 206, 70)), "bombers": ("자폭병 행렬!", (255, 130, 40)),
         "escort": ("엘리트와 호위대!", (255, 214, 80)), "snipers": ("침 저격조!", (150, 240, 100)),
         "rest": ("잠깐 쉬는 시간", (150, 220, 255))}


class Show:
    def __init__(self):
        self.next = 0
        self.coming = None       # [이름, 각도, 시작 s]
        self.banner = None       # [이름, 각도, 시작 s]
        self.rest = 0.0
        self.done = []           # 점검용: (이름, 실제로 나온 수)

    def update(self, dt, game):
        t = game.clock
        self.rest = max(0.0, self.rest - dt)
        if self.banner is not None and t > self.banner[2] + SHOW_AFTER:
            self.banner = None
        if game.spawner.boss is not None:
            self.coming = self.banner = None
            self.rest = 0.0
            return
        while self.next < len(TABLE) and t > TABLE[self.next][0] + 8:      # 시간을 건너뛰었으면 지나간 것은 버린다
            self.next += 1
        if self.coming is None and self.next < len(TABLE) and t >= TABLE[self.next][0] - WARN:
            at, name = TABLE[self.next]
            self.next += 1
            self.announce(game, name, max(at, t + WARN))
        if self.coming is not None and t >= self.coming[2]:
            name, angle, _ = self.coming
            self.coming = None
            self.start(game, name, angle)

    def announce(self, game, name, at):
        ahead = game.events.come_from()[0]                  # 가끔 가려는 앞길에서
        angle = random.uniform(-pi, pi) if ahead is None else ahead
        if name == "snipers":                                # 옆에서: 사거리가 화면 위아래보다 길다
            angle = 0.0 if cos(angle) >= 0 else pi
        self.coming = [name, angle, at]
        self.banner = self.coming
        game.sounds.play("alert" if name == "rest" else "warn", 0.7)

    def room(self, game, n, most):
        """n 마리 자리를 만든다: 꽉 찼으면 화면 밖의 평범한 놈을 먼 것부터 치운다."""
        alive = sum(1 for z in game.zombies if z.alive)
        short = alive + n - most
        if short > 0:
            hx, hy = game.hero.x, game.hero.y
            w, h = game.view_w / 2 + 40, game.view_h / 2 + 60
            far = sorted((z for z in game.zombies
                          if z.alive and getattr(z, "kind", "") in ("walker", "imp", "crawler")
                          and not getattr(z, "elite", False) and (abs(z.x - hx) > w or abs(z.y - hy) > h)),
                         key=lambda z: -hypot(z.x - hx, z.y - hy))[:short]
            gone = {id(z) for z in far}
            game.zombies[:] = [z for z in game.zombies if id(z) not in gone]
            n -= short - len(far)
        return max(0, n)

    def start(self, game, name, angle):
        most = game.spawner.hard_limit
        t = game.clock
        spawner = game.spawner

        def send(kind, a, spread, farther=0.0):
            x, y = spawner.spot(game, a, spread)
            return spawner.make(game, x + cos(a) * farther, y + sin(a) * farther, kind=kind)

        count = 0
        if name == "rush":
            count = self.room(game, min(22, 9 + int(t / 40)), most)
            for i in range(count):
                send("runner" if i % 4 == 0 else "walker", angle, 0.35, random.uniform(0, 70))
        elif name == "dogs":
            count = self.room(game, min(11, 6 + int(t / 90)), most)
            for _ in range(count):
                send("dog", angle, 0.22, random.uniform(0, 110))
        elif name == "ring":
            count = self.room(game, min(26, 17 + int(t / 60)), most)
            hx, hy = game.hero.x, game.hero.y
            rx, ry = game.view_w * 0.54, game.view_h * 0.56
            for i in range(count):
                a = angle + RING_GAP / 2 + (2 * pi - RING_GAP) * (i + 0.5) / count
                spawner.make(game, hx + cos(a) * rx, hy + sin(a) * ry, kind="walker")
        elif name == "bombers":
            count = self.room(game, 5, most)
            for i in range(count):
                send("bomber", angle, 0.03, i * 62.0)
        elif name == "escort":
            count = self.room(game, 9, most)
            if count:
                game.specials.make_elite(game, send("brute", angle, 0.05, 30.0))
                for i in range(count - 1):
                    send("armored" if i < 2 else "walker", angle, 0.28, random.uniform(0, 60))
        elif name == "snipers":
            count = self.room(game, 8, most)
            for i in range(count):
                if i < 4:                                    # 넓게 벌려 선다
                    send("spitter", angle + (i - 1.5) * 0.3, 0.04)
                else:
                    send("walker", angle, 0.25)
        elif name == "rest":
            self.rest = REST_TIME
        self.done.append((name, count))
        if name != "rest":
            game.edge_warn = [angle, 0.0]
            game.sounds.play("ai_infected_scream", 0.8)

    def draw(self, game):
        """화면 위 가운데의 짧은 예고 (좌표는 640x360, 아래가 +y)."""
        if self.banner is None:
            return
        name, angle, at = self.banner
        title, colour = TITLE[name]
        left = at - game.clock
        if left > 0 and name != "rest":
            title = f"{title}  {ceil(left)}"
        y = 132 if game.news is not None else 92
        arrow = name != "rest"
        w = px.width(title, True) * 2 + (34 if arrow else 0) + 20
        l = 320 - w // 2
        px.rect(l, y - 4, l + w, y + 28, (18, 12, 10))
        px.rect(l + 2, y - 2, l + w - 2, y + 26, (46, 30, 24))
        px.text(l + 10, y, title, colour, bold=True, scale=2)
        if arrow:                                            # 오는 쪽 (포위는 틈 쪽)
            nudge = 2 * sin(game.clock * 10)
            map_events.arrow(l + w - 22 + cos(angle) * nudge, y + 12 - sin(angle) * nudge, -angle, colour)
