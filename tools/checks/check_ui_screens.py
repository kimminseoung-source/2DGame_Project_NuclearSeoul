"""시작·일시정지·결과 화면, HUD 배치, 꼬리표, 키 안내 점검 (2026-12-01, UI_DESIGN_SPEC 5-1·5-3·5-4·5-5·5-7·5-8).
Hidden window, numbers only; captures go to tools/checks/shots/ui_screens_*.png (read by a subagent).
    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_ui_screens.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2
from settings import HEIGHT, WIDTH

SHOTS = ROOT / "tools" / "checks" / "shots"


def save(name):
    import ctypes
    from pico2d import pico2d as p2
    surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, surf.contents.pixels, surf.contents.pitch)
    SHOTS.mkdir(exist_ok=True)
    from sdl2 import sdlimage
    sdlimage.IMG_SavePNG(surf, str(SHOTS / f"ui_screens_{name}.png").encode("utf-8"))
    sdl2.SDL_FreeSurface(surf)


def main():
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import growth
    growth.ON = True
    import zombie_spawn
    zombie_spawn.ON = True
    import hud
    import pixel_ui as px
    import play
    import screens
    import sound
    import ui
    from pistol_hero import RedJacketGame
    ui.enable_blending()
    g = RedJacketGame()
    g.dev.no_spawn = True
    app = screens.App(g, skip_title=False)
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    out = []

    def frames(n, dt=1 / 60):
        for _ in range(n):
            app.update(dt, keys)
            pico2d.clear_canvas()
            app.draw()
        pico2d.update_canvas()

    def click(label, boards, right=False):
        r = dict(boards)[label]
        cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        return app.mouse_down(cx * px.K, cy * px.K, right)

    # ---- 시작 화면 ----
    assert app.state == "title"
    frames(5)
    save("title")
    click("시작", app.title_boards())
    assert app.state == "intro", app.state
    frames(int((screens.INTRO_TIME + screens.FADE_HALF) * 60) + 10)
    assert app.state == "play", app.state
    out.append(f"title -> 시작 -> intro {screens.INTRO_TIME}s -> play OK")
    assert app.guide_on and len(app.guide_lines()) == len(screens.GUIDE)

    # ---- 키 안내: 쓴 키는 지워짐 ----
    app.key(sdl2.SDLK_r)
    app.key(sdl2.SDLK_w)
    assert "R 장전" not in app.guide_lines() and "WASD 이동" not in app.guide_lines()
    frames(3)
    save("hud_guide")
    out.append(f"key guide: {len(screens.GUIDE)} lines, after R+W {len(app.guide_lines())} left")

    # ---- HUD 면적, 줌 2·3·4 같은 크기 ----
    area = sum((r - l + 1) * (b - t + 1) for l, t, r, b in hud.hud_rects(g)) / (px.CW * px.CH)
    out.append(f"HUD area {area * 100:.1f}% (<= 15%)")
    assert area <= 0.15, area
    sizes = set()
    for z in (2, 3, 4):
        g.zoom = g.zoom_shown = z
        frames(2)
        sizes.add((hud.body_rect(g), hud.gun_rect(g)))
    assert len(sizes) == 1, sizes
    out.append(f"zoom 2/3/4 HUD rects same: body {hud.body_rect(g)} gun {hud.gun_rect(g)}")
    g.zoom = g.zoom_shown = 3

    # ---- 꼬리표: 가장 가까운 물건 ----
    from supplies import Supply
    g.supplies.append(Supply(g.hero.x + 10, g.hero.y, "bandage"))
    frames(2)
    assert app.tag is not None and app.tag[0] == "F 줍기", app.tag
    save("tag")
    g.supplies[-1].taken = True
    frames(int(screens.TAG_FADE * 60) + 3)
    assert app.tag is None, app.tag
    out.append("tag: 'F 줍기' near a bandage, gone after fade")

    # ---- 실제 사격으로 쏜 수·머리 명중 세기 (클릭 -> update에서 발사) ----
    import infected
    import weapons
    from settings import DOT
    g.dev.god = True
    h = g.hero
    head_up = sum(next((lo, hi) for p, lo, hi in weapons.PARTS if p == "head")) / 2
    z = infected.Zombie(g.zombie_look, h.x + 110, h.y)
    z.update = lambda *a, **k: None
    g.zombies[:] = [z]
    s0, h0 = g.shots_fired, g.head_hits
    for _ in range(3):
        z.health = 999
        g.ammo = 30
        g.sight_bloom = 0.
        scale = g.zoom * DOT
        g.aim = ((z.x - g.cam[0]) * scale, HEIGHT - 1 - (z.y + head_up - g.cam[1]) * scale)
        g.click(*g.aim)
        frames(20)
    shots, heads = g.shots_fired - s0, g.head_hits - h0
    assert shots == 3 and heads >= 2, (shots, heads)
    out.append(f"real shots at the head: fired {shots}, head hits {heads}")
    g.zombies[:] = []

    # ---- 일시정지: 게임 시간 멈춤 ----
    c0 = g.clock
    app.key(sdl2.SDLK_ESCAPE)
    assert app.paused
    frames(30)
    assert g.clock == c0, (g.clock, c0)
    save("pause")
    click("설정", app.pause_boards())
    assert app.settings
    rows = {k: r for k, _, r in app.settings_rows()}
    v0 = sound.VOL["sfx"]
    app.mouse_down((rows["sfx"][0] + 5) * px.K, (rows["sfx"][1] + 5) * px.K, True)
    assert abs(sound.VOL["sfx"] - (v0 - 0.1)) < 1e-6, sound.VOL
    app.mouse_down((rows["shake"][0] + 5) * px.K, (rows["shake"][1] + 5) * px.K)
    assert play.SHAKE_ON is False
    frames(2)
    save("settings")
    app.mouse_down((rows["shake"][0] + 5) * px.K, (rows["shake"][1] + 5) * px.K)
    sound.VOL["sfx"] = v0
    app.mouse_down((rows["back"][0] + 5) * px.K, (rows["back"][1] + 5) * px.K)
    assert not app.settings
    click("이어하기", app.pause_boards())
    assert not app.paused
    frames(10)
    assert g.clock > c0
    out.append(f"pause: clock held {c0:.3f} for 30 frames, settings sfx -10% / shake toggle OK, resume runs")

    # ---- 결과 화면: 숫자 정확성 ----
    g.kills, g.head_hits, g.shots_fired = 7, 3, 12
    if g.growth is not None:
        import growth as gr
        slot, key = next((gr.GUN_CARDS[k]["slot"], k) for k in gr.GUN_CARDS)
        g.growth.slots[slot] = key
        part_name = gr.GUN_CARDS[key]["name"]
    else:
        part_name = "없음"
    g.dev.god = False
    g.hero.hp = 0
    g.hero.dead = 0.001
    g.death_time = 125.4
    frames(int(screens.RESULT_FADE * 60) + 2)
    assert app.result_shown is not None
    lines = dict(app.result_shown)
    assert lines["버틴 시간"] == "2분 05초", lines
    assert lines["처치"] == "7", lines
    assert lines["머리 명중률"] == "25% (3/12)", lines
    assert part_name in lines["끼운 부품"], lines
    written = []
    for _ in range(4):
        written.append(app.lines_written())
        frames(int(screens.RESULT_LINE_GAP * 60))
    frames(30)
    save("result")
    out.append(f"result: {lines} · lines written over time {written}")
    c1 = g.clock
    frames(20)
    assert g.clock == c1, "world must wait under the paper"
    assert play.RESULT_SCREEN and g.hero.dead            # no auto restart
    click("다시", app.result_boards())
    frames(int(screens.FADE_HALF * 60) + 4)                 # 장면 전환: the new run starts in the dark
    assert not g.hero.dead and app.result_shown is None and g.kills == 0 and g.shots_fired == 0
    assert not app.guide_on                              # second run: no key guide
    out.append("다시: new run, counts zeroed, no key guide on run 2")
    g.hero.dead = 0.001; g.death_time = 3
    frames(int(screens.RESULT_FADE * 60) + 30)
    click("처음으로", app.result_boards())
    frames(int(screens.FADE_HALF * 60) + 4)
    assert app.state == "title"
    out.append("처음으로 -> title OK")
    pico2d.close_canvas()
    print("\n".join(out))
    print("check_ui_screens: PASS")


if __name__ == "__main__":
    main()
