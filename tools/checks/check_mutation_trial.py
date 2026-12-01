"""변이 카드 시험판 (2026-11-29, src/growth.py MUTATIONS): 카드 5장의 발동 조건과 수치, 결정 30초 소멸,
같은 카드 중복 없음. Numbers only (hidden window, sound off via run_hidden). Fails on a number off.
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
    import condition
    from infected import Zombie
    growth.ON = True
    growth.GUN = False
    growth.MUTATION = True
    from pistol_hero import RedJacketGame
    import play
    ui.enable_blending()
    random.seed(5)
    import pistol_hero
    fired = []
    real_bullet = pistol_hero.Bullet.__init__

    def sniff(self, *a, **k):
        real_bullet(self, *a, **k); fired.append(self.kind)
    pistol_hero.Bullet.__init__ = sniff
    g = RedJacketGame()
    g.fired_kinds = fired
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

    def dummy(dx, dy=0.):
        z = Zombie(g.zombie_look, h.x + dx, h.y + dy)
        z.prone = False; z.state = "idle"; z.heading = 0; z.turn_in = 99
        z.update = lambda *a, **k: None
        g.zombies.append(z)
        return z

    def fire_once(tx, ty):
        sx, sy = screen(tx, ty)
        g.aim = (sx, sy)
        n0 = len(g.fired_kinds)
        g.press(sx, sy); tick(1)
        g.release(sx, sy); tick(40)
        return g.fired_kinds[n0] if len(g.fired_kinds) > n0 else None

    def settle():
        while gr.reload is not None or g.ammo <= 0:
            tick(1)

    def clear():
        for k in growth.MUTATIONS:
            gr.taken[k] = 0
        gr.adren = 0.; gr.echo = 0
        gr.apply(g)

    real_update = play.Game.update

    def blow():
        """One blow through the game's own update (the hp loss and hurt the zombie's hit gives)."""
        def hit_once(self, dt, k):
            real_update(self, dt, k)
            self.hero.hp -= condition.BLOW_DAMAGE
            self.hero.hurt = play.HURT_INVULNERABLE
        play.Game.update = hit_once
        try:
            tick(1)
        finally:
            play.Game.update = real_update

    def walk_1s():
        place(); h.facing = 1
        x0 = h.x
        keys[sdl2.SDL_SCANCODE_D] = 1
        tick(60)
        keys[sdl2.SDL_SCANCODE_D] = 0
        return h.x - x0

    print("== 결정·레벨 간격")
    ok(growth.CRYSTAL_LIFE == 30 and growth.CRYSTAL_BLINK == 5, "결정 수명 30초, 마지막 5초 깜빡임")
    c = growth.Crystal(h.x + 400, h.y); c.vx = c.vy = 0
    gr.crystals = [c]
    c.age = 29.9; tick(1)
    alive_299 = c in gr.crystals
    tick(30)
    ok(alive_299 and c not in gr.crystals, f"29.9초 남아 있음 {alive_299}, 30초 지나 사라짐 {c not in gr.crystals}")
    drawn = []
    real_rect = pico2d.draw_rectangle
    pico2d.draw_rectangle = lambda *a, **k: drawn.append(1)
    try:
        def shown(age):
            drawn.clear(); c.age = age; gr.crystals = [c]; gr.draw_ground(g.cam[0], g.cam[1]); return bool(drawn)
        early = all(shown(a) for a in (24.0, 24.07, 24.2, 24.9))
        late = [shown(25.0 + k / 16) for k in range(16)]
    finally:
        pico2d.draw_rectangle = real_rect
    gr.crystals = []
    ok(early and not all(late) and any(late), f"25초 전 계속 보임 {early}, 25초부터 깜빡임 (보임 {sum(late)}/16)")
    need = [growth.TRIAL_XP_FIRST + growth.TRIAL_XP_STEP * k for k in range(5)]
    ok(sum(need) <= 40, f"5장 보는 데 결정 {need} = {sum(need)}개 (6분 안)")

    print("== 같은 카드 중복 없음")
    sizes, seen = [], []
    for _ in range(6):
        gr.level += 1
        hand = gr.deal()
        sizes.append(len(hand))
        ok(len(set(hand)) == len(hand) and not set(hand) & set(seen), f"패 {hand}: 겹침 없음")
        if hand:
            gr.choice = hand; gr.freeze = 0
            gr.pick(g, 0); seen.append(hand[0])
    ok(sizes == [3, 3, 3, 2, 1, 0] and sorted(seen) == sorted(growth.MUTATIONS), f"남은 카드 수대로 {sizes}, 다 고름 {seen}")
    ok(all(k not in growth.CARDS_OLD for k in seen), "옛 카드 8장은 나오지 않음 (MUTATION=False면 되돌림)")
    growth.MUTATION = False
    old = gr.deal()
    growth.GUN = False
    growth.MUTATION = True
    ok(old and all(k in growth.CARDS_OLD for k in old), f"스위치 끄면 옛 카드 {old}")
    gr.level = 0; gr.picked = []
    clear()

    print("== 1. 마지막 한 발")
    g.zombies[:] = []; place(); settle()
    gr.taken["last"] = 1; gr.apply(g)
    z = dummy(150)
    g.ammo = 3
    fire_once(z.x, z.y + 28)
    ok(z.alive, f"마지막 탄 아니면 몸통 한 발에 안 죽음 (체력 {z.health:.1f}/{z.full_health:.1f})")
    g.zombies[:] = []; z = dummy(150)
    g.ammo = 1
    ok(g.ammo == 1 and gr.has("last"), "탄 1발: 조준점 붉게 깜빡임 조건")
    sx, sy = screen(z.x, z.y + 28); g.aim = (sx, sy)
    g.press(sx, sy); tick(20)
    kind = g.fired_kinds[-1] if g.fired_kinds else None
    g.release(sx, sy); tick(40)
    ok(not z.alive, "마지막 탄: 몸통 한 발에 처치")
    ok(kind == "last", f"빛줄기 굵게 ({kind})")
    g.zombies[:] = []; clear(); settle()
    z = dummy(150); g.ammo = 1
    fire_once(z.x, z.y + 28)
    ok(z.alive, "카드 없으면 마지막 탄도 몸통 한 발에 안 죽음")

    print("== 2. 아드레날린")
    g.zombies[:] = []; clear(); settle()
    gr.taken["adren"] = 1; gr.apply(g)
    g.dev.god = False; h.hp = 100.; place()
    plain = walk_1s()
    blow()
    ok(abs(gr.adren - growth.ADREN_TIME) < 0.05, f"맞으면 아드레날린 {gr.adren:.2f}초")
    g.ammo = 0
    frames = 0
    while g.ammo <= 0 and frames < 120:
        tick(1); frames += 1
    ok(frames <= 2, f"아드레날린 중 장전 {frames / 60:.3f}초 (0)")
    fast = walk_1s()
    ok(abs(fast / plain - 1.2) < 0.03, f"이동 {plain:.0f}→{fast:.0f}px (x{fast / plain:.2f})")
    tick(int(2.0 * 60))
    ok(gr.adren == 0 and abs(h.speed_up - 1.0) < 1e-6, f"3초 뒤 끝남 (속도 x{h.speed_up:.2f})")
    g.ammo = 0
    frames = 0
    while g.ammo <= 0 and frames < 200:
        tick(1); frames += 1
    ok(abs(frames / 60 - 1.2) < 0.05, f"끝난 뒤 장전 {frames / 60:.2f}초 (1.2)")
    h.hp = 100.; g.dev.god = True

    print("== 3. 처형")
    g.zombies[:] = []; clear(); place()
    gr.taken["exec"] = 1
    victim = dummy(30); near = dummy(30 + 50); far = dummy(30 + 90)
    g.hitstop = 0.
    n_fx = len(g.effects)
    g.on_kill(victim, None, victim.x, victim.y + 30, h.x, h.y + 30)
    ok(near.state == "stagger" and far.state != "stagger", f"칼 처치: 50px {near.state}, 90px {far.state} (60px 안만 비틀)")
    ok(g.hitstop >= 0.05, f"멈춤 {g.hitstop:.3f}초 (0.05)")
    ok(len(g.effects) - n_fx >= 8, f"피 {len(g.effects) - n_fx}방향")
    near.state = "idle"
    g.on_kill(victim, {"shot": 1}, victim.x, victim.y + 30, h.x, h.y + 30)
    ok(near.state == "idle", "총 처치는 처형 아님")

    print("== 4. 피의 대가")
    g.zombies[:] = []; clear(); settle(); place()
    gr.taken["price"] = 1; gr.apply(g)
    z = dummy(150)
    g.ammo = 7
    shots = 0
    while z.alive and shots < 6:
        fire_once(z.x, z.y + 28); shots += 1
    ok(shots == 3, f"몸통 {shots}발에 처치 (3)")
    g.dev.god = False; h.hp = 100.; place(); g.zombies[:] = []
    blow()
    ok(abs((100 - h.hp) - 21) < 0.01, f"받는 피해 {100 - h.hp:.1f}% (21)")
    h.hp = 100.; g.dev.god = True
    clear()
    ok(g.hero.weapon["shot"]["torso_hits"] == 4, "카드 빼면 몸통 4발로 돌아옴")

    print("== 5. 메아리 탄")
    g.zombies[:] = []; clear(); place(); settle()
    gr.taken["echo"] = 1; gr.apply(g)
    g.ammo = 0
    while g.ammo <= 0:
        tick(1)
    ok(gr.echo == 3, f"장전 직후 메아리 {gr.echo}발")
    zs = [dummy(120 + 40 * k) for k in range(4)]
    hits, kinds = [], []
    for n in range(4):
        for z in zs:
            z.health = z.full_health = 999
        kinds.append(fire_once(h.x + 400, h.y + 28))
        hits.append(sum(z.health < 999 for z in zs))
    ok(hits[:3] == [4, 4, 4] and hits[3] == 1, f"한 줄 4마리 맞은 수 {hits} (4,4,4,1)")
    ok(kinds[:3] == ["echo"] * 3, f"첫 3발 초록 빛줄기 {kinds[:3]}")

    print("FAILS:", bad if bad else "none")
    assert not bad, bad


if __name__ == "__main__":
    main()
