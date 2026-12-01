"""손맛 묶음 (2026-11-28, docs/plans/2026-11-28_손맛_묶음.md). Numbers only, hidden window.

A 반동: a shot (and a kill by the gun) never moves the view; a blow on the hero does. The gun end kicks
back in pixels; the sight opens per shot, adds up to a cap, closes again.
B 시체: 15 s then a 1 s fade, gone from the list with its own blood; 30 at most at once.
C ① last round throws the body further ② level-up slows the world, cards turn over one by one
③ crystal steps climb ④ empty click "dry" + gun shake ⑤ reload done: white ring + "reload"
⑥ the body twitches ⑦ the hush after a big fight ⑨ cases pile up to 50.
"""
import random
import sys
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import weapons; weapons.MAIN_GUN = "pistol"   # 2026-12-01: 권총 기준 점검(기본 게임은 라이플, check_weapon_swap)
import pico2d
import sdl2
from pico2d import pico2d as p2


def grab():
    from PIL import Image
    from settings import HEIGHT, WIDTH
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, s.contents.pixels, s.contents.pitch)
    tmp = str(ROOT / "tools/checks/t_juice.bmp")
    sdl2.SDL_SaveBMP(s, tmp.encode())
    img = Image.open(tmp).convert("RGB"); img.load()
    Path(tmp).unlink(); sdl2.SDL_FreeSurface(s)
    return img


