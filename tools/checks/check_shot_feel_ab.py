"""사격 손맛 A/B 시험 점검 (2026-12-01, docs/plans/2026-12-01_사격손맛_AB.md). 숨긴 창, 소리 끔.

A = 총 끝만 반동, B = 작은 반동 + 같은 프레임의 총 끝 섬광·탄피·발사음·명중 튐·조준점 벌어짐.
모드마다 새 프로세스(SHOT_FEEL=A/B, 기본=빈 값)로 돌려 같은 캐릭터·배경·무기 규칙에서 잰다:
- 섬광 픽셀(섬광 효과를 빼고 다시 그린 화면과의 차이)의 무게중심 ~ 총구 거리, 주인공/좀비 상자를 가리는 픽셀
- 신호별 시작 프레임(탄·섬광·탄피·소리·조준점·명중), 확대 2·3·4 × 낮/밤 × 오른/왼쪽
- 소음기(작은 섬광, 작은 소리), 빈 탄창(섬광 없음), 장전 중(발사 없음), 이동 사격(보행 위상 계속)
- 피해·탄약: 몸통 맞은 좀비 체력 감소가 A/B/기본 모두 같음
캡처: docs/planning/shot_feel_ab/<mode>_z<zoom>_<day|night>_<R|L>_f<n>.png, 숫자: result.json
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/planning/shot_feel_ab"
MODES = ("", "A", "B")


def grab():
    from PIL import Image
    import sdl2
    from pico2d import pico2d as canvas
    from settings import HEIGHT, WIDTH
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    sdl2.SDL_RenderReadPixels(canvas.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, s.contents.pixels, s.contents.pitch)
    tmp = OUT / f"t_{os.getpid()}.bmp"
    sdl2.SDL_SaveBMP(s, str(tmp).encode())
    img = Image.open(tmp).convert("RGB")
    img.load()
    tmp.unlink()
    sdl2.SDL_FreeSurface(s)
    return img


def child(mode):
    sys.path.insert(0, str(ROOT / "src"))
    import weapons; weapons.MAIN_GUN = "pistol"   # 2026-12-01: 권총 기준 점검(기본 게임은 라이플, check_weapon_swap)
    import pico2d
    import sdl2
    from pico2d import pico2d as p2
    create = p2.SDL_CreateWindow
    p2.SDL_CreateWindow = lambda t, x, y, w, h, f: create(t, x, y, w, h, (f | sdl2.SDL_WINDOW_HIDDEN) & ~sdl2.SDL_WINDOW_SHOWN)
    from settings import DOT, HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    import pistol_hero as ph
    from infected import Zombie
    from slash_fx import Blood, Spark, Tracer
    assert ph.SHOT_FEEL == mode, (ph.SHOT_FEEL, mode)
    ui.enable_blending()
    g = ph.RedJacketGame()
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
    g.used.update(a for a, _ in g.TEACH)
    h = g.hero
    played = []
    real_play = g.sounds.play
    g.sounds.play = lambda name, vol=1., *a, **k: (played.append((frame[0], name, round(vol, 2))), real_play(name, vol, *a, **k))[1]
    frame = [0]
    import vfx_sprites
    FLASH = (ph.MuzzleFlash, Tracer, Spark)

    def is_flash(e):   # 2026-12-01 기본 = 화염·연기 그림 (명중 피 그림은 섬광 아님)
        return isinstance(e, FLASH) or (isinstance(e, vfx_sprites.Fx) and e.prefix.startswith(('flash', 'smoke')))

    def tick(n=1):
        for _ in range(n):
            g.update(1 / 60, keys)
            frame[0] += 1
            pico2d.clear_canvas(); g.draw()

    def screen(wx, wy):
        k = g.zoom * DOT
        return (wx - g.cam[0]) * k, HEIGHT - 1 - (wy - g.cam[1]) * k

    def box(x, y, w=13, top=38):
        (l, t), (r, b) = screen(x - w, y + top), screen(x + w, y)
        return round(l), round(t), round(r), round(b)

    def dummy(dx):
        z = Zombie(g.zombie_look, h.x + dx, h.y)
        z.prone = False; z.state = "idle"; z.heading = 0; z.turn_in = 99
        z.update = lambda *a, **k: None
        z.health = z.full_health = 999
        g.zombies.append(z)
        return z

    def setup(zoom, hour, side):
        while g.zoom != zoom:
            g.wheel(1 if g.zoom < zoom else -1)
        g.daylight.hour = hour
        g.zombies[:] = []; g.effects[:] = []; g.bullets[:] = []
        h.x, h.y = 500., 560.
        h.slash = None; h.slash_cooldown = 0
        g.cam = [h.x - g.view_w / 2, h.y - g.view_h / 2]; g.clamp_camera()
        g.ammo = 7; g.sight_bloom = 0.
        z = dummy(110 * side)
        g.aim = screen(z.x, z.y + 22)
        tick(40)
        return z

    def shoot(z):
        """Fires once; per frame which signals are up. Returns (rows, shot_frame, picture data)."""
        ammo0, hp0, bloom0, played[:] = g.ammo, z.health, g.sight_bloom, []
        cases0 = sum(isinstance(e, ph.Casing) for e in g.effects)
        g.release(*g.aim)
        rows, start = [], None
        for i in range(8):
            tick()
            if start is None and g.ammo < ammo0:
                start = frame[0]
            rows.append({
                "f": frame[0],
                "bullet": len(g.bullets) > 0,
                "flash": any(is_flash(e) for e in g.effects),
                "case": sum(isinstance(e, ph.Casing) for e in g.effects) > cases0,
                "sound": any(p[1] == "shot" for p in played),
                "sight": g.sight_bloom > bloom0 + .1 or (start is not None and g.sight_bloom > 0 and bloom0 == 0),
                "hit": any(isinstance(e, (ph.HitPop, Blood)) for e in g.effects),
                "kick": g.pistol_look.gun_shift() != 0,
                "hp": z.health,
            })
        return rows, start, hp0 - z.health

    def first(rows, key):
        return next((r["f"] for r in rows if r[key]), None)

    def flash_pixels(z):
        """Pixels the flash effects add this frame, by redrawing without them."""
        with_fx = grab()
        keep = list(g.effects)
        g.effects[:] = [e for e in keep if not is_flash(e)]
        pico2d.clear_canvas(); g.draw()
        without = grab()
        g.effects[:] = keep
        pico2d.clear_canvas(); g.draw()
        a, b = with_fx.load(), without.load()
        pts = [(x, y) for y in range(HEIGHT) for x in range(0, WIDTH) if a[x, y] != b[x, y]]
        return with_fx, pts

    res = {"mode": mode or "default", "cases": []}
    OUT.mkdir(parents=True, exist_ok=True)
    for zoom in (2, 3, 4):
        for hour, light in ((13, "day"), (1, "night")):
            for side, lr in ((1, "R"), (-1, "L")):
                z = setup(zoom, hour, side)
                # the shot: stop right after the frame it goes, measure the flash there
                ammo0 = g.ammo
                g.release(*g.aim)
                n = 0
                while g.ammo == ammo0 and n < 30:
                    tick(); n += 1
                mx, my = screen(*g.pistol_look.firing_muzzle(h))
                img, pts = flash_pixels(z)
                hb, zb = box(h.x, h.y), box(z.x, z.y)
                inside = lambda b, p: b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]
                cx = sum(p[0] for p in pts) / len(pts) if pts else None
                cy = sum(p[1] for p in pts) / len(pts) if pts else None
                far = max((((p[0] - mx) ** 2 + (p[1] - my) ** 2) ** .5 for p in pts), default=0)
                case = {"zoom": zoom, "light": light, "side": lr, "flash_px": len(pts),
                        "flash_center_to_muzzle": round(((cx - mx) ** 2 + (cy - my) ** 2) ** .5, 1) if pts else None,
                        "flash_reach_px": round(far, 1),
                        "flash_on_hero_px": sum(inside(hb, p) for p in pts),
                        "flash_on_zombie_px": sum(inside(zb, p) for p in pts),
                        "hero_box_px": (hb[2] - hb[0]) * (hb[3] - hb[1])}
                tag = f"{res['mode']}_z{zoom}_{light}_{lr}"
                cxm, cym = round(mx), round(my)
                img.crop((cxm - 60 * zoom, cym - 35 * zoom, cxm + 60 * zoom, cym + 35 * zoom)).save(OUT / f"{tag}_f1.png")
                # the same shot again for the per-frame timeline (sync)
                z = setup(zoom, hour, side)
                rows, start, dmg = shoot(z)
                case.update({"start": start, "damage": round(dmg, 3),
                             **{k: (first(rows, k) - start if start and first(rows, k) else None)
                                for k in ("bullet", "flash", "case", "sound", "sight", "hit", "kick")}})
                res["cases"].append(case)
    # 소음기
    z = setup(3, 13, 1)
    import growth
    was_grow, was_gun, growth.GUN = g.growth, growth.GUN, True
    g.growth = growth.Growth()
    g.growth.has = lambda k: k == "silencer"
    rows, start, _ = shoot(z)
    res["silencer"] = {"sound": [p for p in played if p[1] == "shot"], "flash_frames": sum(r["flash"] for r in rows)}
    g.growth, growth.GUN = was_grow, was_gun
    grow = g.growth
    # 빈 탄창
    z = setup(3, 13, 1); g.ammo = 0
    rows, start, dmg = shoot(z)
    res["empty"] = {"fired": start is not None, "flash": any(r["flash"] for r in rows), "case": any(r["case"] for r in rows), "damage": dmg}
    # 장전 중
    z = setup(3, 13, 1)
    was_grow, was_gun, growth.GUN = g.growth, growth.GUN, True
    g.growth = growth.Growth()
    g.growth.start_reload(g)
    rows, start, dmg = shoot(z)
    res["reload"] = {"fired": start is not None, "flash": any(r["flash"] for r in rows), "damage": dmg,
                     "reloading_seen": g.growth.reload is not None}
    g.growth, growth.GUN = was_grow, was_gun
    # 이동 사격: 걷는 중 발사, 다리 그림과 위상이 계속 바뀜
    z = setup(3, 13, 1)
    keys[sdl2.SDL_SCANCODE_W] = 1
    tick(30)
    phases, sprites = [], []
    g.release(*g.aim)
    for _ in range(14):
        tick()
        phases.append(round(g.pistol_look.phase, 3)); sprites.append(g.pistol_look.sprite)
    keys[sdl2.SDL_SCANCODE_W] = 0
    res["moving"] = {"phases_distinct": len(set(phases)), "sprites": sorted(set(sprites)),
                     "phase_stalled_frames": sum(a == b for a, b in zip(phases, phases[1:]))}
    print(json.dumps(res, ensure_ascii=False))


def main():
    results = {}
    for mode in MODES:
        env = dict(os.environ, SHOT_FEEL=mode, SDL_AUDIODRIVER="dummy")
        out = subprocess.run([sys.executable, __file__, "--child", mode], env=env, capture_output=True, text=True,
                             encoding="utf-8", cwd=ROOT)
        if out.returncode:
            print(out.stdout[-2000:], out.stderr[-3000:])
            raise SystemExit(f"child {mode or 'default'} failed")
        results[mode or "default"] = json.loads(out.stdout.strip().splitlines()[-1])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "result.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    fails = []

    def ok(cond, msg):
        print(("  ok  " if cond else "  BAD ") + msg)
        if not cond:
            fails.append(msg)

    for name, r in results.items():
        cs = r["cases"]
        print(f"== {name}")
        dmg = {c["damage"] for c in cs}
        ok(len(dmg) == 1, f"피해 같음 {dmg}")
        ok(not r["empty"]["fired"] and not r["empty"]["flash"] and r["empty"]["damage"] == 0, f"빈 탄창: 발사·섬광 없음 {r['empty']}")
        ok(not r["reload"]["fired"] and r["reload"]["damage"] == 0, f"장전 중 발사 없음 {r['reload']}")
        ok(r["moving"]["phases_distinct"] >= 8 and r["moving"]["phase_stalled_frames"] <= 2, f"이동 사격 보행 위상 {r['moving']}")
        for c in cs:
            print(f"     z{c['zoom']} {c['light']:5} {c['side']} flash {c['flash_px']:4}px 중심-총구 {c['flash_center_to_muzzle']} "
                  f"최대 {c['flash_reach_px']} 주인공 {c['flash_on_hero_px']} 좀비 {c['flash_on_zombie_px']} | "
                  f"탄 {c['bullet']} 섬광 {c['flash']} 탄피 {c['case']} 소리 {c['sound']} 조준점 {c['sight']} 명중 {c['hit']} 반동 {c['kick']}")
    base = {c["damage"] for c in results["default"]["cases"]}
    ok(all({c["damage"] for c in results[m]["cases"]} == base for m in results), "피해: 기본·A·B 같음")
    for c in results["A"]["cases"]:
        ok(c["flash_px"] == 0 and c["case"] is None and c["sound"] is None and c["hit"] is None and c["kick"] == 0,
           f"A z{c['zoom']} {c['light']} {c['side']}: 반동만")
    for c in results["B"]["cases"]:
        same = all(c[k] == 0 for k in ("bullet", "flash", "case", "sound", "sight", "hit", "kick"))
        ok(same, f"B z{c['zoom']} {c['light']} {c['side']}: 모든 신호 같은 프레임 시작")
        ok(c["flash_px"] > 0 and c["flash_center_to_muzzle"] <= 4 * c["zoom"], f"B 섬광 총 끝 (중심 {c['flash_center_to_muzzle']}px)")
        ok(c["flash_on_hero_px"] <= c["hero_box_px"] * .03 and c["flash_on_zombie_px"] == 0,
           f"B 섬광이 가리는 면적: 주인공 {c['flash_on_hero_px']}/{c['hero_box_px']}, 좀비 {c['flash_on_zombie_px']}")
    s = results["B"]["silencer"]
    ok(s["sound"] and s["sound"][0][2] < .5, f"B 소음기 소리 작게 {s}")
    if fails:
        raise AssertionError(fails)
    print("OK shot feel A/B")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--child":
        child(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "--child":
        child("")
    else:
        main()
