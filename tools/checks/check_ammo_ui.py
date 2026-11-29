"""탄약 UI (2026-11-28 사용자 확정): 커서 옆 숫자 없음, 무기 판에 탄창 칸, 0발이면 커서 옆 빈 빨간 원,
장전 중에는 장전 시간만큼 차오르고 끝나면 사라짐(짧은 반짝임). src/hud.py. Numbers only.

Saves docs/planning/ammo_ui_{normal,empty,half,done}.png. Fails (AssertionError) when a number is off.
"""
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2


def grab():
    """The screen as a PIL image."""
    from PIL import Image
    from pico2d import pico2d as canvas
    from settings import HEIGHT, WIDTH
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    sdl2.SDL_RenderReadPixels(canvas.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, s.contents.pixels, s.contents.pitch)
    tmp = str(ROOT / "docs/planning/t_ammo.bmp")
    sdl2.SDL_SaveBMP(s, tmp.encode())
    img = Image.open(tmp).convert("RGB")
    img.load()
    Path(tmp).unlink()
    sdl2.SDL_FreeSurface(s)
    return img


def main():
    from settings import HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    import growth
    growth.ON = True
    growth.GUN = False                               # the old 빠른 장전 card (총 카드: check_gun_cards)
    growth.MUTATION = False
    import hud
    import pixel_ui as px
    from pistol_hero import RedJacketGame
    ui.enable_blending()
    random.seed(5)
    g = RedJacketGame()
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
    g.used.update(a for a, _ in g.TEACH)
    gr = g.growth
    bad = []

    def ok(cond, what):
        print(("  ok  " if cond else "  BAD ") + what)
        if not cond:
            bad.append(what)

    aim = (WIDTH * 0.7, HEIGHT * 0.35)
    K = px.K
    cx, cy = round(aim[0] / K) + hud.RING_X, round(aim[1] / K) + hud.RING_Y
    R = hud.RING_R

    def shot(name):
        g.aim = aim
        g.draw()
        img = grab()
        img.save(ROOT / f"docs/planning/ammo_ui_{name}.png")
        return img

    def near_cursor(img):
        """Non-scene pixels in a box right/below the cursor: pure ring red / flash / old amber ticks."""
        box = (int(aim[0]) + 4, int(aim[1]) - 10, int(aim[0]) + (hud.RING_X + R + 4) * K, int(aim[1]) + (hud.RING_Y + R + 4) * K)
        marks = {hud.BIBLE_RED: 0, (170, 104, 40): 0, (190, 160, 120): 0}
        for x in range(box[0], box[2]):
            for y in range(box[1], box[3]):
                p = img.getpixel((x, y))
                if p in marks:
                    marks[p] += 1
        return marks

    def inside_share(img):
        """Share of the ring's inside pixels (canvas px) that are red."""
        red = total = 0
        for dy in range(-R, R + 1):
            for dx in range(-R, R + 1):
                if math.hypot(dx, dy) <= R - 1.5:
                    total += 1
                    p = img.getpixel(((cx + dx) * K + K // 2, (cy + dy) * K + K // 2))
                    red += p == hud.BIBLE_RED
        return red / total

    def rim_red(img):
        n = 0
        pts = [(dx, dy) for dy in range(-R, R + 1) for dx in range(-R, R + 1) if R - 1.5 < math.hypot(dx, dy) <= R + 0.5]
        for dx, dy in pts:
            n += img.getpixel(((cx + dx) * K + K // 2, (cy + dy) * K + K // 2)) == hud.BIBLE_RED
        return n / len(pts)

    def tick(n=1):
        for _ in range(n):
            g.update(1 / 60, keys)

    tick(2)
    # 1) normal: rounds in the magazine, no count / ring by the cursor
    g.ammo = gr.mag() - 2
    gr.reload = None
    img = shot("normal")
    m = near_cursor(img)
    ok(m[(170, 104, 40)] == 0 and m[(190, 160, 120)] == 0, f"평소: 커서 옆 옛 탄약 칸·숫자 없음 {m}")
    ok(rim_red(img) < 0.1, f"평소: 커서 옆 원 없음 (테두리 빨강 {rim_red(img):.2f})")
    ok(hud.reload_share(g) is None, "평소: reload_share None")
    # the magazine on the weapon plate: lit ticks = rounds
    rounds, size = hud.magazine(g)
    ok((rounds, size) == (gr.mag() - 2, gr.mag()), f"무기 판 탄창 {rounds}/{size}")

    # 2) empty, reload not started: an empty red ring
    g.ammo = 0
    gr.reload = None
    img = shot("empty")
    ok(rim_red(img) > 0.9, f"0발: 빨간 테두리 {rim_red(img):.2f}")
    ok(inside_share(img) < 0.05, f"0발: 속 빈 원 {inside_share(img):.2f}")

    # 3) reloading: real reload via growth.update, check halfway and the fill share
    for level in (0, 2):
        gr.taken["reload"] = level
        g.ammo = 0
        gr.reload = None
        tick(1)                                          # growth starts the reload
        whole = gr.reload_time()
        ok(gr.reload is not None and abs(whole - growth.RELOAD_TIME * (1 - growth.RELOAD_CUT * level)) < 1e-9,
           f"장전 시작 (빠른 장전 {level}단계, {whole:.2f}초)")
        steps = round(whole / 2 * 60)
        tick(steps)
        want = 1 - gr.reload / whole
        img = shot(f"half{level}")
        got = inside_share(img)
        ok(abs(got - want) < 0.08, f"장전 중간: 진행 {want:.2f} ↔ 원 채움 {got:.2f}")
        ok(rim_red(img) > 0.9, f"장전 중간: 빨간 테두리 {rim_red(img):.2f}")
        tick(round(whole / 2 * 60) + 3)
        ok(gr.reload is None and g.ammo == gr.mag(), f"장전 끝: {g.ammo}발")
        g.draw()                                         # this frame shows the flash
        g.clock += hud.RING_FLASH + 0.05
        img = shot(f"done{level}")
        ok(rim_red(img) < 0.1 and inside_share(img) < 0.05, f"장전 끝: 원 사라짐 ({rim_red(img):.2f})")
    gr.taken["reload"] = 0

    print("check_ammo_ui:", "OK" if not bad else f"{len(bad)} BAD")
    assert not bad, bad


if __name__ == "__main__":
    main()
