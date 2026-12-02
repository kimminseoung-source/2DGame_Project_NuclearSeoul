"""재 날림·불빛 깜빡임·죽음 슬로모션·시작 화면 배경 점검 (2026-12-02, 3차 발표 손맛).
Hidden window, numbers only; one capture: tools/checks/shots/mood_fx_night.png (read by a subagent).
    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_mood_fx.py"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2
from settings import HEIGHT, WIDTH

SHOTS = ROOT / "tools" / "checks" / "shots"


def save(name):
    import ctypes  # noqa: F401
    from pico2d import pico2d as p2
    from sdl2 import sdlimage
    surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, surf.contents.pixels, surf.contents.pitch)
    SHOTS.mkdir(exist_ok=True)
    sdlimage.IMG_SavePNG(surf, str(SHOTS / f"{name}.png").encode("utf-8"))
    sdl2.SDL_FreeSurface(surf)


def main():
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import mood_fx
    import play
    import screens
    import ui
    ui.enable_blending()
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    g = play.Game()
    g.dev.no_spawn = True
    g.daylight.hour = 22.0
    for _ in range(10):
        g.update(1 / 60, keys)

    # 1. ash count + moves, flicker happens
    mood_fx.tick(0.0)
    n = len(mood_fx._ash)
    assert 40 <= n <= 70, n
    y0 = [a[1] for a in mood_fx._ash]
    flicks = 0
    for _ in range(600):                               # 10 s
        mood_fx.tick(1 / 60)
        flicks += mood_fx.flicker_amount() > 0.5
    moved = sum(abs(a[1] - b) > 1 for a, b in zip(mood_fx._ash, y0))
    assert moved >= n * 0.8, moved
    assert flicks > 0
    print("ash", n, "moved", moved, "flicker frames (10 s)", flicks)

    # 2. frame time: draw with ash vs without (ash removed)
    def time_draw(frames=120):
        t0 = time.perf_counter()
        for _ in range(frames):
            pico2d.clear_canvas()
            g.draw()
        return (time.perf_counter() - t0) * 1000 / frames
    time_draw(20)
    with_ash = min(time_draw() for _ in range(3))
    saved = list(mood_fx._ash)
    mood_fx._ash[:] = [saved[0]]                       # tick() refills only when empty
    without = min(time_draw() for _ in range(3))
    mood_fx._ash[:] = saved
    extra = with_ash - without
    print(f"draw ms with ash {with_ash:.2f} without {without:.2f} extra {extra:.3f}")
    assert extra <= 1.0, extra
    pico2d.clear_canvas(); g.draw(); save("mood_fx_night")

    # 3. death slow motion
    app = screens.App(g, skip_title=True)
    g.hero.dead = 0.001
    dt = 1 / 60
    real, world0 = 0.0, g.hero.dead
    while real < screens.DEATH_SLOW_TIME - 1e-6:
        app.update(dt, keys)
        real += dt
    slow_world = g.hero.dead - world0
    w1 = g.hero.dead
    for _ in range(30):
        app.update(dt, keys)
    normal_world = g.hero.dead - w1
    while app.result_shown is None and real < 5:
        app.update(dt, keys)
        real += dt
    print(f"slow: real 0.50 s -> world {slow_world:.3f} s; next 0.50 s -> world {normal_world:.3f} s; "
          f"result shown {app.result_shown is not None}")
    assert abs(slow_world - 0.5 * screens.DEATH_SLOW) < 0.03, slow_world
    assert abs(normal_world - 0.5) < 0.03, normal_world
    assert app.result_shown is not None

    # 4. title background: missing, then present
    screens._title_bg.clear()
    real_path = screens.TITLE_BG
    screens.TITLE_BG = str(ROOT / "no_such_title_bg.png")
    missing = screens.draw_title_bg()
    from PIL import Image
    tmp = SHOTS / "_tmp_title_bg.png"
    SHOTS.mkdir(exist_ok=True)
    Image.new("RGB", (640, 360), (40, 30, 30)).save(tmp)
    screens._title_bg.clear()
    screens.TITLE_BG = str(tmp)
    present = screens.draw_title_bg()
    screens._title_bg.clear()
    screens.TITLE_BG = real_path
    tmp.unlink()
    print("title bg: missing ->", missing, "present 640x360 -> scale", present)
    assert missing == 0 and present == 2
    pico2d.close_canvas()
    print("ok")


main()
