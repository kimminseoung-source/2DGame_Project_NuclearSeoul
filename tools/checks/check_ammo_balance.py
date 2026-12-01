"""탄약 부족·권총 밸런스·우클릭 조준 (2026-11-27, docs/plans/2026-11-27_탄약_밸런스_줍기.md). Numbers only.

- start rounds 3; torso shots to end a plain infected: always 4 (2026-11-28 [확정] B안, shot
  "torso_hits"), aimed and from the hip; a head shot ends one, aimed and from the hip; head shots from the hip land less often; right button = aiming (slower walk, head mark);
  an ammo box: 1.5 s standing still adds 2-4 rounds, moving stops it; a box from the bag screen too.
"""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import weapons; weapons.MAIN_GUN = "pistol"   # 2026-12-01: 권총 기준 점검(기본 게임은 라이플, check_weapon_swap)
import pico2d
import sdl2


def main():
    from settings import HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    import supplies
    import weapons
    from infected import Zombie
    from pistol_hero import RedJacketGame
    ui.enable_blending()
    random.seed(7)
    g = RedJacketGame()
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
    g.used.update(a for a, _ in g.TEACH)
    h = g.hero
    shot = weapons.WEAPONS["pistol"]["shot"]
    fails = []

    def tick(n=1):
        for _ in range(n):
            g.update(1 / 60, keys)

    def screen(wx, wy):
        k = g.zoom * g_dot()
        return (wx - g.cam[0]) * k, HEIGHT - 1 - (wy - g.cam[1]) * k

    def g_dot():
        from settings import DOT
        return DOT

    def one(up, aim):
        """Fresh infected 150 px right; shoot at `up` px above its feet until it falls (max 6)."""
        h.x, h.y = 500.0, 560.0
        h.slash = None; h.slash_cooldown = 0
        z = Zombie(g.zombie_look, h.x + 150, h.y)
        z.prone = False; z.state = "idle"; z.heading = 0; z.turn_in = 99
        z.update = lambda *a, **k: None      # stands there: 4 shots take long enough for it to walk in and claw
        g.zombies[:] = [z]
        g.ammo = 99
        g.cam = [h.x - g.view_w / 2 + 60, h.y - g.view_h / 2]; g.clamp_camera()
        tick(3)
        for n in range(1, 7):
            sx, sy = screen(z.x, z.y + up)
            g.aim = (sx, sy)
            if aim:
                g.right_click(sx, sy); h.aiming = 1.0
            hp = z.health
            g.press(sx, sy); tick(2); g.release(sx, sy); tick(40)
            g.right_release()
            if not z.alive:
                return n, hp
        return 9, z.health

    print("start rounds:", g.ammo)
    if g.ammo != 3:
        fails.append("start")
    torso = [one(24, True)[0] for _ in range(20)]
    print("torso shots to end one (aimed):", sorted(torso), "| 4 shots", sum(n == 4 for n in torso), "/ 20")
    if any(n != 4 for n in torso):
        fails.append("torso")
    torso_hip = [one(18, False)[0] for _ in range(20)]
    print("torso shots to end one (hip):", sorted(torso_hip), "| 4 shots", sum(n == 4 for n in torso_hip), "/ 20")
    if any(n != 4 for n in torso_hip):
        fails.append("torso hip")
    head = [one(42, True)[0] for _ in range(20)]
    print("aimed head: one shot", sum(n == 1 for n in head), "/ 20")
    if sum(n == 1 for n in head) < 20:
        fails.append("head")
    hip = [one(42, False)[0] for _ in range(20)]
    print("hip head: one shot", sum(n == 1 for n in hip), "/ 20")
    if sum(n == 1 for n in hip) < 20:
        fails.append("hip head")
    print("spread px: hip", weapons.spread_at(shot, None), "aimed", weapons.spread_at(shot, 1.0))

    # aiming slows the walk
    g.zombies[:] = []
    keys[sdl2.SDL_SCANCODE_D] = 1
    h.x, h.y = 500.0, 560.0; tick(30); x0 = h.x; tick(30); plain = h.x - x0
    g.right_click(*screen(h.x + 100, h.y + 24)); tick(5); x0 = h.x; tick(30); aimed = h.x - x0
    keys[sdl2.SDL_SCANCODE_D] = 0
    print(f"walk 0.5 s: plain {plain:.1f} px, aiming {aimed:.1f} px ({aimed / max(plain, 1e-6):.2f}x)")
    if not 0.4 < aimed / max(plain, 1e-6) < 0.6:
        fails.append("aim speed")
    g.right_release(); tick(5)
    print("aiming after release:", h.aiming)

    # ammo boxes
    boxes = [s for s in g.supplies if s.kind == "ammo"]
    print("ammo boxes in the area:", len(boxes))
    if boxes:
        g.ammo = 0
        b = boxes[0]; h.x, h.y = b.x, b.y; tick(3)
        g.interact(); tick(30)
        print("rummaging 0.5 s:", g.rummage is not None, "| ammo", g.ammo)
        tick(70)
        print("after 1.7 s: ammo", g.ammo, "| taken", b.taken, "|", g.message)
        if not 2 <= g.ammo <= 4 or not b.taken:
            fails.append("box")
        if len(boxes) > 1:
            b2 = boxes[1]; h.x, h.y = b2.x, b2.y; tick(3)
            before = g.ammo
            g.interact(); tick(20)
            keys[sdl2.SDL_SCANCODE_D] = 1; tick(10); keys[sdl2.SDL_SCANCODE_D] = 0; tick(90)
            print("moved while rummaging: ammo", before, "->", g.ammo, "| taken", b2.taken)
            if g.ammo != before or b2.taken:
                fails.append("cancel")
    print("RESULT:", "PASS" if not fails else "FAIL " + ", ".join(fails))


if __name__ == "__main__":
    main()
