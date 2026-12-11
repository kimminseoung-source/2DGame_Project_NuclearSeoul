"""뱀서 모드 점검 (2026-12-10): 시작 -> 자동 사격으로 처치·레벨업 -> 무리 -> 보스 -> 탈출 성공 -> 다시 -> 사망.
    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_horde.py [--play]
--play: 무적 없이 단순한 봇(가까운 놈에게서 멀어지기)이 한 판을 끝까지 해 보고 시간표를 찍는다."""
import os
import random
import sys
import time
from math import atan2, cos, hypot, pi, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
os.environ["BUSAN_AREA"] = "field"
import tempfile
os.environ["BUSAN_RECORD"] = os.path.join(tempfile.gettempdir(), "busan_check_record.json")   # 진짜 기록은 안 건드림
import pico2d
import sdl2
from settings import HEIGHT, WIDTH

pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
import growth
growth.ON = True
import zombie_spawn
zombie_spawn.ON = True
import horde
horde.activate()
import pixel_ui as px
import screens
import ui
from sdl2 import sdlimage

random.seed(int(os.environ.get("SEED", "5")))
ui.enable_blending()
g = horde.HordeGame()
app = screens.App(g, skip_title=False)
keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
SHOTS = ROOT / "tools" / "checks" / "shots"
SHOTS.mkdir(exist_ok=True)


def frames(n, draw_every=1, bot=False):
    for i in range(n):
        if g.growth.paused:
            g.growth.skip_intro()
            if g.growth.choice is not None and g.growth.freeze <= 0:
                g.growth.pick(g, choose())
        if bot and i % 6 == 0:
            walk()
        app.update(1 / 60, keys)
        if i % draw_every == 0:
            pico2d.clear_canvas()
            app.draw()
    pico2d.clear_canvas()
    app.draw()
    pico2d.update_canvas()


def choose():
    hand = g.growth.choice
    order = ("medkit",) if g.hero.hp < 55 else ()
    order += ("power", "hands", "split", "grenade", "rapid", "ap", "bigmag", "legs", "magnet")
    for want in order:
        if want in hand:
            return hand.index(want)
    return 0


def walk():
    """가까운 놈들에게서 멀어지되 옆으로 돈다."""
    for code in (sdl2.SDL_SCANCODE_W, sdl2.SDL_SCANCODE_A, sdl2.SDL_SCANCODE_S, sdl2.SDL_SCANCODE_D):
        keys[code] = 0
    vx = vy = 0.0
    for z in g.zombies:
        if not z.alive:
            continue
        dx, dy = g.hero.x - z.x, g.hero.y - z.y
        d = hypot(dx, dy)
        if d < 170:
            w = (170 - d) / 170 / (d or 1)
            vx += dx * w
            vy += dy * w
    fx = fy = 0.0                              # 막는 것은 미리 비켜 간다
    for t in g.field.near(g.hero.x, g.hero.y, 80, 60):
        if t.radius is None or t.kind == "crate":
            continue
        dx, dy = g.hero.x - t.x, g.hero.y - t.y
        d = hypot(dx / 1.6, dy) or 1
        if d < 55:
            fx += dx / (hypot(dx, dy) or 1) * (55 - d) / 55
            fy += dy / (hypot(dx, dy) or 1) * (55 - d) / 55
    vx, vy = vx + fx, vy + fy
    if hypot(vx, vy) < 0.05:
        near = min(g.growth.crystals, key=lambda c: hypot(c.x - g.hero.x, c.y - g.hero.y), default=None)
        if near is None:
            return
        vx, vy = near.x - g.hero.x, near.y - g.hero.y
    else:
        a = atan2(vy, vx) + 0.8
        vx, vy = cos(a), sin(a)
    n = hypot(vx, vy) or 1
    if vx / n > 0.38:
        keys[sdl2.SDL_SCANCODE_D] = 1
    elif vx / n < -0.38:
        keys[sdl2.SDL_SCANCODE_A] = 1
    if vy / n > 0.38:
        keys[sdl2.SDL_SCANCODE_W] = 1
    elif vy / n < -0.38:
        keys[sdl2.SDL_SCANCODE_S] = 1


def save(name):
    from pico2d import pico2d as p2
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    pico2d.clear_canvas()
    app.draw()
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, s.contents.pixels, s.contents.pitch)
    sdlimage.IMG_SavePNG(s, str(SHOTS / f"horde_{name}.png").encode("utf-8"))
    sdl2.SDL_FreeSurface(s)


def click(label, boards):
    l, t, r, b = dict(boards)[label]
    app.mouse_down((l + r) / 2 * px.K, (t + b) / 2 * px.K)


