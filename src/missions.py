"""판 중간의 작은 임무 (2026-12-12 사용자 "게임 사이사이에 뭔가 미션 주는 것도 나쁘지 않아").
60~100초마다 하나, 한 번에 하나. 성공하면 크게 알리고 보상, 실패하면 조용히 사라진다. 보스전에는 없다.
화면은 흔들지 않는다(사용자 멀미).

    elite    표시된 엘리트를 시간 안에 쓰러뜨리기
    supply   흩어진 물자 3개 줍기
    hold     표시된 원 안에서 20초 버티기 (나가도 쌓인 시간은 남는다)
    kills    40초 안에 좀비 N마리 (N은 지금 처치 속도에 맞춘다)
    rescue   살려 달라는 사람 구하기 (map_events의 구조를 그대로 쓴다)
"""
import random
from math import ceil, cos, hypot, pi, sin

import pico2d

import map_events
import pixel_ui as px
import ui
import waves
from settings import DOT, ROOT

FIRST = 68.0                  # s: 첫 임무
EVERY = (60.0, 100.0)         # s: 임무가 시작된 때부터 다음 임무까지
BREATHE = 18.0                # s: 끝난 뒤 적어도 이만큼은 쉰다
LAST_START = 540.0            # s: 이 뒤로는 안 준다 (곧 보스)
# 이름 -> (제목, 제한 시간 s)
KINDS = {"elite": ("표시된 엘리트 처치", 45.0), "supply": ("흩어진 물자 회수", 60.0),
         "hold": ("원 안에서 버티기", 65.0), "kills": ("좀비 소탕", 40.0), "rescue": ("생존자 구조", 60.0)}
SUPPLIES = 3
SUPPLY_FAR = (330.0, 620.0)
GRAB_R = 34.0
HOLD_FAR = (280.0, 420.0)
HOLD_R = 120.0
HOLD_NEED = 20.0
KILLS_RANGE = (40, 230)
KILLS_PUSH = 1.12             # 지금 속도보다 이만큼 더 잡아야 한다
REWARD_TEXT = {"card": "강화 카드 1장", "xp": "경험치 대량", "heal": "체력 회복"}
REWARD_XP = 0.7               # 다음 레벨까지 필요한 경험치의 몫
REWARD_HEAL = 30.0
HURT_ENOUGH = 55.0            # 체력이 이보다 낮으면 보상이 회복
COLOUR = (120, 214, 255)      # 보급(금색)·구조(초록)와 다른 하늘색
DONE_SHOW = 1.6               # s: 완료 표시가 칸에 남는 시간
PANEL = (205, 43, 434, 73)    # 640x360 글자 좌표: 시계 바로 아래


class Mission:
    def __init__(self, kind, reward):
        self.kind, self.reward = kind, reward
        self.title, self.left = KINDS[kind]
        self.have, self.need = 0.0, 1
        self.spots = []               # supply: 남은 물자 / hold: 원의 자리
        self.target = None            # elite: 좀비 / rescue: 구할 사람
        self.base = 0                 # kills: 시작 때 처치 수, rescue: 시작 때 구조 수


