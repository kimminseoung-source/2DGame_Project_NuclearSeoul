"""좌우 방향 흔들림 (2026-11-27, docs/plans/2026-11-27_주인공_방향_흔들림.md): the body faces the mouse
(gun and blade), walking away plays the walk backwards, the mouse just above/below keeps the side.
Counts facing flips per scene over 3 s at 60 fps. Numbers only."""
import sys
from math import sin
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
    import hero as hero_mod
    from pistol_hero import RedJacketGame
    ui.enable_blending()
    A, W = sdl2.SDL_SCANCODE_A, sdl2.SDL_SCANCODE_W
    out = []

    def scr(g, wx, wy):
        k = g.zoom * DOT
        return (wx - g.cam[0]) * k, HEIGHT - 1 - (wy - g.cam[1]) * k

    def run(name, setup, melee=False, frames=180):
        g = RedJacketGame()
        g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
        g.used.update(a for a, _ in g.TEACH)
        keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
        if melee:
            g.next_weapon()
            assert "shot" not in g.hero.weapon, g.hero.weapon
        for _ in range(3):
            g.update(1 / 60, keys)
        seq, phases = [], []
        for i in range(frames):
            setup(g, keys, i)
            g.update(1 / 60, keys); pico2d.clear_canvas(); g.draw()
            seq.append(g.hero.facing); phases.append(g.pistol_look.phase)
        flips = sum(a != b for a, b in zip(seq, seq[1:]))
        out.append(f"{name}: flips {flips}, right {seq.count(1)} left {seq.count(-1)}")
        return flips, seq, phases

    def left_mouse_right(g, k, i):
        k[A] = 1; g.aim = scr(g, g.hero.x + 3, g.hero.y + 1)

    def left_shoot(g, k, i):
        left_mouse_right(g, k, i)
        if i % 20 == 0 and g.hero.slash is None:
            g.click(*g.aim)

    def left_aim(g, k, i):
        left_mouse_right(g, k, i)
        if i == 0:
            g.right_click(*g.aim)

    def stop_go(g, k, i):
        k[A] = 1 if (i // 30) % 2 == 0 else 0; g.aim = scr(g, g.hero.x + 3, g.hero.y + 1)

    def above(g, k, i):
        g.aim = scr(g, g.hero.x + 0.15 * sin(i * 0.7), g.hero.y + 3)

    def up_above_shoot(g, k, i):
        k[W] = 1; above(g, k, i)
        if i % 20 == 0 and g.hero.slash is None:
            g.click(*g.aim)

    def turn(g, k, i):                       # mouse swings to the left side at 1 s: one clean turn
        g.aim = scr(g, g.hero.x + (3 if i < 60 else -3), g.hero.y + 1)

    for name, f in (("walk left, mouse right", left_mouse_right), ("walk left, shoot right 3/s", left_shoot),
                    ("walk left, right-aim right", left_aim), ("walk/stop 0.5 s, mouse right", stop_go),
                    ("stand, mouse just above", above), ("walk up, mouse above, shoot", up_above_shoot)):
        flips, seq, phases = run(name, f)
        assert flips == 0, (name, flips)
        if "mouse right" in name or "right" in name.split(",")[-1]:
            assert seq[-1] == 1, (name, seq[-1])
    _, seq, phases = run("walk left (backwards legs)", left_mouse_right)
    down = sum(b < a and a - b < .5 for a, b in zip(phases, phases[1:]))
    up = sum(b > a and b - a < .5 for a, b in zip(phases, phases[1:]))
    assert down >= 10 and up == 0, (down, up)  # every walking step plays the walk backwards
    out.append(f"  backwards phase steps {down}, forwards {up}")
    flips, seq, _ = run("mouse crosses to left at 1 s", turn)
    assert flips == 1 and seq[-1] == -1, (flips, seq[-1])
    for name, f in (("blade: walk left, mouse right", left_mouse_right), ("blade: stand, mouse above", above),
                    ("blade: walk left, swing right", left_shoot)):
        flips, seq, _ = run(name, f, melee=True)
        assert flips == 0, (name, flips)
    out.append(f"FACE_DEADZONE {hero_mod.FACE_DEADZONE}, FACE_HOLD {hero_mod.FACE_HOLD}")
    pico2d.close_canvas()
    print("\n".join(out))
    print("OK")


if __name__ == "__main__":
    main()
