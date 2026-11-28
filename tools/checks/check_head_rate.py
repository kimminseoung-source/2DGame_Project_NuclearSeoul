"""머리 판정 비율 조사 (2026-11-28 사용자 "조준을 안하고 쏴도 머리 맞을 확률이 커보이는데").
숨긴 창. 좀비 한 마리(110px 옆, 같은 높이·위아래 40px) 앞에서 커서를 몸통 가운데 / 머리에 두고
허리 한 발씩·허리 연사·우클릭 각 100발. 맞은 부위를 센다.
2026-11-28 [확정] (가): 부위는 커서 높이 → 커서 몸통이면 연사도 머리 0%, 커서 머리면 맞은 것 100% 머리."""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2
from pico2d import pico2d as p2


def main():
    create = p2.SDL_CreateWindow
    p2.SDL_CreateWindow = lambda t, x, y, w, h, f: create(t, x, y, w, h, (f | sdl2.SDL_WINDOW_HIDDEN) & ~sdl2.SDL_WINDOW_SHOWN)
    from settings import CHEST, DOT, HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    import growth
    growth.ON = True
    import infected
    import weapons
    from pistol_hero import RedJacketGame
    ui.enable_blending()
    random.seed(3)
    g = RedJacketGame()
    g.zombies = []; g.dev.no_spawn = True; g.dev.god = True
    g.used.update(a for a, _ in g.TEACH)
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    h = g.hero
    for _ in range(5):
        g.update(1 / 60, keys)
    scale = g.zoom * DOT
    torso = sum(next((lo, hi) for p, lo, hi in weapons.PARTS if p == "torso")) / 2
    head = sum(next((lo, hi) for p, lo, hi in weapons.PARTS if p == "head")) / 2
    print(f"부위 높이(발 기준): {weapons.PARTS}, CHEST {CHEST}")
    bad = []
    for dy in (0, 40, -40):
        z = infected.Zombie(g.zombie_look, h.x + 110, h.y + dy)
        z.update = lambda *a, **k: None
        g.zombies[:] = [z]
        for aim_label, aimed, rapid in (("허리 한발씩", None, False), ("허리 연사", None, True), ("우클릭 한발씩", 9.0, False)):
            for where, up in (("몸통 가운데", torso), ("머리", head)):
                g.aim = ((z.x - g.cam[0]) * scale, HEIGHT - 1 - (z.y + up - g.cam[1]) * scale)
                h.aiming = aimed
                count = {"head": 0, "torso": 0, "miss": 0}
                ups = []
                for _ in range(100):
                    z.health = 999
                    if not rapid:
                        g.sight_bloom = 0.          # one shot at a time: no rapid-fire bloom
                    g.ammo = 99
                    slash = {"angle": 0.0}
                    struck = g.fire(slash, h.weapon["shot"])
                    if struck is None:
                        count["miss"] += 1
                    else:
                        count[slash["aim"][1]] += 1
                    ox, oy = g.pistol_look.firing_muzzle(h)
                ups.append(oy - z.y)
                if where == "몸통 가운데" and count["head"]:
                    bad.append(f"{dy} {aim_label} 몸통 조준 머리 {count['head']}")
                if where == "머리" and count["torso"]:
                    bad.append(f"{dy} {aim_label} 머리 조준 몸통 {count['torso']}")
                print(f"좀비 dy {dy:+3d} | {aim_label:6} | 커서 {where:6}(발+{up:.1f}) | 머리 {count['head']:3d} 몸통 {count['torso']:3d}"
                      f" 빗나감 {count['miss']:3d} | 총구 높이 발+{ups[0]:.1f}")
    h.aiming = None
    print("check_head_rate:", "OK" if not bad else f"BAD {bad}")
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