def main():
    create = p2.SDL_CreateWindow
    p2.SDL_CreateWindow = lambda t, x, y, w, h, f: create(t, x, y, w, h, (f | sdl2.SDL_WINDOW_HIDDEN) & ~sdl2.SDL_WINDOW_SHOWN)
    from settings import DOT, HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    import growth
    growth.ON = True
    growth.GUN = False
    growth.MUTATION = False                          # old 8 cards + old XP (변이 시험판: check_mutation_trial)
    import hud
    import infected
    import pistol_hero as ph
    import play
    from pistol_hero import Casing, RedJacketGame
    ui.enable_blending()
    random.seed(11)
    bad = []

    def ok(cond, what):
        print(("  ok  " if cond else "  BAD ") + what)
        if not cond:
            bad.append(what)

    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()

    def fresh():
        g = RedJacketGame()
        g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
        g.used.update(a for a, _ in g.TEACH)
        return g

    def tick(g, n=1, draw=False):
        for _ in range(n):
            g.update(1 / 60, keys)
            if draw:
                pico2d.clear_canvas(); g.draw()

    def to_screen(g, x, y):
        scale = g.zoom * DOT
        return (x - g.cam[0]) * scale, HEIGHT - 1 - (y - g.cam[1]) * scale

    def zombie_at(g, x, y, health=1):
        z = infected.Zombie(g.zombie_look, x, y)
        z.health = health; z.prone = False; z.state = "idle"; z.heading = 3.14
        g.zombies.append(z)
        return z

    def shoot(g, x, y):
        g.aim = to_screen(g, x, y)
        g.hero.start_ready()
        tick(g, 14)
        g.release(*g.aim)

    # ---- A: the view stays still for shots and gun kills; a blow on the hero shakes it ----
    g = fresh(); h = g.hero
    z = zombie_at(g, h.x + 110, h.y)
    tick(g, 2)
    cam0 = tuple(g.cam)
    shoot(g, z.x, z.y + 30)
    worst = 0.
    for _ in range(40):
        tick(g, draw=True)
        worst = max(worst, g.shake, abs(g.cam[0] - cam0[0]) + abs(g.cam[1] - cam0[1]))
    ok(not z.alive, f"권총으로 처치 (좀비 {'쓰러짐' if not z.alive else '살아 있음'})")
    ok(worst == 0, f"쏠 때·총 처치 때 화면 흔들림/카메라 이동 최대 {worst:.3f} (0)")
    g.jolt("heavy", z)
    ok(g.shake == 0 and g.hitstop > 0, f"총 든 채 jolt: 흔들림 {g.shake} (0), 멈춤 {g.hitstop:.3f}s 유지")
    g.hero_hit_fx(z)
    ok(g.shake > 0 and g.shake_amp == play.HIT_SHAKE[0], f"주인공이 맞을 때 흔들림 {g.shake_amp}px {g.shake:.2f}s")

    # gun end kick in pixels: the same frame with and without the kick
    g = fresh(); h = g.hero
    g.aim = to_screen(g, h.x + 120, h.y + 22)
    h.start_ready(); tick(g, 20)
    import pixel_ui as px
    look = g.pistol_look
    pico2d.clear_canvas(); g.draw(); a = grab()
    look.kick = ph.GUN_KICK_TIME
    pico2d.clear_canvas(); g.draw(); b = grab()
    look.kick = 0.
    hx, _ = to_screen(g, h.x, h.y)
    diff = [(x, y) for x in range(int(hx) - 120, int(hx) + 140) for y in range(0, HEIGHT, 1)
            if 0 <= x < WIDTH and a.getpixel((x, y)) != b.getpixel((x, y))]
    xs = [x for x, _ in diff]
    front = sum(1 for x in xs if (x - hx) * h.facing > 0)
    ok(diff and front / len(diff) > .9, f"총 튐: 바뀐 화면 픽셀 {len(diff)}개, 총구 쪽 {front / max(1, len(diff)):.2f}"
       f" (x {min(xs, default=0) - hx:+.0f}..{max(xs, default=0) - hx:+.0f}px), 뒤로 {ph.GUN_KICK_PX} 원화px"
       f" = {ph.GUN_KICK_PX / ph.K * g.zoom * DOT / px.K:.1f} 캔버스px")
    # the sight: opens per shot, adds up, capped, closes
    rest = g.sight_size()
    g.ammo = 99
    sizes = []
    for _ in range(8):
        g.fire({"angle": 0.0}, h.weapon["shot"]); sizes.append(g.sight_size())
    tick(g, 60)
    sizes = [round(s, 1) for s in sizes]
    ok(sizes[0] > rest + 3 and sizes == sorted(sizes) and sizes[-1] == sizes[-2] and abs(g.sight_size() - rest) < 1e-9,
       f"조준점(캔버스px) 쉬는 {rest:.1f} → 한 발 {sizes[0]} → 연사 {sizes} (상한) → 1초 뒤 {g.sight_size():.1f}")
    # the sight is the stray: a bullet at the edge of the roll lands on the ticks (hip, aimed, laser)
    import growth as gw
    from settings import WIDTH as W
    real_uniform = random.uniform
    for label, bloom, aimed, laser in (("허리", 0., None, 0), ("연사", 20., None, 0), ("우클릭 조준", 20., 9., 0),
                                       ("레이저 2단계", 20., None, 2)):
        g.growth.taken["laser"] = laser; g.growth.apply(g)
        g.sight_bloom, h.aiming = bloom, aimed
        want = g.sight_size() / (W / g.view_w / px.K)      # world px at the cursor the ticks show
        ax, ay = g.mouse_world(*g.aim)
        random.uniform = lambda a, b: b                    # the widest stray
        tracers0 = len(g.effects)
        g.fire({"angle": 0.0}, h.weapon["shot"])
        random.uniform = real_uniform
        from slash_fx import Tracer
        bl = g.bullets[-1]  # 2026-12-01: 섬광이 그림이 되어 방향은 탄에서
        (x0, y0), (x1, y1) = (bl.x0, bl.y0), (bl.x0 + bl.ux * 100, bl.y0 + bl.uy * 100)
        d = hypot(ax - x0, ay - y0)
        ux, uy = (x1 - x0), (y1 - y0); L = hypot(ux, uy); ux, uy = ux / L, uy / L
        off = abs((ax - x0) * uy - (ay - y0) * ux) / max(1e-9, (ax - x0) * ux + (ay - y0) * uy) * d
        ok(abs(off - want) < 0.05 * max(1, want) or want <= ph.SIGHT_GAP / (W / g.view_w / px.K),
           f"조준점 반경 = 실제 퍼짐 [{label}]: 눈금 {want:.2f} / 가장 멀리 빗나간 탄 {off:.2f} 월드px")
    g.growth.taken["laser"] = 0; g.growth.apply(g); g.sight_bloom, h.aiming = 0., None
    import pixel_ui as px
    pico2d.clear_canvas(); g.draw(); img = grab()
    cx, cy = (round(v) for v in px.to_canvas(*g.aim))
    tick_at = img.getpixel(((cx + round(g.sight_size())) * px.K, cy * px.K))
    ok(tick_at == ph.SIGHT_C, f"조준점 눈금 그림 {tick_at} == {ph.SIGHT_C}")
    ok(getattr(g, "cursor_hidden", False) and sdl2.SDL_ShowCursor(sdl2.SDL_QUERY) == 0, "총 든 채 OS 커서 숨김, 조준점만")
    g.bag_open = True; pico2d.clear_canvas(); g.draw()
    ok(sdl2.SDL_ShowCursor(sdl2.SDL_QUERY) == 1, "가방 열면 커서 다시 보임"); g.bag_open = False
    # ⑨ cases pile up, 50 at most
    cases = [e for e in g.effects if isinstance(e, Casing)]
    for _ in range(60):
        g.fire({"angle": 0.0}, h.weapon["shot"])
    n = sum(isinstance(e, Casing) for e in g.effects)
    tick(g, 120)
    lying = sum(isinstance(e, Casing) for e in g.effects)
    spots = {(round(e.x), round(e.ground)) for e in g.effects if isinstance(e, Casing)}
    ok(len(spots) > 40, f"탄피 떨어진 자리 서로 다름: {len(spots)}/50곳")
    ok(n == ph.CASE_MAX and lying == ph.CASE_MAX, f"탄피 {n}개 쌓임, 2초 뒤에도 {lying}개 (상한 {ph.CASE_MAX})")

    # ---- ① last round throws it further; B bodies go after 15 s with their blood ----
    g = fresh(); h = g.hero
    z1 = zombie_at(g, h.x + 110, h.y)
    g.ammo = 2
    shoot(g, z1.x, z1.y + 30); tick(g, 2)
    normal = hypot(*z1.death) if not z1.alive else 0
    z2 = zombie_at(g, h.x + 110, h.y + 40)
    tick(g, 30)
    shoot(g, z2.x, z2.y + 30); tick(g, 2)
    last = hypot(*z2.death) if not z2.alive else 0
    ok(not z1.alive and not z2.alive and g.ammo == 0, f"두 마리 처치, 남은 탄 {g.ammo}")
    print(f"       쓰러질 때 밀림 속도(첫 프레임 뒤): 보통 {normal:.0f}, 마지막 한 발 {last:.0f}")
    ok(last > normal * 1.8, f"마지막 한 발 밀림 {last / max(1, normal):.2f}배 (설정 {play.LAST_SHOT_PUSH})")
    owned = sum(1 for s in g.stains if len(s) > 4 and s[4] is z1)
    loose = sum(1 for s in g.stains if len(s) < 5)
    ok(owned > 0, f"z1에 묶인 바닥 핏자국 {owned}개 (묶이지 않은 것 {loose}개)")
    # ⑥ twitch, by the drawn x
    seen = []

    class Spy:
        flash = 0.

        def draw(self, pose, t, x, y, facing, alpha=1., **kw):
            seen.append((x, alpha))
    z3 = infected.Zombie(Spy(), 100., 100.)
    z3.kill(1, 0)
    for t in (0.2, 0.6, 0.7, 1.2):
        z3.timer = t; z3.draw_body(0, 0)
    off = [round(x - 100, 2) for x, _ in seen]
    ok(off[0] == 0 and off[3] == 0 and {abs(v) for v in off[1:3]} == {infected.TWITCH_PX},
       f"꿈틀: 0.2s {off[0]}, 0.6s {off[1]}, 0.7s {off[2]}, 1.2s {off[3]} (±{infected.TWITCH_PX}px 0.55~1.05s)")
    seen.clear()
    for t in (14.9, 15.5, 16.2):
        z3.timer = t; z3.draw_body(0, 0)
    ok([round(a, 2) for _, a in seen] == [1.0, 0.5], f"시체 투명도 14.9/15.5/16.2s: {[round(a, 2) for _, a in seen]} (16.2s는 안 그림)")
    # time passes: 16.1 s
    t_kill = z1.timer
    while z1.timer < infected.CORPSE_STAY + infected.CORPSE_FADE + .05 and z1 in g.zombies:
        tick(g)
    ok(z1 not in g.zombies, f"z1 시체 {z1.timer:.2f}s 뒤 목록에서 빠짐 (15+1)")
    ok(not any(len(s) > 4 and s[4] is z1 for s in g.stains), "z1 핏자국 같이 사라짐")
    ok(sum(1 for s in g.stains if len(s) < 5) >= loose, f"묶이지 않은 핏자국은 남음 ({sum(1 for s in g.stains if len(s) < 5)})")
    # 30 at most
    g = fresh()
    for k in range(35):
        z = infected.Zombie(g.zombie_look, 200 + k * 5, 300)
        z.kill(1, 0); z.timer = k * .1
        g.zombies.append(z)
    tick(g)
    fading = sum(1 for z in g.zombies if z.timer >= infected.CORPSE_STAY)
    tick(g, 70)
    left = sum(1 for z in g.zombies if not z.alive)
    ok(fading == 5 and left == infected.CORPSE_MAX, f"시체 35개 → 오래된 {fading}개 바로 옅어지기 시작 → 1.2초 뒤 {left}개 (상한 {infected.CORPSE_MAX})")

    # ---- ④ the empty click, ⑤ the reload ----
    g = fresh(); h = g.hero; gr = g.growth
    g.aim = to_screen(g, h.x + 120, h.y + 22)
    h.start_ready(); tick(g, 20)
    g.ammo = 0
    gr.reload = 99.                                  # hold the reload back for the click
    g.sounds.played.clear()
    clicks = g.dry_clicks
    g.click(*g.aim)
    shift = g.pistol_look.gun_shift()
    ok(g.dry_clicks == clicks + 1 and "dry" in g.sounds.played and shift != 0,
       f"0발 클릭: 틱 {'dry' in g.sounds.played}, 총 흔들림 {shift} 원화px, {ph.DRY_SHAKE_TIME}s")
    gr.reload = .05
    g.sounds.played.clear()
    done = gr.reloaded
    tick(g, 1, draw=True)
    for _ in range(6):
        tick(g, 1, draw=True)
        if gr.reloaded > done:
            break
    pico2d.clear_canvas(); g.draw(); img = grab()
    rx, ry = round(g.aim[0] / px.K) + hud.RING_X, round(g.aim[1] / px.K) + hud.RING_Y
    white = sum(img.getpixel((min(WIDTH - 1, (rx + dx) * px.K), min(HEIGHT - 1, (ry + dy) * px.K))) == hud.RING_FLASH_C
                for dx in range(-hud.RING_R, hud.RING_R + 1) for dy in range(-hud.RING_R, hud.RING_R + 1))
    ok(gr.reloaded == done + 1 and "reload" in g.sounds.played and white > 20,
       f"장전 완료: 철컥 {'reload' in g.sounds.played}, 하얀 원 픽셀 {white}개 ({hud.RING_FLASH}s)")
    tick(g, 12, draw=True)
    pico2d.clear_canvas(); g.draw(); img = grab()
    white2 = sum(img.getpixel((min(WIDTH - 1, (rx + dx) * px.K), min(HEIGHT - 1, (ry + dy) * px.K))) == hud.RING_FLASH_C
                 for dx in range(-hud.RING_R, hud.RING_R + 1) for dy in range(-hud.RING_R, hud.RING_R + 1))
    ok(white2 == 0, f"0.2초 뒤 하얀 원 {white2}개 (사라짐)")

    # ---- ② level-up: slow, light, cards one by one ----
    g = fresh(); h = g.hero; gr = g.growth
    gr.xp = gr.need()
    tick(g)
    c0 = g.clock; tick(g); slow = g.clock - c0
    ok(gr.freeze > 0 and abs(slow - ph.LEVEL_SLOW / 60) < 1e-6, f"레벨업 빛 동안 세상 시간 {slow * 60:.2f}배 ({ph.LEVEL_SLOW})")
    while gr.freeze > 0:
        tick(g)
    turns = []
    for _ in range(int(growth.BENCH_INTRO * 60) + 3):
        turns.append(tuple(round(gr.card_turn(i), 2) for i in range(len(gr.choice))))
        tick(g, draw=True)
    first_face = [next((k for k, t in enumerate(turns) if t[i] >= 1), None) for i in range(len(gr.choice))]
    ok(len(gr.choice) == 3 and first_face == sorted(first_face) and len(set(first_face)) == 3,
       f"부품 3개가 하나씩 놓임: 앞면 되는 프레임 {first_face}")
    gr.pick(g, 0)

    # ---- ③ crystals: the stair ----
    g = fresh(); h = g.hero; gr = g.growth
    for k in range(5):
        gr.crystals.append(growth.Crystal(h.x, h.y + 6)); tick(g, 6)
    tick(g, 60)
    gr.crystals.append(growth.Crystal(h.x, h.y + 6)); tick(g, 3)
    ok(gr.chain_log[-6:] == [0, 1, 2, 3, 4, 0], f"결정 연속 먹기 음 계단 {gr.chain_log[-6:]} (쉬면 0부터)")
    ok(all(g.sounds.has(f"crystal_{i}") for i in range(growth.CHAIN_STEPS)) or not g.sounds.wavs,
       "crystal_0..5 소리 파일 있음")

    # ---- ⑦ the hush ----
    g = fresh()
    g.kill_times[:] = [g.clock - 2 + k * .3 for k in range(5)]
    tick(g, 30)
    mid = g.hush_share
    tick(g, int((ph.HUSH_TIME + ph.HUSH_BACK) * 60) + 30)
    ok(abs(mid - ph.HUSH_LEVEL) < 1e-6 and g.hush_share == 1.0,
       f"큰 싸움(5마리/2초) 뒤 바람 소리 {mid:.2f} (={ph.HUSH_LEVEL}) → {ph.HUSH_TIME + ph.HUSH_BACK}초 뒤 {g.hush_share}")
    g.kill_times[:] = [g.clock - 3, g.clock - 1]
    tick(g, 60)
    ok(g.hush_share == 1.0, f"두 마리만 처치: 정적 없음 ({g.hush_share})")

    # ---- knockback by part (2026-11-28 "몸을 맞으면 넉백을 조금? … 머리를 맞으면 넉백 조금더") ----
    def knock(part, health):
        g = fresh(); h = g.hero
        z = zombie_at(g, h.x + 110, h.y, health)
        z.state = "chase"; z.seen_time = 9.
        x0 = z.x
        g.ammo = 99
        g.aim = to_screen(g, z.x, z.y + (41.5 if part == "head" else 17.5))
        g.sight_bloom = 0.
        h.start_ready(); tick(g, 14)
        x0 = z.x
        g.release(*g.aim)
        stop, far, hit, z.v_dead = 0., 0., None, 0.
        for _ in range(60):
            alive = z.alive
            tick(g)
            if alive and not z.alive:
                z.v_dead = hypot(*z.death)              # the slide it falls with (first frame)
            if z.state == "flinch" and hit is None:
                hit = z.timer + 1 / 60                  # read one frame after the shot
            if hit is not None and z.state == "flinch":
                stop += 1 / 60
            far = max(far, z.x - x0)
            if hit is not None and z.state != "flinch":
                break
        return far, hit, z
    tf, ts, _ = knock("torso", 999)
    hf, hs, _ = knock("head", 999)
    ok(1.5 <= tf <= 3.5 and abs(ts - infected.GUN_TORSO_STOP) < .02,
       f"몸통 명중(안 죽음): {tf:.1f}px 밀림, 멈칫 {ts:.2f}s (2~3px, {infected.GUN_TORSO_STOP}s)")
    ok(5 <= hf <= 8.5 and abs(hs - infected.GUN_HEAD_STOP) < .02 and hf > tf,
       f"머리 명중(안 죽음): {hf:.1f}px 밀림, 멈칫 {hs:.2f}s (6~8px, {infected.GUN_HEAD_STOP}s)")
    _, _, zt = knock("torso", 0.5)
    _, _, zh = knock("head", 0.5)
    vt, vh = zt.v_dead, zh.v_dead
    ok(not zt.alive and not zh.alive and vh > vt * 1.3,
       f"처치 밀림 속도: 몸통 {vt:.0f}, 머리 {vh:.0f} ({vh / max(1, vt):.2f}배, 설정 {infected.HEAD_KILL_PUSH})")

    # ---- 2026-11-28 손맛 3개: bullet hit spray, the hero struck, the health bar ----
    from slash_fx import BLOOD_INFECTED, Blood
    for part, up in (("torso", 17.5), ("head", 41.5)):
        g = fresh(); h = g.hero
        z = zombie_at(g, h.x + 110, h.y, 999)
        g.aim = to_screen(g, z.x, z.y + up)
        g.sight_bloom = 0.; g.ammo = 99
        n0 = len(g.effects)
        g.fire({"angle": 0.0}, h.weapon["shot"])
        spray = [e for e in g.effects[n0:] if isinstance(e, Blood)]
        lo, hi = next((lo, hi) for p, lo, hi in __import__("weapons").PARTS if p == part)
        hz, hup = g.last_hit_fx
        heights = [d[4] for e in spray for d in e.drops]
        ahead = sum(1 for e in spray for d in e.drops if d[2] > 0) / max(1, len(heights))
        bits = [e for e in spray if e.colour == BLOOD_INFECTED[1]]
        ok(hz is z and lo <= hup < hi and len(spray) == 2 and abs(sum(heights) / len(heights) - hup) < 3
           and ahead > .9 and bits and max(d[5] for d in bits[0].drops) >= 2
           and all(e.colors is BLOOD_INFECTED and e.owner is z for e in spray),
           f"총 맞은 자리 피 [{part}]: 높이 발+{hup:.1f} (부위 {lo}~{hi}), 방울 {len(heights)}개 평균 높이 {sum(heights) / len(heights):.1f},"
           f" 쏜 방향 {ahead:.2f}, 살점 {len(bits[0].drops) if bits else 0}개(검녹색·2~3px)")
    # the hero struck: "윽", the drawing sways off the blow 0.1 s, the red edge
    g = fresh(); h = g.hero
    g.sounds.played.clear()
    g.hero_struck(h.x + 30, h.y)
    ok("ugh" in g.sounds.played and h.sway[0] < 0 and abs(hypot(*h.sway) - play.HERO_SWAY_PX) < 1.5
       and h.sway_t == play.HERO_SWAY_TIME and g.sounds.has("ugh"),
       f"주인공 맞음: '윽' {'ugh' in g.sounds.played}, 휘청 {h.sway[0]:+.1f},{h.sway[1]:+.1f} 월드px(맞은 반대쪽) {h.sway_t}s")
    tick(g, 7)
    ok(h.sway_t == 0, f"0.1초 뒤 휘청 끝 ({h.sway_t:.3f})")
    pico2d.clear_canvas(); g.draw(); a = grab()
    g.hurt_flash = .25
    pico2d.clear_canvas(); g.draw(); b = grab()
    edge = sum(a.getpixel((x, y)) != b.getpixel((x, y)) for x in range(0, WIDTH, 4) for y in (2, 6, HEIGHT - 3))
    mid = sum(a.getpixel((x, HEIGHT // 2)) != b.getpixel((x, HEIGHT // 2)) for x in range(WIDTH // 3, 2 * WIDTH // 3, 4))
    ok(edge > 50 and mid == 0, f"맞을 때 화면 가장자리 붉은 번쩍(기존 hurt_flash 0.25s): 가장자리 바뀐 점 {edge}, 가운데 {mid}")
    # the health bar: shakes, white held 0.5 s, then drains slowly
    g = fresh(); h = g.hero
    h.hp = 100.; hud.health_shares(g)
    h.hp = 60.
    shakes, trails = [], []
    for f in range(90):
        g.clock += 1 / 60
        s, t = hud.health_shares(g); shakes.append(hud.health_shake(g)); trails.append(round(t, 3))
        if f == 0:
            ok(abs(s - .6) < 1e-9, f"맞으면 빨간 바 바로 새 값 {s:.2f}")
    held = sum(1 for t in trails if t >= .999)
    ok(any(shakes[:12]) and not any(shakes[14:]) and 28 <= held <= 31 and .6 < trails[40] < 1 and abs(trails[-1] - .6) < 1e-6,
       f"체력바: 흔들림 {sum(1 for s in shakes if s)}프레임(0.2초), 하얀 부분 {held}프레임 유지(0.5초) → 0.7초 {trails[40]:.2f} → 1.5초 {trails[-1]:.2f} (실제 0.60)")
    # bleeding is not merged into the blow's white: a blow 100 -> 60, then bleeding 1.5 %/s
    g = fresh(); h = g.hero
    h.hp = 100.; hud.health_shares(g)
    h.hp = 60.; g.clock += 1 / 60; hud.health_shares(g)
    log = []
    for f in range(int(6 * 60)):
        g.clock += 1 / 60; h.hp -= 1.5 / 60
        hud.health_shares(g)
        blow = [p for p in g.hp_ghosts if p[3] == "blow"]
        bleed = [p for p in g.hp_ghosts if p[3] == "bleed"]
        log.append((f / 60, round(blow[0][1], 3) if blow else None, len(bleed), sum(hud.health_shake(g) != 0 for _ in [0])))
    first = next((t for t, _, n, _ in log if n), None)
    during = next((b for t, b, n, _ in log if n), None)
    spans, run = [], 0
    for _, _, n, _ in log:
        if n:
            run += 1
        elif run:
            spans.append(run); run = 0
    shook = sum(s for t, _, _, s in log if t > .3)
    ok(first is not None and during is not None and during > .9 and spans and all(18 <= s <= 22 for s in spans)
       and len(spans) >= 1 and shook == 0,
       f"출혈 따로: 첫 칸 {first:.2f}초에 하얗게(그때 맞은 잔상 위끝 {during}), 출혈 잔상 {len(spans)}번 각 {spans}프레임(0.35초), 출혈로 흔들림 {shook}")
    h.hp = 100.; g.clock += 2; hud.health_shares(g); g.clock += 1; hud.health_shares(g)
    h.hp = 60.; g.clock += .1
    pico2d.clear_canvas(); g.draw(); img = grab()
    whites = sum(1 for x in range(0, WIDTH // 3) for y in range(0, 120) if img.getpixel((x, y)) == hud.HP_TRAIL_C)   # 2026-12-01 몸 틀 왼쪽 위
    ok(whites > 0, f"하얀 깎인 칸 그림 {whites}점")

    # ---- 2026-11-29: the bullet seen flying, the spread an angle (farther = more) ----
    g = fresh(); h = g.hero
    g.aim = to_screen(g, h.x + 200, h.y + 22); g.ammo = 99; g.sight_bloom = 0.
    g.fire({"angle": 0.0}, h.weapon["shot"])
    b = g.bullets[-1] if g.bullets else None
    frames, heads = 0, []
    while g.bullets and frames < 60:
        tick(g, draw=True); frames += 1
        if g.bullets:
            heads.append(round(g.bullets[-1].segment()[1][0] - b.x0))
    ok(b is not None and not g.bullets and 3 <= frames <= 22 and heads == sorted(heads)   # 2026-11-29 range 630: ~16 frames
       and abs(max(heads) - b.length * b.ux) < 2,
       f"총알 빛줄기: 생김 → {frames}프레임({frames / 60:.2f}초)에 사라짐, 머리 위치 {heads[:4]}… 끝 {b.length:.0f}px")
    g = fresh(); h = g.hero
    g.aim = to_screen(g, h.x + 200, h.y + 22); g.ammo = 99
    pico2d.clear_canvas(); g.draw(); a = grab()
    g.fire({"angle": 0.0}, h.weapon["shot"])
    g.bullets[-1].dist = 120.
    pico2d.clear_canvas(); g.draw(); bimg = grab()
    lit = sum(1 for x in range(0, WIDTH, 2) for y in range(0, HEIGHT, 2) if bimg.getpixel((x, y)) == ph.BULLET_HEAD)
    ok(lit > 0, f"총알 그림 {lit}점 (색 {ph.BULLET_HEAD}, 바이블 불빛)")
    # distance: the real widest stray and the sight's radius, at 100 / 200 / 300 px
    import pixel_ui as px
    from settings import WIDTH as W
    real_uniform = random.uniform
    from slash_fx import Tracer
    rows = []
    for d in (100, 150, 200, 300):
        g = fresh(); h = g.hero; g.ammo = 99; g.sight_bloom = 0.
        ox, oy = g.pistol_look.firing_muzzle(h)
        g.aim = to_screen(g, ox + d, oy)
        reach = g.cursor_reach()
        want = g.sight_size() / (W / g.view_w / px.K)
        base = g.spread_now()                                   # before the shot adds its bloom
        random.uniform = lambda lo, hi: hi
        g.fire({"angle": 0.0}, h.weapon["shot"])
        random.uniform = real_uniform
        bl = g.bullets[-1]  # 2026-12-01: 섬광이 그림이 되어 방향은 탄에서
        (x0, y0), (x1, y1) = (bl.x0, bl.y0), (bl.x0 + bl.ux * 100, bl.y0 + bl.uy * 100)
        ax, ay = g.mouse_world(*g.aim)
        ux, uy = x1 - x0, y1 - y0; L = hypot(ux, uy); ux, uy = ux / L, uy / L
        off = abs((ax - x0) * uy - (ay - y0) * ux) / max(1e-9, (ax - x0) * ux + (ay - y0) * uy) * hypot(ax - x0, ay - y0)
        rows.append((d, round(reach), round(want, 2), round(off, 2), round(base, 2)))
    print("       거리별 (커서 거리, 눈금 반경, 가장 멀리 빗나간 탄, 기준 퍼짐 at 150):", rows)
    ok(all(abs(r[2] - r[3]) < .05 * max(1, r[3]) or r[2] * (W / g.view_w / px.K) <= ph.SIGHT_GAP + 1e-6 for r in rows)
       and rows[0][3] < rows[2][3] < rows[3][3] and abs(rows[1][3] - rows[1][4]) < .1,
       f"거리 100/200/300 퍼짐 = 눈금: {[(r[0], r[3]) for r in rows if r[0] != 150]}, 150px에서 {rows[1][3]} (예전 커서 퍼짐 {rows[1][4]})")

    print("check_juice_pack:", "OK" if not bad else f"{len(bad)} BAD: {bad}")
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
