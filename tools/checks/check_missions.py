"""벌판의 임무와 장소 점검 (2026-12-12): 임무 다섯 가지 시작 -> 성공/실패, 보스전엔 없음, 결과 화면의 임무 수,
장소 여섯 곳·보상 상자·주유기, 구역 변형, 좀비 120 + 최대 화력의 속도. 화면은 shots/mis_*.png.
    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_missions.py
"""
import os
import random
import time
from math import hypot
from pathlib import Path

# check_horde 의 준비 부분(창·게임·frames)을 그대로 쓴다
_here = Path(__file__).resolve().parent
_setup = (_here / "check_horde.py").read_text(encoding="utf-8").split('frames(5)\nsave("title")')[0]
exec(compile(_setup, str(_here / "check_horde.py"), "exec"))

import landmarks
import missions
import zones

random.seed(11)
app.state = "play"


def shot(name):
    from pico2d import pico2d as p2
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    pico2d.clear_canvas()
    app.draw()
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, s.contents.pixels, s.contents.pitch)
    sdlimage.IMG_SavePNG(s, str(SHOTS / f"mis_{name}.png").encode("utf-8"))
    sdl2.SDL_FreeSurface(s)


def calm(clock=100.0):
    g.dev.god = True
    g.growth.need = lambda: 10 ** 9
    g.clock = clock
    g.news = None
    g.spawner.show.next = 99
    g.spawner.show.banner = g.spawner.show.coming = None
    g.specials.elite_at = 10 ** 9
    g.specials.told |= {"bomber", "charger", "splitter", "armored"}
    g.events.drop_in = g.events.save_in = 10 ** 9


calm(30.0)
frames(60 * 6, draw_every=10, bot=True)
assert g.missions.active is None and g.missions.given == 0, "mission too early"


def stop():
    """봇이 누른 키를 뗀다."""
    for i in range(sdl2.SDL_NUM_SCANCODES):
        keys[i] = 0


def give(kind):
    g.missions.active = g.missions.flash = None
    g.news = None
    g.missions.start(g, kind)
    stop()
    frames(170)                                  # 시작 알림이 지나간 뒤
    return g.missions.active


for kind in missions.KINDS:
    calm()
    m = give(kind)
    assert m is not None and m.kind == kind, (kind, g.missions.active)
    shot(kind)
    done = g.missions.done
    if kind == "elite":
        g.damage(m.target, 10 ** 6, g.hero.x, g.hero.y)
    elif kind == "supply":
        for x, y in list(m.spots):
            g.hero.x, g.hero.y = x, y
            g.missions.update(g, 1 / 60)
    elif kind == "hold":
        g.hero.x, g.hero.y = m.spots[0]
        frames(120)
        assert m.have > 1.5, m.have
        shot("hold_inside")
        m.have = m.need - 0.1
        for _ in range(20):
            g.hero.x, g.hero.y = m.spots[0]
            frames(1)
    elif kind == "kills":
        assert missions.KILLS_RANGE[0] <= m.need <= missions.KILLS_RANGE[1]
        g.kills += m.need
    else:
        w = m.target
        for _ in range(240):
            g.hero.x, g.hero.y = w.x + 50, w.y
            frames(1)
            if g.missions.done > done:
                break
    frames(8)
    assert g.missions.done == done + 1 and g.missions.active is None, (kind, g.missions.done, g.missions.active)
    assert g.missions.flash is not None, "no done mark"
    assert kind == "kills" or g.news[0] == "임무 완료!", g.news
    frames(12)
    shot(f"{kind}_done")
    print(f"mission {kind}: done ({m.reward})")

# 화면 밖 목표 + 보급 화살표 + 웨이브 예고가 함께 있을 때
calm()
m = give("hold")
m.spots = [(g.hero.x + 900, g.hero.y + 520)]
import map_events
g.events.drop = map_events.Drop(g.hero.x + 800, g.hero.y + 560)
g.spawner.show.announce(g, "rush", g.clock + 3)
g.big_news("새 위험: 자폭 좀비", "깜빡이면 물러나라")
frames(30)
shot("crowded_hud")
g.events.drop = None
g.spawner.show.banner = g.spawner.show.coming = None

# 실패는 조용히
m = give("supply")
g.news = None
failed = g.missions.failed
m.left = 0.01
frames(3)
assert g.missions.failed == failed + 1 and g.missions.active is None and g.news is None
print("mission fail: quiet")

# 즉시 카드 보상: 레벨업이 된다
calm()
del g.growth.need
level = g.growth.level
g.growth.xp = 0.0
g.missions.reward(g, "card")
frames(90)
assert g.growth.level >= level + 1, "card reward did not level up"
print("reward card: level up")

# 때가 되면 스스로 시작, 60~100초 간격
calm(missions.FIRST - 1)
g.missions = missions.Missions()
frames(60 * 3, draw_every=10)
m = g.missions.active
assert m is not None, "no mission at FIRST"
assert 59 <= g.missions.next_at - g.clock <= 101, g.missions.next_at - g.clock
print(f"auto start: {m.kind} at {g.clock:.0f}s, next in {g.missions.next_at - g.clock:.0f}s")

# 장소 여섯 곳
field = g.field
found = {}
for i in range(-30, 30):
    for j in range(-30, 30):
        name = landmarks.pick(field.seed, i, j)
        if name is not None:
            found.setdefault(name, []).append((i, j))
