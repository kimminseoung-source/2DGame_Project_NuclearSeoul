"""사격 박자 점검: 발사 간격이 일정한가 (2026-12-11 사용자 "총 쏘는 속도가 일정하지 않고").

    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_gun_rhythm.py

좀비가 계속 있는 상태에서 서서/걸으며, 자동/직접 조준, 고른 프레임/들쭉날쭉한 프레임으로 재서
장전 중을 뺀 발사 간격의 평균과 표준편차를 낸다.
"""
import os
import random
import statistics
from pathlib import Path

# check_horde 의 준비 부분(창·게임·frames)을 그대로 쓴다
_here = Path(__file__).resolve().parent
_setup = (_here / "check_horde.py").read_text(encoding="utf-8").split('frames(5)\nsave("title")')[0]
exec(compile(_setup, str(_here / "check_horde.py"), "exec"))

app.state = "play"
g.dev.god = True
g.growth.need = lambda: 10 ** 9               # 카드 없이 같은 총으로
now = [0.0]
shots = []                                    # (시각, 장전 횟수)
_fire = g.fire


def fire(*a):
    shots.append((now[0], g.growth.reloads_begun))
    return _fire(*a)


g.fire = fire
rng = random.Random(1)


def measure(name, seconds, walking, aiming, uneven=False):
    shots.clear()
    t0 = now[0]
    n = 0
    while now[0] - t0 < seconds:
        dt = rng.uniform(1 / 120, 1 / 30) if uneven else 1 / 60
        for code in (sdl2.SDL_SCANCODE_A, sdl2.SDL_SCANCODE_D):
            keys[code] = 0
        if walking:
            keys[sdl2.SDL_SCANCODE_D if int(now[0] / 2) % 2 else sdl2.SDL_SCANCODE_A] = 1
        alive = [z for z in g.zombies if z.alive]
        if len(alive) < 12:
            g.spawner.make(g, *g.spawner.spot(g))
        if aiming and alive:
            z = min(alive, key=lambda z: (z.x - g.hero.x) ** 2 + (z.y - g.hero.y) ** 2)
            if not g.holding:
                g.press(*g.screen_at(z.x, z.y + 30))
            g.aim = g.screen_at(z.x, z.y + 30)
        app.update(dt, keys)
        now[0] += dt
        n += 1
        if n % 10 == 0:
            pico2d.clear_canvas()
            app.draw()
    if g.holding:
        g.release(*g.aim)
    gaps = [b[0] - a[0] for a, b in zip(shots, shots[1:]) if a[1] == b[1]]     # 장전을 건너는 간격은 뺀다
    mean, sd = statistics.mean(gaps), statistics.pstdev(gaps)
    print(f"{name:16s} shots {len(shots):3d}  gap mean {mean * 1000:5.0f} ms  sd {sd * 1000:5.1f} ms  "
          f"min {min(gaps) * 1000:4.0f} max {max(gaps) * 1000:4.0f}", flush=True)
    return mean, sd


frames(60 * 3)
out = {}
for name, walking, aiming, uneven in (("auto standing", False, False, False), ("auto walking", True, False, False),
                                      ("aim standing", False, True, False), ("aim walking", True, True, False),
                                      ("auto uneven fps", True, False, True)):
    out[name] = measure(name, 30, walking, aiming, uneven)
if "--measure" not in sys.argv:
    for name, (mean, sd) in out.items():
        assert sd < (0.025 if "uneven" in name else 0.018), (name, sd)
    a, b = out["auto standing"][0], out["auto walking"][0]
    assert abs(a - b) < 0.02, ("standing and walking differ", a, b)
    print("check_gun_rhythm: OK")