class Missions:
    def __init__(self):
        self.active = None
        self.next_at = FIRST
        self.deck = []
        self.done = 0
        self.failed = 0
        self.given = 0                # 이번 판에 준 임무 수
        self.flash = None             # 방금 끝낸 임무 [제목, 지난 시간]
        self.kill_log = []            # (때, 누적 처치): 지금 처치 속도
        self.box = None

    @property
    def showing(self):
        """위 칸이 떠 있는가 (다른 글자들이 아래로 비킨다)."""
        return self.active is not None or self.flash is not None

    # ---- 진행 ----
    def update(self, game, dt):
        if self.flash is not None:
            self.flash[1] += dt
            if self.flash[1] > DONE_SHOW:
                self.flash = None
        if not self.kill_log or game.clock - self.kill_log[-1][0] >= 1.0:
            self.kill_log.append((game.clock, game.kills))
            del self.kill_log[:-31]
        if game.spawner.boss is not None or game.hero.dead or game.won_in is not None:
            self.active = self.flash = None
            return
        m = self.active
        if m is None:
            if self.ready(game):
                self.start(game, self.draw_kind(game))
            return
        m.left -= dt
        result = getattr(self, f"run_{m.kind}")(game, m, dt)
        if result is None and m.left <= 0:
            result = False
        if result is True:
            self.succeed(game, m)
        elif result is False:
            self.fail(game, m)

    def ready(self, game):
        """다른 알림·웨이브 예고와 겹치지 않는 때인가."""
        t = game.clock
        if t < self.next_at or t > LAST_START or game.news is not None:
            return False
        show = game.spawner.show
        if show.banner is not None:
            return False
        return show.next >= len(waves.TABLE) or waves.TABLE[show.next][0] - t > waves.WARN + 4

    def draw_kind(self, game):
        """다섯 가지를 섞어 한 번씩. 이미 구조를 기다리는 사람이 있으면 구조는 뒤로."""
        if not self.deck:
            self.deck = list(KINDS)
            random.shuffle(self.deck)
        for i, kind in enumerate(self.deck):
            if kind != "rescue" or game.events.saved is None:
                return self.deck.pop(i)
        return "kills"

    def spot(self, game, near, far, room=40):
        """주인공에게서 near~far 떨어진 빈 자리."""
        hero = game.hero
        x, y = hero.x + near, hero.y
        for _ in range(40):
            a, d = random.uniform(-pi, pi), random.uniform(near, far)
            x, y = hero.x + cos(a) * d, hero.y + sin(a) * d * 0.75
            if game.field.free(x, y, room):
                break
        return x, y

    def start(self, game, kind):
        reward = "heal" if game.hero.hp < HURT_ENOUGH else ("card", "xp")[self.given % 2]
        m = Mission(kind, reward)
        if kind == "elite":
            heavy = "brute" if game.clock >= 150 else "walker"
            z = game.spawner.make(game, *game.spawner.spot(game), kind=heavy)
            game.specials.make_elite(game, z)
            z.marked = True
            m.target = z
        elif kind == "supply":
            m.need = SUPPLIES
            turn = random.uniform(-pi, pi)
            for i in range(SUPPLIES):                       # 세 방향으로 흩는다
                a = turn + i * 2 * pi / SUPPLIES
                x = y = 0.0
                for _ in range(30):
                    b, d = a + random.uniform(-0.5, 0.5), random.uniform(*SUPPLY_FAR)
                    x, y = game.hero.x + cos(b) * d, game.hero.y + sin(b) * d * 0.75
                    if game.field.free(x, y, 30):
                        break
                m.spots.append((x, y))
        elif kind == "hold":
            m.need = HOLD_NEED
            m.spots = [self.spot(game, *HOLD_FAR, room=60)]
        elif kind == "kills":
            then, count = self.kill_log[0] if self.kill_log else (0.0, 0)
            rate = (game.kills - count) / max(5.0, game.clock - then)
            m.need = max(KILLS_RANGE[0], min(KILLS_RANGE[1], int(rate * m.left * KILLS_PUSH / 5) * 5))
            m.base = game.kills
        else:
            events = game.events
            events.saved = map_events.Waiting(*self.spot(game, 480.0, 700.0, room=60))
            m.target = events.saved
            m.base = events.rescued
        self.active, self.flash = m, None
        self.given += 1
        self.next_at = game.clock + random.uniform(*EVERY)
        title = m.title if kind != "kills" else f"좀비 {m.need}마리 소탕"
        game.big_news(f"임무: {title}", f"{m.left:.0f}초 안에 · 보상 {REWARD_TEXT[reward]}")
        game.news[2] = 1.0                                   # 2.5초만
        game.sounds.play("alert", 0.6)

    def run_elite(self, game, m, dt):
        if not m.target.alive:
            return True
        return None if m.target in game.zombies else False

    def run_supply(self, game, m, dt):
        hero = game.hero
        for spot in list(m.spots):
            if hypot(hero.x - spot[0], hero.y - spot[1]) < GRAB_R:
                m.spots.remove(spot)
                m.have += 1
                game.sounds.play("pickup", 1.0)
                game.juice.rings.append([spot[0], spot[1] + 10, 0.0, 60, COLOUR, 0.35])
                game.juice.burst(spot[0], spot[1] + 14, 18, (COLOUR, (255, 255, 255)), 180, 1.1)
        return True if m.have >= m.need else None

    def run_hold(self, game, m, dt):
        if self.inside(game, m):
            before = int(m.have / 5)
            m.have += dt
            if int(m.have / 5) > before and m.have < m.need:
                game.sounds.play("pickup", 0.5)
        return True if m.have >= m.need else None

    def inside(self, game, m):
        x, y = m.spots[0]
        return hypot(game.hero.x - x, (game.hero.y - y) / 0.6) < HOLD_R

    def run_kills(self, game, m, dt):
        m.have = min(m.need, game.kills - m.base)
        return True if m.have >= m.need else None

    def run_rescue(self, game, m, dt):
        if game.events.rescued > m.base:
            return True
        if game.events.saved is not m.target:
            return False
        m.have = min(1.0, m.target.held / map_events.SAVE_NEED)
        return None

    def fail(self, game, m):
        """조용히 치운다."""
        self.failed += 1
        if m.kind == "rescue" and game.events.saved is m.target and m.target.state == "wait":
            game.events.saved = None
        self.active = None
        self.next_at = max(self.next_at, game.clock + BREATHE)

    def succeed(self, game, m):
        self.done += 1
        self.active = None
        self.flash = [m.title, 0.0]
        self.next_at = max(self.next_at, game.clock + BREATHE)
        got = self.reward(game, m.reward)
        hero = game.hero
        game.sounds.play("combo_big", 1.0)
        game.sounds.play("evolve", 0.9)
        for radius, life in ((190, 0.65), (120, 0.45), (60, 0.3)):
            game.juice.rings.append([hero.x, hero.y + 20, 0.0, radius, COLOUR, life])
        game.juice.burst(hero.x, hero.y + 36, 52, ((255, 214, 90), (255, 255, 255), COLOUR), 300, 1.7)
        game.juice.white, game.juice.white_colour = 0.3, (190, 232, 255)
        game.card_wave()
        game.big_news("임무 완료!", got)

    def reward(self, game, what):
        grow = game.growth
        if what == "heal" or grow is None:
            return game.heal(REWARD_HEAL)
        if what == "card":
            grow.xp += grow.need()                            # 바로 레벨업 -> 카드 고르기
            return "강화 카드 1장!"
        grow.xp += grow.need() * REWARD_XP
        return "경험치 대량 획득!"

    # ---- 그리기 (world) ----
    def draw_ground(self, game, cx, cy):
        m = self.active
        if m is None:
            return
        now = pico2d.get_time()
        if m.kind == "hold":
            x, y = m.spots[0][0] - cx, m.spots[0][1] - cy
            inside = self.inside(game, m)
            for w, h in ((1.0, 0.35), (0.82, 0.62), (0.55, 0.86)):
                pico2d.draw_rectangle(x - HOLD_R * w, y - HOLD_R * 0.6 * h, x + HOLD_R * w, y + HOLD_R * 0.6 * h,
                                      *COLOUR, 38 if inside else 20, filled=True)
            oval(x, y, HOLD_R, COLOUR, 150, 44)
            oval(x, y, HOLD_R, (255, 255, 255), 255, 44, int(44 * min(1.0, m.have / m.need)), 4.0)
        elif m.kind == "supply":
            for x, y in m.spots:
                map_events.ring(x - cx, y - cy, 24 + 4 * sin(now * 6), COLOUR, 210)

    def draw_air(self, game, cx, cy):
        m = self.active
        if m is None:
            return
        now = pico2d.get_time()
        if m.kind == "supply":
            if self.box is None:
                self.box = pico2d.load_image(str(ROOT / "assets/kenney/field/prop_box_pair.png"))
            w, h = self.box.w / DOT * 0.8, self.box.h / DOT * 0.8
            for x, y in m.spots:
                x, y = x - cx, y - cy
                for half, a in ((9, 38), (3, 90)):
                    pico2d.draw_rectangle(x - half, y + 12, x + half, y + 130, *COLOUR, a, filled=True)
                self.box.draw(x, y + h / 2 - 6 + 3 * abs(sin(now * 4)), w, h)
        elif m.kind == "hold":
            x, y = m.spots[0][0] - cx, m.spots[0][1] - cy
            for half, a in ((8, 30), (3, 70)):
                pico2d.draw_rectangle(x - half, y, x + half, y + 120, *COLOUR, a, filled=True)

    # ---- 그리기 (화면: 640x360 글자 좌표) ----
    def marks(self, game):
        """화면 밖 목표의 화살표 [(x, y, 이름, 색)]: map_events가 보급 화살표와 겹치지 않게 놓는다.
        구조 임무는 원래의 '구조' 화살표를 쓴다."""
        m = self.active
        if m is None:
            return []
        if m.kind == "elite" and m.target.alive:
            return [(m.target.x, m.target.y, "임무", COLOUR)]
        if m.kind == "supply" and m.spots:
            near = min(m.spots, key=lambda s: hypot(s[0] - game.hero.x, s[1] - game.hero.y))
            return [(near[0], near[1], "물자", COLOUR)]
        if m.kind == "hold":
            return [(m.spots[0][0], m.spots[0][1], "임무", COLOUR)]
        return []

    def draw_screen(self, game):
        """표시된 엘리트의 머리 위 화살표."""
        m = self.active
        if m is None or m.kind != "elite" or not m.target.alive:
            return
        z = m.target
        sx, sy = game.on_screen(z.x, z.y + 62 * z.scale)
        if 12 < sx < 628 and 80 < sy < 340:
            bob = round(3 * sin(game.clock * 8))
            map_events.arrow(sx, sy - 6 + bob, pi / 2, COLOUR)
            px.text(sx, sy - 28 + bob, "목표", COLOUR, bold=True, anchor="m")

    def draw_hud(self, game):
        """시계 아래의 작은 칸: 제목, 남은 시간, 진행."""
        if not self.showing:
            return
        l, t, r, b = PANEL
        m = self.active
        if m is None:
            title, age = self.flash
            ui.panel(l, t, r, b, hot=True)
            px.text(320, t + 3, "임무 완료!", (255, 214, 90), bold=True, anchor="m")
            px.text(320, t + 16, title, (236, 228, 206), anchor="m")
            return
        ui.panel(l, t, r, b)
        px.rect(l + 4, t + 5, l + 6, t + 13, COLOUR)
        title = m.title if m.kind != "kills" else f"좀비 {m.need}마리 소탕"
        px.text(l + 11, t + 3, title, COLOUR, bold=True)
        late = m.left < 10 and int(m.left * 4) % 2 == 0
        px.text(r - 6, t + 3, f"{max(0, ceil(m.left))}초", (255, 120, 96) if late else (236, 228, 206),
                bold=True, anchor="r")
        if m.kind == "supply":
            label = f"{int(m.have)}/{m.need}"
        elif m.kind == "hold":
            label = f"{int(m.have)}/{int(m.need)}초"
        elif m.kind == "kills":
            label = f"{int(m.have)}/{m.need}"
        elif m.kind == "rescue":
            label = "곁에 서기"
        else:
            label = "쓰러뜨려라"
        px.text(l + 8, t + 16, label, (236, 228, 206))
        if m.kind == "elite":
            share = 1 - max(0.0, m.target.health / m.target.full_health)
        else:
            share = min(1.0, m.have / m.need)
        game.top_bar(l + 62, t + 19, r - l - 62, 4, share, COLOUR)


def oval(x, y, r, colour, alpha, count, upto=None, size=2.5):
    """바닥의 점선 타원 (upto: 앞에서부터 몇 점)."""
    for i in range(count if upto is None else upto):
        a = pi / 2 - i / count * 2 * pi
        qx, qy = x + cos(a) * r, y + sin(a) * r * 0.6
        pico2d.draw_rectangle(qx - size, qy - size * 0.6, qx + size, qy + size * 0.6, *colour, alpha, filled=True)
