"""총 카드 (2026-11-30 [확정], src/growth.py GUN_CARDS): 부품 4부위·바꿔 끼우기·손질 +1(최대 2)·규칙 카드
중복 없음·탄 바꾸기. Numbers only (hidden window, sound off via run_hidden). Fails on a number off.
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
    from settings import HEIGHT, WIDTH, DOT
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    import growth
    import weapons
    from infected import Zombie
    growth.ON = True
    growth.GUN = True
    growth.MUTATION = False
    import pistol_hero
    from pistol_hero import RedJacketGame
    ui.enable_blending()
    random.seed(7)
    fired = []
    real_bullet = pistol_hero.Bullet.__init__

    def sniff(self, *a, **k):
        real_bullet(self, *a, **k); fired.append(self.kind)
    pistol_hero.Bullet.__init__ = sniff
    g = RedJacketGame()
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
    g.used.update(a for a, _ in g.TEACH)
    h = g.hero
    gr = g.growth
    base = growth._BASE["pistol"]["shot"]
    bad = []
    g.spread_angle = lambda: 0.0                    # every shot on the line (numbers, not luck)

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

    def dummy(dx, dy=0., state="idle"):
        z = Zombie(g.zombie_look, h.x + dx, h.y + dy)
        z.prone = False; z.state = state; z.heading = 0; z.turn_in = 99
        z.update = lambda *a, **k: None
        g.zombies.append(z)
        return z

    def settle():
        n = 0
        while (gr.reload is not None or g.ammo <= 0) and n < 600:
            tick(1); n += 1

    def fire_once(tx, ty, wait=40):
        sx, sy = screen(tx, ty)
        g.aim = (sx, sy)
        n0 = len(fired)
        g.press(sx, sy); tick(1); g.release(sx, sy); tick(wait)
        return fired[n0:]

    def take(key):
        gr.choice = [key]; gr.freeze = 0
        gr.pick(g, 0)

    def fresh():
        nonlocal gr, h
        g.reset()
        g.zombies = []; g.dev.no_spawn = True; g.dev.god = True
        gr = g.growth
        h = g.hero
        return gr

    def reload_frames(left):
        settle()
        g.ammo = left
        gr.start_reload(g, left=left)
        n = 0
        while g.ammo <= 0 and n < 300:
            tick(1); n += 1
        return n / 60

    print("== 카드 패")
    ok(set(growth.pool()) == set(growth.GUN_CARDS) and not set(growth.MUTATIONS) & set(gr.open_cards()),
       f"총 카드 {len(growth.GUN_CARDS)}장만 (변이 5장 빠짐)")
    hands = []
    for _ in range(12):
        gr.level += 1
        hand = gr.deal()
        hands.append(len(hand))
        if len(set(hand)) != len(hand):
            ok(False, f"패 겹침 {hand}")
        if not hand:
            break
        gr.choice = hand; gr.freeze = 0; gr.pick(g, 0)
    ok(all(n <= 3 for n in hands), f"패 크기 {hands}")

    print("== 부품 바꿔 끼우기·손질")
    fresh()
    take("silencer")
    ok(gr.slots["muzzle"] == "silencer", "소음기 → 총구 칸")
    take("barrel")
    ok(gr.slots["muzzle"] == "barrel" and gr.taken["silencer"] == 0, "긴 총열 고르면 소음기 빠지고 바꿔 낌")
    take("barrel"); take("barrel")
    ok(gr.taken["barrel"] == 3 and "barrel" not in gr.open_cards(), f"손질 +2 뒤 더 안 나옴 (단계 {gr.taken['barrel']})")
    r = [round(base["range"] * (1 + growth.BARREL_RANGE * growth.gun_k(lv))) for lv in (1, 2, 3)]
    ok(round(weapons.WEAPONS["pistol"]["shot"]["range"]) == r[2], f"긴 총열 사거리 {base['range']:.0f}→{r} (손질 +2: {weapons.WEAPONS['pistol']['shot']['range']:.0f})")
    take("reflex")
    ok("reflex" not in gr.open_cards(), "규칙 카드는 끼우면 다시 안 나옴")
    take("laser2")
    ok(gr.slots["sight"] == "laser2" and "reflex" in gr.open_cards(), "레이저로 바꾸면 반사경이 다시 후보")

    print("== 카드별 수치")
    fresh(); take("silencer")
    ok(weapons.WEAPONS["pistol"]["shot"]["noise"] == base["noise"] * 0.5 and abs(weapons.WEAPONS["pistol"]["shot"]["range"] - base["range"] * 0.8) < .01,
       f"소음기 총소리 {base['noise']}→{weapons.WEAPONS['pistol']['shot']['noise']:.0f}, 사거리 {base['range']:.0f}→{weapons.WEAPONS['pistol']['shot']['range']:.0f}")
    fresh(); take("barrel")
    ok(abs(weapons.WEAPONS["pistol"]["shot"]["range"] - base["range"] * 1.4) < .01 and abs(weapons.WEAPONS["pistol"]["shot"]["spread_hip"] - base["spread_hip"] * .85) < .01
       and weapons.WEAPONS["pistol"]["shot"]["aim_time"] > base["aim_time"],
       f"긴 총열 사거리 x1.4 ({weapons.WEAPONS['pistol']['shot']['range']:.0f}), 퍼짐 {base['spread_hip']}→{weapons.WEAPONS['pistol']['shot']['spread_hip']:.2f}, 조준 안정 {base['aim_time']}→{weapons.WEAPONS['pistol']['shot']['aim_time']:.3f}초")
    fresh(); place()
    t0 = reload_frames(0)
    take("bigmag")
    t1 = reload_frames(0)
    ok(gr.mag() == 12 and abs(t0 - 1.2) < .03 and abs(t1 - 1.4) < .03, f"확장 탄창 7→{gr.mag()}발, 장전 {t0:.2f}→{t1:.2f}초")
    take("bigmag"); m2 = gr.mag(); take("bigmag"); m3 = gr.mag()
    ok((m2, m3) == (15, 17), f"확장 탄창 손질 +1/+2: {m2}, {m3}발")
    fresh(); place(); take("tactical")
    tl, te = reload_frames(3), reload_frames(0)
    ok(abs(tl - 0.6) < .03 and abs(te - 1.2) < .03, f"전술 장전: 남았을 때 {tl:.2f}초, 비었을 때 {te:.2f}초")
    fresh(); place(); take("dualmag")
    times = [reload_frames(0) for _ in range(4)]
    ok(times[0] > 1.1 and times[1] < .05 and times[2] > 1.1 and times[3] < .05, f"쌍탄창 장전 {[round(t, 2) for t in times]} (교대로 즉시)")
    ok(abs(h.speed_up - .95) < 1e-6, f"쌍탄창 이동 x{h.speed_up:.2f}")
    fresh(); take("laser2")
    ok(abs(weapons.WEAPONS["pistol"]["shot"]["spread_hip"] - base["spread_hip"] * .5) < .01, f"레이저 허리 퍼짐 {base['spread_hip']}→{weapons.WEAPONS['pistol']['shot']['spread_hip']:.2f}")
    place()
    calm = dummy(150, state="wander")
    far = dummy(150, 120, state="wander")
    g.aim = screen(calm.x, calm.y + 28)
    tick(2)
    ok(calm.state == "investigate" and far.state == "wander", f"레이저 점 닿은 서성이 좀비 {calm.state}, 빗겨난 좀비 {far.state}")
    g.zombies[:] = []
    fresh(); take("reflex")
    s_aim = weapons.spread_at(weapons.WEAPONS["pistol"]["shot"], 0.02)
    ok(s_aim <= .2 and weapons.WEAPONS["pistol"]["shot"]["spread_hip"] == base["spread_hip"], f"반사경: 우클릭 0.02초에 퍼짐 {s_aim:.2f}px, 허리 그대로 {weapons.WEAPONS['pistol']['shot']['spread_hip']}")
    fresh(); place(); settle(); take("burst")
    g.ammo = 7
    shots = fire_once(h.x + 200, h.y + 400, wait=90)
    ok(len(shots) == 3 and g.ammo == 4, f"점사: 한 번 눌러 {len(shots)}발, 탄 7→{g.ammo}")
    fresh(); place(); settle(); take("rapid")
    ok(gr.bloom_k() == growth.RAPID_BLOOM and gr.taken["rapid"] == 1, f"연사 개조: 자동 + 퍼짐 쌓임 x{gr.bloom_k()}")
    take("burst")
    ok(gr.slots["trigger"] == "burst" and gr.taken["rapid"] == 0, "점사로 바꾸면 연사 빠짐")

    print("== 탄 바꾸기")
    fresh(); place(); settle()
    g.ammo = 7
    g.key_down(sdl2.SDLK_e, keys)
    ok(gr.kind == "normal" and gr.reload is None and g.ammo == 7, "탄 한 종류면 E는 아무 일 없음")
    take("hollow"); take("ap")
    ok(gr.kinds == ["normal", "hollow", "ap"] and "hollow" not in gr.open_cards(), f"보급 카드로 탄 {gr.kinds}")
    z0 = g.zoom
    g.wheel(-1 if z0 != min(__import__("settings").ZOOM_STEPS) else 1)
    ok(g.zoom != z0 and gr.kind == "normal" and gr.reload is None, f"휠: 줌 {z0}→{g.zoom}, 탄 그대로 {gr.kind}")
    g.wheel(1 if g.zoom < z0 else -1)
    g.ammo = 5
    g.key_down(sdl2.SDLK_e, keys)
    ok(gr.kind == "hollow" and g.ammo == 0 and gr.reload is not None and abs(gr.reload - 1.2) < .01,
       f"E: {gr.kind}, 장전 {gr.reload:.2f}초 시작")
    settle()
    z = dummy(150)
    k = fire_once(z.x, z.y + 28, wait=5)
    st1 = z.state
    z.state = "idle"
    fire_once(z.x, z.y + 28, wait=5)
    st2 = z.state
    ok(st1 == "flinch" and st2 != "flinch" and k == ["hollow"], f"할로: 몸통 맞으면 {st1}, 3초 안 두 번째 {st2}, 빛줄기 {k}")
    tick(int(3.1 * 60)); z.state = "idle"; z.health = z.full_health
    fire_once(z.x, z.y + 28, wait=5)
    ok(z.state == "flinch", f"3초 뒤 다시 멈칫 {z.state}")
    g.zombies[:] = []
    zs = [dummy(120 + 40 * i) for i in range(3)]
    for q in zs:
        q.health = q.full_health = 999
    tick(40); settle(); fire_once(zs[0].x, zs[0].y + 28)
    ok(sum(q.health < 999 for q in zs) == 1, f"할로: 관통 못 함 {[q.health for q in zs]} {gr.kind}")
    g.key_down(sdl2.SDLK_e, keys); settle()
    ok(gr.kind == "ap", "E: 철갑탄")
    g.zombies[:] = []
    a, b = dummy(120), dummy(160)
    n = 0
    while b.alive and n < 10:
        g.ammo = 7
        fire_once(a.x, a.y + 28); n += 1
        a.health = a.full_health                   # the front one stays up: count the one behind
    ok(n == growth.AP_TORSO, f"철갑: 뒤 좀비 관통, 몸통 {n}발에 처치 ({growth.AP_TORSO})")
    hits = [kk for kk in fired[-3:]]
    ok(hits[-1] == "ap", f"철갑 빛줄기 {hits[-1]}")

    g.key_down(sdl2.SDLK_e, keys); settle()
    ok(gr.kind == "normal", f"E 한 번 더: {gr.kind} (일반→할로→철갑→일반)")

    print("== 다른 총에도 (라이플 대비: 가짜 총 표)")
    import copy
    fake = copy.deepcopy(growth._BASE[weapons.MAIN_GUN])
    fake["name"] = "시험 총"
    fake["shot"].update(mag=20, range=900.0, reload=2.0, spread_hip=10.0)
    weapons.WEAPONS["testgun"] = fake
    growth._BASE["testgun"] = copy.deepcopy(fake)
    fresh(); h.weapon = weapons.WEAPONS["testgun"]
    take("barrel"); take("bigmag")
    sh = weapons.WEAPONS["testgun"]["shot"]
    ok(gr.gun_key == "testgun" and abs(sh["range"] - 1260) < .01 and gr.mag() == 25 and abs(gr.reload_time() - 2.2) < 1e-9
       and abs(sh["spread_hip"] - 8.5) < 1e-9 and weapons.WEAPONS[weapons.MAIN_GUN]["shot"]["range"] == base["range"],
       f"시험 총(탄창 20·사거리 900·장전 2.0): 긴 총열 사거리 {sh['range']:.0f}, 퍼짐 {sh['spread_hip']:.2f}, 확장 탄창 {gr.mag()}발·장전 {gr.reload_time():.1f}초, 권총 표는 그대로")
    del weapons.WEAPONS["testgun"], growth._BASE["testgun"]

    print("FAILS:", bad if bad else "none")
    assert not bad, bad


if __name__ == "__main__":
    main()
