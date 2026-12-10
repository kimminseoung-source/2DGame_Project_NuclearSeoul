"""2026-12-01 라이플 기본 + Q 무기 바꾸기: 라이플 → 권총 → 칼 순환, 총마다 탄창 따로,
총 카드는 든 총의 표에 덧씌움, 라이플 좌우 그림(정지/반동/걷기)과 총구 = 발사 시작점. 숫자만."""
import os
os.environ["BUSAN_AREA"] = "alley"   # 이 점검은 예전 골목 게임(무기 3종)을 본다. 새 벌판 모드는 check_horde
import sys
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2
from pico2d import pico2d as p2


def main():
    create = p2.SDL_CreateWindow
    p2.SDL_CreateWindow = lambda t, x, y, w, h, f: create(t, x, y, w, h, (f | sdl2.SDL_WINDOW_HIDDEN) & ~sdl2.SDL_WINDOW_SHOWN)
    from settings import DOT, HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import growth
    import main as game_main
    import ui
    import weapons
    from pistol_hero import RedJacketGame, RifleLook
    ui.enable_blending()
    assert game_main.Game is RedJacketGame
    g = RedJacketGame()
    g.sounds.play = lambda *a, **k: None
    g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
    g.used.update(a for a, _ in g.TEACH)
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    hero = g.hero
    key = lambda: weapons.key_of_weapon(hero.weapon)

    def tick(n=1):
        for _ in range(n):
            g.update(1 / 60, keys)
            pico2d.clear_canvas(); g.draw()

    # 시작 = 라이플, 라이플 그림, 탄창 = 라이플 표
    assert key() == "rifle" and isinstance(hero.look, RifleLook), (key(), hero.look)
    rifle_mag = g.ammo
    print(f"start: rifle, ammo {g.ammo}, look {type(hero.look).__name__}")

    # 라이플 그림: 정지 조준, 발사 후 반동, 걷기 8키, 좌우
    tick(10)
    assert g.pistol_look.display_key[1:] == ("aim", 0), g.pistol_look.display_key
    seen = set()
    for side in (1, -1):
        hero.facing = side
        keys[sdl2.SDL_SCANCODE_D if side > 0 else sdl2.SDL_SCANCODE_A] = 1
        for i in range(90):
            hero.face_toward(hero.x + side * 100)
            tick()
            seen.add(g.pistol_look.display_key)
        keys[sdl2.SDL_SCANCODE_D] = keys[sdl2.SDL_SCANCODE_A] = 0
    walks = {k for k in seen if k[1] == "walk"}
    assert len({k[2] for k in walks}) == 8 and {k[0] for k in walks} == {"right", "left"}, sorted(walks)
    print(f"walk keys seen: {len(walks)} (both sides, 8 each)")

    # 제자리 사격: 반동 그림, 총알 시작점 = 그림 총구
    tick(20)
    k = g.zoom * DOT
    wx, wy = hero.x + hero.facing * 200, hero.y
    g.aim = ((wx - g.cam[0]) * k, HEIGHT - 1 - (wy - g.cam[1]) * k)
    before = g.ammo
    g.click(*g.aim)
    fired = False
    for _ in range(12):
        tick()
        if g.ammo < before and not fired:
            fired = True
            mx, my = g.pistol_look.firing_muzzle(hero)
            b = g.bullets[-1]
            gap = hypot(b.x0 - mx, b.y0 - my)
            assert gap < 1e-6, gap
        if g.pistol_look.display_key[1] == "fire":
            break
    assert fired and g.pistol_look.display_key[1] == "fire", g.pistol_look.display_key
    print(f"stand shot: ammo {before}->{g.ammo}, recoil key shown, bullet at muzzle")
    rifle_left = g.ammo

    # Q 순환: 라이플 → 권총 → 칼 → 라이플, 탄창 따로
    order = [key()]
    ammo = {}
    for _ in range(3):
        ammo[key()] = g.ammo
        g.next_weapon()
        order.append(key())
    assert order == ["rifle", "pistol", "machete", "rifle"], order
    assert g.ammo == rifle_left, (g.ammo, rifle_left)
    assert ammo["pistol"] == weapons.WEAPONS["pistol"]["shot"]["mag"] != rifle_mag, (ammo, rifle_mag)
    print(f"Q cycle: {' -> '.join(order)}, rifle mag kept {rifle_left}, pistol mag {ammo['pistol']}")

    # 카드는 든 총의 표에 덧씌움
    if g.growth is not None and growth.GUN:
        g.next_weapon()                               # 권총
        assert key() == "pistol" and g.growth.gun_key == "pistol"
        pistol_full = g.growth.mag()
        g.next_weapon(); g.next_weapon()              # 칼 → 라이플
        assert key() == "rifle" and g.growth.gun_key == "rifle"
        assert g.growth.mag() == weapons.WEAPONS["rifle"]["shot"]["mag"] != pistol_full
        print(f"cards on gun in hand: rifle mag {g.growth.mag()}, pistol mag {pistol_full}")
    print("PASS weapon swap")


if __name__ == "__main__":
    main()
