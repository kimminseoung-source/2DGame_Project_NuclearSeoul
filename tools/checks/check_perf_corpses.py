"""성능: 산 좀비 120마리 + 화면 안 시체 30개(핏자국 포함) + 탄피 50개, F8 켬 (2026-11-28 손맛 묶음 뒤).
숨긴 창 sync=False, 권총 이동 사격(check_perf_zombies와 같은 몰기). 600프레임, 업데이트+그리기 ms.
Fails only if it crashes; prints the numbers. `--quick`: 120 frames."""
import math
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2
from pico2d import pico2d as p2

FRAMES = 120 if "--quick" in sys.argv else 600
DT = 1 / 60


def main():
    create = p2.SDL_CreateWindow
    p2.SDL_CreateWindow = lambda t, x, y, w, h, f: create(t, x, y, w, h, (f | sdl2.SDL_WINDOW_HIDDEN) & ~sdl2.SDL_WINDOW_SHOWN)
    from settings import HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    ui.enable_blending()
    import growth
    growth.ON = True
    import infected
    import zombie_spawn
    from pistol_hero import Casing, RedJacketGame
    from slash_fx import BLOOD_INFECTED
    random.seed(7)
    g = RedJacketGame()
    g.dev.god = True; g.dev.perf = True
    g.spawner.update = lambda dt, game: None
    g.used.update(a for a, _ in g.TEACH)
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    h = g.hero

    def bodies():
        dead = [z for z in g.zombies if not z.alive]
        for _ in range(infected.CORPSE_MAX - len(dead)):      # keep 30 on screen, fresh
            z = infected.Zombie(g.zombie_look, h.x + random.uniform(-200, 200), h.y + random.uniform(-110, 110))
            z.kill(1, 0); z.timer = random.uniform(2, 10)
            g.zombies.append(z)
            for _ in range(12):
                g.stains.append((z.x + random.uniform(-14, 14), z.y + random.uniform(-6, 6), random.randint(3, 6),
                                 BLOOD_INFECTED[1], z))

    def fill(n=120):
        alive = sum(z.alive for z in g.zombies)
        cam, view = tuple(g.cam), (g.view_w, g.view_h)
        for _ in range(n - alive):
            p = zombie_spawn.spot(cam, view, avoid=g.zombie_keep_out())
            if p is None:
                continue
            z = g.new_arrival(*p)
            z.state, z.seen_time = "chase", zombie_spawn.SEEN_BEFORE_STRIKE
            g.zombies.append(z)

    def drive(i):
        right = (i // 60) % 2 == 0
        keys[sdl2.SDL_SCANCODE_D] = 1 if right else 0
        keys[sdl2.SDL_SCANCODE_A] = 0 if right else 1
        live = [z for z in g.zombies if z.alive]
        if live:
            z = min(live, key=lambda z: math.hypot(z.x - h.x, z.y - h.y))
            sx = (z.x - g.cam[0]) * WIDTH / g.view_w; sy = HEIGHT - (z.y + 20 - g.cam[1]) * HEIGHT / g.view_h
        else:
            sx, sy = WIDTH * .75, HEIGHT * .5
        g.aim = (min(max(sx, 5), WIDTH - 5), min(max(sy, 5), HEIGHT - 5))
        if i % 12 == 0:
            g.press(*g.aim); g.release(*g.aim)

    for _ in range(50):
        g.effects.append(Casing(h.x + random.uniform(-60, 60), h.y, 1, h.y))
    tot, up = [], []
    for i in range(30 + FRAMES):
        fill(); bodies(); drive(i)
        if g.growth.paused:
            g.growth.pick(g, 0)
        t0 = time.perf_counter(); g.update(DT, keys); t1 = time.perf_counter()
        pico2d.clear_canvas(); g.draw(); pico2d.update_canvas(); t2 = time.perf_counter()
        if i >= 30:
            up.append((t1 - t0) * 1000); tot.append((t2 - t0) * 1000)
    s = sorted(tot)
    dead = sum(not z.alive for z in g.zombies)
    cases = sum(isinstance(e, Casing) for e in g.effects)
    print(f"alive {sum(z.alive for z in g.zombies)} bodies {dead} stains {len(g.stains)} cases {cases} | "
          f"frame avg {sum(tot) / len(tot):.1f} ms, p95 {s[int(len(s) * .95) - 1]:.1f} ms, max {s[-1]:.1f} ms "
          f"(update avg {sum(up) / len(up):.1f}) over {FRAMES} frames")


if __name__ == "__main__":
    main()
