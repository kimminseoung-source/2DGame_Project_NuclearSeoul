"""성장: 무한 탄약·장전, 방사능 결정, 레벨업 3지선다, 카드 8장 효과 (2026-11-27, src/growth.py). Numbers only.

Saves docs/planning/growth_cards.png (the card screen) and growth_crystals.png (crystals at night).
Fails (AssertionError) when a number is off.
"""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import weapons; weapons.MAIN_GUN = "pistol"   # 2026-12-01: 권총 기준 점검(기본 게임은 라이플, check_weapon_swap)
import pico2d
import sdl2


def shot_png(name):
    from PIL import Image
    from pico2d import pico2d as canvas
    from settings import HEIGHT, WIDTH
    out = str(ROOT / "docs/planning")
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    sdl2.SDL_RenderReadPixels(canvas.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, s.contents.pixels, s.contents.pitch)
    sdl2.SDL_SaveBMP(s, (out + "/t.bmp").encode())
    Image.open(out + "/t.bmp").convert("RGB").save(f"{out}/{name}.png")
    Path(out + "/t.bmp").unlink()
    sdl2.SDL_FreeSurface(s)


def main():
    from settings import HEIGHT, WIDTH, DOT
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    import growth
    import weapons
    import zombie_spawn
    from infected import Zombie
    growth.ON = True
    growth.GUN = False
    growth.MUTATION = False                          # the old 8 cards (변이 시험판: check_mutation_trial)
    from pistol_hero import RedJacketGame
    ui.enable_blending()
    random.seed(11)
    g = RedJacketGame()
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
    g.used.update(a for a, _ in g.TEACH)
    h = g.hero
    gr = g.growth
    bad = []

    def ok(cond, what):
        print(("  ok  " if cond else "  BAD ") + what)
        if not cond:
            bad.append(what)

    def tick(n=1):
        for _ in range(n):
            g.update(1 / 60, keys)

    def screen(wx, wy):
        k = g.zoom * DOT
        return (wx - g.cam[0]) * k, HEIGHT - 1 - (wy - g.cam[1]) * k

    def place(x=500., y=560.):
        h.x, h.y = x, y
        h.slash = None; h.slash_cooldown = 0
        g.cam = [h.x - g.view_w / 2, h.y - g.view_h / 2]; g.clamp_camera()

    def dummy(dx, dy=0., hp=999):
        z = Zombie(g.zombie_look, h.x + dx, h.y + dy)
        z.prone = False; z.state = "idle"; z.heading = 0; z.turn_in = 99
        z.health = hp
        z.update = lambda *a, **k: None              # stands still: a target
        g.zombies.append(z)
        return z

    def fire_once(tx, ty):
        sx, sy = screen(tx, ty)
        g.aim = (sx, sy)
        g.press(sx, sy); tick(1); g.release(sx, sy); tick(40)

    print("== 탄약: 무한 + 장전")
    place()
    ok(g.ammo == 7, f"시작 탄창 {g.ammo}발 (7)")
    ok(not any(s.kind == "ammo" for s in g.supplies), "탄약 상자 꺼짐")
    fired = 0
    for i in range(30):                              # 30 shots: more than 4 magazines
        while g.ammo <= 0:
            tick(1)
        before = g.ammo
        fire_once(h.x + 200, h.y + 400)
        fired += before - g.ammo
    ok(fired >= 30, f"쏜 탄 {fired}발, 탄이 바닥나지 않음")
    while g.ammo <= 0:
        tick(1)
    g.ammo = 1
    sx, sy = screen(h.x + 200, h.y + 400); g.aim = (sx, sy)
    g.press(sx, sy)
    while gr.reload is None:
        tick(1)
    g.release(sx, sy)
    frames = 0
    while g.ammo == 0:
        tick(1); frames += 1
    ok(abs(frames / 60 - 1.2) < 0.05, f"마지막 발 뒤 장전 {frames / 60:.2f}초 (1.2) → 탄창 {g.ammo}발")

    print("== 방사능 결정")
    g.zombies[:] = []
    place()
    z = dummy(150, hp=1)
    fire_once(z.x, z.y + 28)
    ok(not z.alive, "한 마리 처치")
    ok(len(gr.crystals) == 1, f"결정 {len(gr.crystals)}개 떨어짐")
    xp0 = gr.xp
    c = gr.crystals[0]
    far = hypot_(c.x - h.x, c.y - h.y)
    tick(60)
    ok(len(gr.crystals) == 1 and gr.xp == xp0, f"{far:.0f}px 떨어져 있으면 안 빨려 옴")
    h.x, h.y = c.x - 60, c.y
    frames = 0
    while gr.crystals and frames < 120:
        tick(1); frames += 1
    ok(gr.xp == xp0 + 1, f"60px로 다가가면 {frames / 60:.2f}초 만에 빨려 와 획득 (경험치 {xp0}→{gr.xp})")

    print("== 레벨업")
    g.zombies[:] = []
    place()
    near = dummy(60, hp=999)
    farz = dummy(300, hp=999)
    near.update = lambda *a, **k: None; farz.update = lambda *a, **k: None
    gr.xp = gr.need()
    clock0 = g.clock
    tick(1)
    ok(gr.paused and gr.level == 1, f"경험치 차면 멈춤 (레벨 {gr.level + 1})")
    ok(near.state == "stagger", f"가까운 좀비(60px) 밀려남: {near.state}, 먼 좀비(300px): {farz.state}")
    tick(30)
    # 2026-11-28 손맛 ②: the light (LEVEL_FREEZE s) runs the world at LEVEL_SLOW, then it stands for the cards
    import pistol_hero
    slow = growth.LEVEL_FREEZE * pistol_hero.LEVEL_SLOW
    c1 = g.clock; tick(30)
    ok(g.clock - clock0 < slow + 0.03 and g.clock - c1 == 0,
       f"빛 동안 느려짐 {g.clock - clock0:.3f}초 흐름(≈{slow:.3f}), 카드 고르는 동안 멈춤 ({g.clock - c1:.3f}초)")
    ok(gr.choice is not None and len(gr.choice) == 3 and "rapid" in gr.choice, f"카드 3장 {gr.choice}, 첫 선택에 연사 개조")
    g.aim = screen(h.x, h.y)
    g.draw(); shot_png("growth_cards")
    i = gr.choice.index("rapid")
    g.key_down(sdl2.SDLK_1 + i, keys)
    ok(not gr.paused and gr.taken["rapid"] == 1, f"{i + 1}번 키로 연사 개조 1단계")

    print("== 카드 효과")

    def held_rate(seconds=3.0):
        g.zombies[:] = []
        place()
        while g.ammo <= 0 or gr.reload is not None:
            tick(1)
        g.ammo = 999
        sx, sy = screen(h.x + 200, h.y + 400)
        g.aim = (sx, sy)
        n0 = gr.shots
        g.press(sx, sy)
        tick(int(seconds * 60))
        g.release(sx, sy); tick(30)
        return (gr.shots - n0) / seconds

    gr.taken["rapid"] = 0; gr.apply(g)
    r0 = held_rate()
    gr.taken["rapid"] = 1; gr.apply(g)
    r1 = held_rate()
    gr.taken["rapid"] = 2; gr.apply(g)
    r2 = held_rate()
    gr.taken["rapid"] = 3; gr.apply(g)
    r3 = held_rate()
    ok(r0 * 3 <= 1.01 and r1 > 1.8 and r2 > r1 * 1.2 and r3 > r2 * 1.2,
       f"누르고 있기: 연사 0단계 {r0:.2f}발/초(한 발), 1단계 {r1:.2f}, 2단계 {r2:.2f}, 3단계 {r3:.2f}")

    mags = []
    for lv in range(4):
        gr.taken["mag"] = lv
        mags.append(gr.mag())
    ok(mags == [7, 12, 18, 30], f"확장 탄창 {mags}")
    gr.taken["mag"] = 0
    times = []
    for lv in range(4):
        gr.taken["reload"] = lv
        times.append(round(gr.reload_time(), 2))
    ok(times == [1.2, 0.96, 0.72, 0.48], f"빠른 장전 {times}초")
    gr.taken["reload"] = 0

    g.zombies[:] = []
    place()
    zs = [dummy(120 + 40 * k, hp=999) for k in range(4)]
    for lv in (0, 1, 3):
        gr.taken["pierce"] = lv; gr.apply(g)
        for z in zs:
            z.health = 999
        g.ammo = 99
        fire_once(h.x + 400, h.y + 28)
        hit = sum(z.health < 999 for z in zs)
        ok(hit == 1 + lv, f"관통탄 {lv}단계: 한 줄 4마리 중 {hit}마리 맞음 ({1 + lv})")
    gr.taken["pierce"] = 0; gr.apply(g)

    base = weapons.spread_at(weapons.WEAPONS["pistol"]["shot"], None)
    gr.taken["laser"] = 3; gr.apply(g)
    las = weapons.spread_at(weapons.WEAPONS["pistol"]["shot"], None)
    ok(las < base * 0.2, f"레이저 3단계 퍼짐 {base:.2f}→{las:.2f}px")
    gr.taken["laser"] = 0; gr.apply(g)

    gr.taken["shoes"] = 2; gr.apply(g)
    place(); h.facing = 1
    x0 = h.x
    keys[sdl2.SDL_SCANCODE_D] = 1
    tick(60)
    keys[sdl2.SDL_SCANCODE_D] = 0
    fast = h.x - x0
    gr.taken["shoes"] = 0; gr.apply(g)
    place(); x0 = h.x
    keys[sdl2.SDL_SCANCODE_D] = 1
    tick(60)
    keys[sdl2.SDL_SCANCODE_D] = 0
    plain = h.x - x0
    ok(abs(fast / plain - 1.2) < 0.03, f"운동화 2단계 1초 이동 {plain:.0f}→{fast:.0f}px (x{fast / plain:.2f})")

    gr.taken["blade"] = 3; gr.apply(g)
    ok(weapons.WEAPONS["machete"]["damage"] == (9, 10), f"날 세운 칼 3단계 피해 {weapons.WEAPONS['machete']['damage']} (3,4 → 9,10)")
    gr.taken["blade"] = 0; gr.apply(g)

    gr.taken["vest"] = 2
    g.dev.god = False
    place(); g.zombies[:] = []
    h.hp = 100.
    hp = h.hp
    real = Zombie.update
    h_take = 20.
    # one blow through the game's own update: simulate the hit by lowering hp inside super().update
    import play
    orig = play.Game.update

    def hit_once(self, dt, k):
        orig(self, dt, k)
        self.hero.hp -= h_take
    play.Game.update = hit_once
    tick(1)
    play.Game.update = orig
    ok(abs((hp - h.hp) - h_take * 0.6) < 0.01, f"방탄 조끼 2단계: 피해 {h_take:.0f} → {hp - h.hp:.0f}")
    gr.taken["vest"] = 0; g.dev.god = True

    print("== 다시 시작하면 처음 권총으로")
    g.reset()
    gr = g.growth
    ok(g.ammo == 7 and weapons.WEAPONS["pistol"]["cooldown"] == growth._BASE["pistol"]["cooldown"] and gr.level == 0,
       "R: 탄창 7, 연사 원래대로, 레벨 1")

    print("== 밤에 빛나는 결정 (그림)")
    g.zombies = []
    place()
    g.daylight.hour = 1.0                           # deep night
    for k in range(6):
        gr.crystals.append(growth.Crystal(h.x + 90 + 14 * k, h.y + (k % 2) * 10))
    for c in gr.crystals:
        c.vx = c.vy = 0
    g.aim = screen(h.x + 200, h.y)
    g.draw(); shot_png("growth_crystals")

    print("== 레벨 속도 (설정 상수)")
    total, need = 0, []
    for lv in range(12):
        n = int(round(growth.XP_FIRST + growth.XP_STEP * lv))
        total += n; need.append(total)
    # arrivals per second from zombie_spawn's top-up (2026-11-29: no ramp, EVERY only; placed ones aside)
    def gap(t):
        return sum(zombie_spawn.EVERY) / 2
    for share in (0.8, 1.0):
        t, kills, lv, firsts = zombie_spawn.FIRST_IN, 0, 0, []
        while t < 360:
            t += gap(t); kills += share
            while lv < len(need) and kills >= need[lv]:
                firsts.append(round(t)); lv += 1
        print(f"  처치율 {share:.0%}: 레벨업 시각(초) {firsts}  → 6분에 {lv}번")
    print(f"  누적 필요 결정: {need[:10]}")
    print("FAILS:", bad if bad else "none")
    assert not bad, bad


def hypot_(a, b):
    from math import hypot
    return hypot(a, b)


if __name__ == "__main__":
    main()
