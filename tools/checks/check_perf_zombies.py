"""좀비 마릿수별 프레임 시간 (2026-11-28). src/는 고치지 않고 기본 게임(play.Game, zombie_spawn.ON)을
숨긴 창에서 띄운다. 좀비 N마리(20/40/60/80/120)를 zombie_spawn.spot + Game.new_arrival로 화면 밖에
두고(쫓아옴), 주인공은 좌우로 걸으며 0.2초마다 가장 가까운 좀비를 쏜다. 죽거나 치워진 만큼 다음
프레임 전에 다시 채운다(채우기는 시간에 넣지 않음). 각 경우 600프레임(게임 10초, dt=1/60).
밤(23시, mood_fx 켬) / 밤 mood_fx 끔 / 낮(12시)을 비교하고, 120마리 밤을 cProfile로 상위 10개.

    .venv\\Scripts\\python.exe tools\\checks\\run_hidden.py tools\\checks\\check_perf_zombies.py [--quick]
결과: docs/plans/2026-11-28_좀비_성능측정.json (표는 계획서 docs/plans/2026-11-28_좀비_성능측정.md)
"""
import cProfile
import io
import json
import math
import pstats
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2

QUICK = "--quick" in sys.argv
COUNTS = (20, 40) if QUICK else (20, 40, 60, 80, 120)
FRAMES = 120 if QUICK else 600
DT = 1 / 60


