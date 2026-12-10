"""한 판 전체 점검 (2026-12-10): 시작 -> 플레이 -> R 장전 -> 패배 결과 -> 다시 -> 역에서 60초 -> 탈출 결과 -> 다시.
    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_full_run.py"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2
from settings import HEIGHT, WIDTH

pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
import growth
growth.ON = True
import zombie_spawn
zombie_spawn.ON = True
import area
import pixel_ui as px
import screens
import ui
from pistol_hero import RedJacketGame
from sdl2 import sdlimage

ui.enable_blending()
g = RedJacketGame()
app = screens.App(g, skip_title=False)
keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()


def frames(n):
    for _ in range(n):
        if g.growth.paused:
            g.growth.skip_intro()
            g.growth.pick(g, 0)
        app.update(1 / 60, keys)
        pico2d.clear_canvas()
        app.draw()
    pico2d.update_canvas()


def save(name):
    from pico2d import pico2d as p2
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, s.contents.pixels, s.contents.pitch)
    shots = ROOT / "tools" / "checks" / "shots"
    shots.mkdir(exist_ok=True)
    sdlimage.IMG_SavePNG(s, str(shots / f"full_run_{name}.png").encode("utf-8"))
    sdl2.SDL_FreeSurface(s)


def click(label, boards):
    l, t, r, b = dict(boards)[label]
    app.mouse_down((l + r) / 2 * px.K, (t + b) / 2 * px.K)


def press(key):
    if not app.key(key, keys):
        g.key_down(key, keys)


# 시작 화면 -> 게임
frames(5)
save("title")
click("조작법", app.title_boards())
frames(3)
assert app.help
save("help")
press(sdl2.SDLK_ESCAPE)
assert not app.help and app.state == "title"
click("시작", app.title_boards())
frames(200)
assert app.state == "play", app.state

# R은 장전이지 처음부터가 아니다
g.dev.god = True
frames(180)
g.kills, g.ammo = 7, 1
clock = g.clock
press(sdl2.SDLK_r)
assert g.clock == clock and g.kills == 7, ("R reset the run", g.clock, g.kills)
assert g.growth.reload is not None, "R did not reload"
frames(200)
assert g.ammo == g.growth.mag(), ("not full after reload", g.ammo)
print("R reloads, run kept")
save("play")
press(sdl2.SDLK_ESCAPE)
frames(3)
save("pause")
click("조작법", app.pause_boards())
assert app.help and not app.world_runs()
press(sdl2.SDLK_ESCAPE)
press(sdl2.SDLK_ESCAPE)
assert not app.paused

# 패배 -> 결과 -> 다시
g.dev.god = False
g.hero.dead, g.death_time, g.death_cause = 0.001, g.clock, "피폭체에게 당했다"
frames(240)
assert app.result_shown is not None and not app.won
save("death")
press(sdl2.SDLK_r)
frames(60)
assert app.result_shown is None and not g.hero.dead and g.clock < 2, "restart after death"
print("death -> result -> restart")

# 역에서 F -> 60초 -> 탈출 결과 -> 다시 / 처음으로
for again in ("다시", "처음으로"):
    g.dev.god = True
    l, b, r, t = area.EXIT
    g.hero.x, g.hero.y = (l + r) / 2, (b + t) / 2
    press(sdl2.SDLK_f)
    assert g.defense is not None, "defense did not start"
    frames(int(63 * 60))
    assert g.left, "train did not come"
    assert app.result_shown is not None and app.won, "no victory screen"
    assert app.result_shown[0][0] == "함께 탄 사람"
    frames(90)
    save("win")
    click(again, app.result_boards())
    frames(60)
    assert app.result_shown is None and not g.left, again
    assert app.state == ("play" if again == "다시" else "title"), app.state
    print(f"win -> result -> {again}")

# 좀비가 많을 때 속도
app.state = "play"
app.new_run()
g.dev.god = True
frames(60 * 90)
alive = sum(z.alive for z in g.zombies)
t0 = time.perf_counter()
frames(300)
fps = 300 / (time.perf_counter() - t0)
click_quit = screens.App(g, skip_title=True)
click_quit.paused = True
l, t, r, b = dict(click_quit.pause_boards())["게임 끄기"]
click_quit.mouse_down((l + r) / 2 * px.K, (t + b) / 2 * px.K)
assert click_quit.quit
# 밤 화면 (눈으로 볼 캡처)
import daylight
g.daylight.hour = 23.0
frames(30)
save("night")
print(f"90 s: zombies {alive}, fps {fps:.0f} (hidden, no vsync)")
print("check_full_run: OK")