total = sum(len(v) for v in found.values())
print(f"landmarks: {total}/3596 zones, kinds {sorted(found)}")
assert set(found) == set(landmarks.KINDS)
assert 0.07 < total / 3596 < 0.18
for seed in range(200):                          # 어느 판이든 시작 둘레에 세 곳
    assert sum(landmarks.pick(seed, *at) is not None for at in landmarks.NEAR) >= 3


def go(i, j, x=405, y=300):
    g.hero.x = field.origin[0] + i * zones.ZONE + zones.ROAD_W + x
    g.hero.y = field.origin[1] + j * zones.ZONE + zones.ROAD_W + y
    g.zombies = []
    g.spawner.next_in = g.spawner.near_in = 999
    g.missions = missions.Missions()
    g.missions.next_at = 10 ** 9
    g.news = None
    g.events.label = g.events.drop = g.events.saved = None
    g.events.zone = (i, j)


calm()
for name, where in found.items():
    i, j = min(where, key=lambda a: abs(a[0]) + abs(a[1]))
    mirror = zones.zone_style(field.seed, i, j)[1]
    go(i, j, 405, {"gas": 390, "collapse": 340, "playground": 380}.get(name, 270))
    frames(40)
    g.news = None
    g.events.label = [landmarks.KINDS[name][0], 0.4]
    shot(f"lm_{name}")
    assert field.zone_name(g.hero.x, g.hero.y)[2] == landmarks.KINDS[name][0]
    things = [t for t in field.near(g.hero.x, g.hero.y + 100, 520, 520) if field.zone_of(t.x, t.y) == (i, j)]
    caches = [t for t in things if t.kind == "cache"]
    assert len(caches) == 1, (name, "cache", len(caches))
    c = caches[0]
    before = g.events.caches
    g.hero.x, g.hero.y = c.x, c.y
    frames(3)
    assert c.gone and g.events.caches == before + 1, (name, "cache not opened")
    if name == "gas":
        pumps = [t for t in things if t.kind == "pump"]
        assert len(pumps) == 3, len(pumps)
        g.hero.x, g.hero.y = pumps[1].x, pumps[1].y - 220
        frames(30)
        g.shake = 0.0
        g.break_thing(pumps[1])
        assert all(t.gone for t in pumps), "pumps did not chain"
        assert g.shake == 0, ("pump shook the screen", g.shake)
        frames(6)
        shot("lm_gas_boom")
    print(f"landmark {name}: zone {(i, j)} mirror {mirror} things {len(things)} cache ok")

# 구역 변형: 종류마다 셋
seen = {}
for i in range(-12, 12):
    for j in range(-12, 12):
        if landmarks.pick(field.seed, i, j) is None and not (i in (-1, 0) and j in (-1, 0)):
            seen.setdefault((zones.zone_kind(field.seed, i, j), zones.zone_style(field.seed, i, j)[0]), (i, j))
assert len(seen) == 15, sorted(seen)
for (kind, variant), (i, j) in sorted(seen.items()):
    go(i, j, 405, 405)
    g.events.label = None
    frames(150, draw_every=3)
    g.events.label = None
    shot(f"zone_{kind}{variant}")
print("zone variants: 15")

# 속도: 줌 1.5, 좀비 120, 화력 최대
app.state = "play"
calm(560.0)
import growth
for k, c in growth.CARDS.items():
    if "needs" not in c and k != "medkit" and k in g.growth.taken:
        g.growth.taken[k] = c["max"]
g.growth.apply(g)
go(*found["collapse"][0], 405, 250)
g.spawner.next_in = g.spawner.near_in = 0.1
g.zoom = 1.5
for _ in range(130):
    g.spawner.make(g, *g.spawner.spot(g))
g.missions.start(g, "hold")
frames(120, bot=True)
while sum(z.alive for z in g.zombies) < 120:
    g.spawner.make(g, *g.spawner.spot(g))
alive = sum(z.alive for z in g.zombies)
t0 = time.perf_counter()
frames(300, bot=True)
fps = 300 / (time.perf_counter() - t0)
shot("fps")
print(f"fps: zoom {g.zoom} alive {alive} -> {sum(z.alive for z in g.zombies)} might {g.might()} fps {fps:.0f}")
if fps < 70:
    print("WARNING: fps below 70 (다른 게임 창이 켜져 있으면 낮게 나온다)")

# 보스전에는 임무가 없다 -> 결과 화면에 완료 수
g.missions.start(g, "kills")
g.missions.done = 3
g.clock = horde.BOSS_AT
frames(60)
assert g.spawner.boss is not None and g.missions.active is None
g.missions.next_at = 0
frames(60)
assert g.missions.active is None and g.missions.marks(g) == []
boss = g.spawner.boss
boss.health = 0.001
g.zombies = [boss]
g.spawner.boss_call = g.spawner.next_in = 999
boss.x, boss.y = g.hero.x + 120, g.hero.y
for _ in range(60 * 20):
    frames(1)
    if not boss.alive:
        break
frames(60 * 11)
assert app.result_shown is not None and ("완료한 임무", "3개") in app.result_shown, app.result_shown
frames(120)
shot("result")
print("boss: no mission, result shows count")
print("check_missions: OK")
