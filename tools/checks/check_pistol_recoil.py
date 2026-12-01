"""Pistol recoil (2026-11-27, docs/plans/2026-11-27_권총_반동.md; 2026-11-28 손맛 묶음 "멀미"): a standing
shot does not move the body, the view does NOT move (shake 0 - only a blow on the hero shakes it), the gun
end kicks back GUN_KICK_PX and is home by GUN_KICK_TIME, the stop is one frame, a case flies and lands at
the feet, and a moving shot keeps the legs walking. Prints the per-frame timeline."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import weapons; weapons.MAIN_GUN = "pistol"   # 2026-12-01: 권총 기준 점검(기본 게임은 라이플, check_weapon_swap)
import pico2d
import sdl2
from pico2d import pico2d as p2


def main():
    create = p2.SDL_CreateWindow
    p2.SDL_CreateWindow = lambda t, x, y, w, h, f: create(t, x, y, w, h, (f | sdl2.SDL_WINDOW_HIDDEN) & ~sdl2.SDL_WINDOW_SHOWN)
    from settings import DOT, HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    from pistol_hero import GUN_KICK_PX, GUN_KICK_TIME, RECOIL_HITSTOP, RECOIL_SHAKE, Casing, RedJacketGame
    ui.enable_blending()
    g = RedJacketGame()
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
    g.used.update(a for a, _ in g.TEACH)
    hero = g.hero

    def tick():
        g.update(1 / 60, keys)
        pico2d.clear_canvas(); g.draw()

    hero.start_ready()
    for _ in range(20):
        tick()
    scale = g.zoom * DOT
    sx = (hero.x + 120 - g.cam[0]) * scale; sy = HEIGHT - 1 - (hero.y + 22 - g.cam[1]) * scale
    g.aim = (sx, sy)
    x0, y0 = hero.x, hero.y
    g.release(sx, sy)
    rows, moved, max_stop, shifts, cams = [], 0., 0., [], set()
    for f in range(70):
        tick()
        shifts.append((round(f / 60, 3), g.pistol_look.gun_shift()))
        cams.add((round(g.cam[0], 3), round(g.cam[1], 3), round(g.shake, 3)))
        moved = max(moved, abs(hero.x - x0) + abs(hero.y - y0))
        max_stop = max(max_stop, g.hitstop)
        cases = [e for e in g.effects if isinstance(e, Casing)]
        rows.append((f, g.pistol_look.sprite, round(g.shake, 3), g.shake_dir and round(g.shake_dir[0], 2),
                     round(hero.x - x0, 2), cases and round(cases[0].y - hero.y, 1)))
    for r in rows[::5]:
        print("frame %2d sprite %-7s shake %-5s dir_x %-5s dx %-5s case_y %s" % r)
    assert moved < .01, f"body moved {moved}"
    assert RECOIL_SHAKE == 0 and all(r[2] == 0 for r in rows) and len(cams) == 1, (RECOIL_SHAKE, cams)
    kicked = [s for _, s in shifts if s]
    home = max((t for t, s in shifts if s), default=0)
    assert kicked and min(kicked) == -GUN_KICK_PX and home <= GUN_KICK_TIME + RECOIL_HITSTOP + 1 / 60, shifts[:8]   # + the one-frame stop
    print(f"gun end kick: {min(kicked)} art px back, home after {home:.3f}s")
    assert max_stop <= RECOIL_HITSTOP + 1e-6, max_stop
    assert any(r[1] == "recoil" for r in rows), [r[1] for r in rows]
    landed = [r[5] for r in rows if r[5] != []]
    from pistol_hero import CASE_SCATTER
    assert landed and min(landed) >= 1.9 - CASE_SCATTER[2] and abs(landed[-1] - 2) <= CASE_SCATTER[2] + .1, landed   # at the feet, a little apart
    print(f"standing shot: body moved {moved:.3f}, view still (shake {RECOIL_SHAKE}), stop {max_stop:.3f}s, case lands {landed[-1]}")
    # moving shot keeps the legs
    keys[sdl2.SDL_SCANCODE_D] = 1
    for _ in range(40):
        tick()
    g.release(*g.aim)
    during = []
    for _ in range(20):
        tick()
        if g.pistol_look.recoil > 0:
            during.append(g.pistol_look.sprite)
    assert during and all(s.startswith("aim_walk_") for s in during), during
    print(f"moving shot: legs {len(during)} frames aim_walk")
    print("OK pistol recoil")


if __name__ == "__main__":
    main()