frames(5)
save("title")
click("조작법", app.title_boards())
frames(3)
save("help")
app.key(sdl2.SDLK_ESCAPE, keys)
click("시작", app.title_boards())
frames(200)
assert app.state == "play", app.state

if "--play" in sys.argv:                       # 봇이 무적 없이 한 판
    marks = [20, 60, 120, 180, 300, 420, 540, 600, 620, 660]
    start = time.perf_counter()
    while not (g.hero.dead or g.left) and g.clock < 780:
        frames(60, draw_every=60, bot=True)
        if marks and g.clock >= marks[0]:
            alive = sum(z.alive for z in g.zombies)
            print(f"{g.clock:6.0f}s hp {g.hero.hp:5.1f} kills {g.kills:4d} level {g.growth.level + 1:2d} alive {alive}",
                  flush=True)
            save(f"bot_{marks.pop(0)}")
    boss = g.spawner.boss
    print(f"end {g.clock:.0f}s won={g.left} dead={bool(g.hero.dead)} kills={g.kills} level={g.growth.level + 1} "
          f"boss={'-' if boss is None else f'{max(0, boss.health / boss.full_health):.0%}'} "
          f"real {time.perf_counter() - start:.0f}s")
    from collections import Counter
    lost = Counter()
    for _, halves, cause in g.hits_taken:
        lost[cause] += halves
    print("lost half hearts:", dict(lost.most_common()))
    sys.exit(0)

# 1) 가만히 있어도 총이 알아서 쏘고, 처치 -> 결정 -> 레벨업
g.dev.god = True
frames(60 * 15, draw_every=4)
assert g.kills >= 5 and g.shots_fired >= 10, (g.kills, g.shots_fired)
save("early")
frames(60 * 45, draw_every=10, bot=True)
assert g.growth.level >= 1, ("no level up in a minute", g.growth.xp, g.kills)
print(f"60 s: kills {g.kills} level {g.growth.level + 1}")
# 라이플 하나: Q·Tab이 아무것도 안 바꾼다
weapon = g.hero.weapon
g.key_down(sdl2.SDLK_q, keys)
g.key_down(sdl2.SDLK_TAB, keys)
assert g.hero.weapon is weapon and not g.bag_open
# 2) 종류가 나온다 + 많을 때 속도
g.clock = 200.0
g.spawner.wave_at = 200.5
kinds = set()                                   # 25초 동안 한 번이라도 나온 종류
for _ in range(25):
    frames(60, draw_every=10, bot=True)
    kinds |= {getattr(z, "kind", "?") for z in g.zombies}
alive = sum(z.alive for z in g.zombies)
t0 = time.perf_counter()
frames(240)
fps = 240 / (time.perf_counter() - t0)
save("mid")
print(f"mid: alive {alive} kinds {sorted(kinds)} fps {fps:.0f} (hidden, no vsync)")
assert {"runner", "walker"} <= kinds, kinds
# 3) 많이 몰렸을 때 속도
g.clock = 560.0
for _ in range(60):
    g.spawner.make(g, *g.spawner.spot(g))
frames(90, draw_every=1)
alive = sum(z.alive for z in g.zombies)
t0 = time.perf_counter()
frames(240)
fps = 240 / (time.perf_counter() - t0)
save("crowd")
print(f"crowd: alive {alive} fps {fps:.0f}")
# 4) 보스 -> 쓰러뜨리면 탈출 성공
g.clock = horde.BOSS_AT
frames(180, bot=True)
boss = g.spawner.boss
assert boss is not None and boss.alive, "no boss"
save("boss")
boss.health = 0.001
g.zombies = [boss]                             # 앞을 막는 놈 없이
g.spawner.boss_call = g.spawner.next_in = 999
boss.x, boss.y = g.hero.x + 120, g.hero.y
for _ in range(60 * 20):
    frames(1)
    if not boss.alive:
        break
assert not boss.alive, "the gun never finished the boss"
frames(150)
save("rescue")                                 # 헬기가 내려오는 중
frames(60 * 8)                                 # 보스가 느리게 터진 뒤에 결과
assert g.left and app.result_shown is not None and app.won, "no victory screen"
frames(90)
save("win")
click("다시", app.result_boards())
frames(60)
assert app.result_shown is None and not g.left and g.clock < 2
print("boss -> win -> restart")
# 5) 아무것도 안 하면 죽고 결과가 나온다
g.dev.god = False
g.growth.need = lambda: 10 ** 9                # 카드 운에 흔들리지 않게: 강화 없이
for _ in range(360):
    frames(60, draw_every=60)
    if g.hero.dead:
        break
assert g.hero.dead, "standing still for 6 min never died"
print(f"standing still: died at {g.death_time:.0f}s")
frames(240)
assert app.result_shown is not None and not app.won
save("death")
print("check_horde: OK")