def main():
    from settings import HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    ui.enable_blending()
    import zombie_spawn
    zombie_spawn.ON = True                  # main.py와 같게: 골목 좀비가 화면 밖에서 온다
    import mood_fx
    import play
    real_mood = mood_fx.draw
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()

    def new_game(hour):
        random.seed(7)
        g = play.Game()
        g.dev.god = True                    # 주인공이 죽어 판이 멈추지 않게
        g.spawner.update = lambda dt, game: None   # 마릿수는 이 점검이 정한다
        g.daylight.hour = hour
        import weapons
        g.hero.weapon = weapons.WEAPONS["pistol"]   # 기본 시작 무기는 근접: 쏘는 상태를 재려고 권총
        g.ammo = getattr(g, "ammo", 0) or 6
        g.used.update(a for a, _ in getattr(g, "TEACH", ()))
        return g

    def fill(g, n):
        alive = [z for z in g.zombies if z.alive]
        dead = [z for z in g.zombies if not z.alive]
        g.zombies[:] = alive + dead[-30:]   # 시체는 최근 30개만 남김(쌓여서 재는 값이 흐려지지 않게)
        cam, view = tuple(g.cam), (g.view_w, g.view_h)
        for _ in range(n - len(alive)):
            p = zombie_spawn.spot(cam, view, avoid=g.zombie_keep_out())
            if p is None:
                continue
            z = g.new_arrival(*p)
            z.state, z.seen_time = "chase", zombie_spawn.SEEN_BEFORE_STRIKE
            g.zombies.append(z)

    def to_screen(g, x, y):
        return ((x - g.cam[0]) * WIDTH / g.view_w, HEIGHT - (y - g.cam[1]) * HEIGHT / g.view_h)

    def drive(g, i):
        """좌우 1초씩 걷기 + 0.2초마다 가장 가까운 산 좀비를 쏨."""
        right = (i // 60) % 2 == 0
        keys[sdl2.SDL_SCANCODE_D] = 1 if right else 0
        keys[sdl2.SDL_SCANCODE_A] = 0 if right else 1
        h = g.hero
        live = [z for z in g.zombies if z.alive]
        if live:
            z = min(live, key=lambda z: math.hypot(z.x - h.x, z.y - h.y))
            sx, sy = to_screen(g, z.x, z.y + 20)
        else:
            sx, sy = WIDTH * 0.75, HEIGHT * 0.5
        sx, sy = min(max(sx, 5), WIDTH - 5), min(max(sy, 5), HEIGHT - 5)
        g.aim = (sx, sy)
        if i % 12 == 0:
            g.press(sx, sy)
            g.release(sx, sy)

    def run(n, hour, mood_on, frames=FRAMES, prof=None):
        mood_fx.draw = real_mood if mood_on else (lambda game: None)
        g = new_game(hour)
        for i in range(30):                 # 데우기
            fill(g, n); drive(g, i); g.update(DT, keys); pico2d.clear_canvas(); g.draw(); pico2d.update_canvas()
        up, dr, alive_sum, onscreen_sum = [], [], 0, 0
        if prof:
            prof.enable()
        for i in range(frames):
            fill(g, n)
            g.daylight.hour = hour
            drive(g, i)
            t0 = time.perf_counter()
            g.update(DT, keys)
            t1 = time.perf_counter()
            pico2d.clear_canvas(); g.draw(); pico2d.update_canvas()
            t2 = time.perf_counter()
            up.append((t1 - t0) * 1000); dr.append((t2 - t1) * 1000)
            alive_sum += sum(z.alive for z in g.zombies)
            cam, view = tuple(g.cam), (g.view_w, g.view_h)
            onscreen_sum += sum(z.alive and zombie_spawn.outside(cam, view, z.x, z.y) == 0 for z in g.zombies)
        if prof:
            prof.disable()
        mood_fx.draw = real_mood
        tot = [a + b for a, b in zip(up, dr)]

        def st(v):
            s = sorted(v)
            return {"avg": round(sum(v) / len(v), 2), "p95": round(s[int(len(s) * 0.95) - 1], 2),
                    "max": round(s[-1], 2)}
        return {"n": n, "hour": hour, "mood": mood_on, "alive_avg": round(alive_sum / frames, 1),
                "onscreen_avg": round(onscreen_sum / frames, 1),
                "weapon_gun": "shot" in g.hero.weapon, "kills": getattr(g, "kills", None),
                "update": st(up), "draw": st(dr), "total": st(tot),
                "fps_avg": round(1000 / max(1e-6, sum(tot) / len(tot)), 1)}

    rows = []
    for n in COUNTS:
        for name, hour, mood_on in (("밤+mood", 23.0, True), ("밤-mood", 23.0, False), ("낮", 12.0, True)):
            r = run(n, hour, mood_on); r["case"] = name; rows.append(r)
            print(f"{n:4d} {name:8s} 살아있음 {r['alive_avg']:6.1f} 화면안 {r['onscreen_avg']:5.1f} | 업데이트 {r['update']} | 그리기 {r['draw']} "
                  f"| 합 {r['total']} ~{r['fps_avg']}fps 총={r['weapon_gun']}", flush=True)

    prof = cProfile.Profile()
    run(COUNTS[-1], 23.0, True, frames=FRAMES // 2, prof=prof)
    s = io.StringIO()
    ps = pstats.Stats(prof, stream=s).sort_stats("tottime")
    ps.print_stats(10)
    top = []
    for (fn, line, name), (cc, nc, tt, ct, _) in sorted(ps.stats.items(), key=lambda kv: -kv[1][2])[:10]:
        top.append({"func": f"{Path(fn).name}:{line}({name})", "calls": nc, "tottime_s": round(tt, 3),
                    "cumtime_s": round(ct, 3)})
    s2 = io.StringIO()
    pstats.Stats(prof, stream=s2).sort_stats("cumulative").print_stats(r"src[\\/]", 15)
    print(s.getvalue()[-3000:])
    print(s2.getvalue()[-3500:])
    if not QUICK:
        out = ROOT / "docs/plans/2026-11-28_좀비_성능측정.json"
        out.write_text(json.dumps({"frames": FRAMES, "rows": rows, "profile_top10": top,
                                   "profile_n": COUNTS[-1], "profile_frames": FRAMES // 2},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        print("저장", out)


if __name__ == "__main__":
    main()
