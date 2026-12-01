"""총 부품·탄 아이콘 연결 (2026-12-01 마무리): HUD 총 틀 부품 칸 4개·탄 칸에 11px, 레벨업 카드에 24px.
숨긴 창. 아이콘 픽셀이 화면의 칸 안에 정수 배(K)로 그려졌는지 숫자로 보고, 캡처를 남긴다:
docs/planning/gun_icons_hud.png, docs/planning/gun_icons_cards.png. 파일이 없으면 글자 표시로 대신(그래도 그려짐).
레벨업 간격(need)도 출력한다."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools/checks"))
import pico2d
import sdl2
from pico2d import pico2d as p2


def main():
    create = p2.SDL_CreateWindow
    p2.SDL_CreateWindow = lambda t, x, y, w, h, f: create(t, x, y, w, h, (f | sdl2.SDL_WINDOW_HIDDEN) & ~sdl2.SDL_WINDOW_SHOWN)
    from settings import HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    import growth
    import pixel_ui as px
    from PIL import Image
    from check_ammo_ui import grab
    ui.enable_blending()
    growth.ON = True; growth.GUN = True; growth.MUTATION = False
    from pistol_hero import RedJacketGame
    g = RedJacketGame()
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
    g.used.update(a for a, _ in g.TEACH)
    gr = g.growth
    assert gr is not None and growth.GUN
    fails = []

    def ok(c, m):
        print(("  ok  " if c else "  BAD ") + m)
        if not c:
            fails.append(m)

    for _ in range(30):
        g.update(1 / 60, keys)
    for key in ("silencer", "bigmag", "reflex", "burst"):
        gr.slots[growth.GUN_CARDS[key]["slot"]] = key
        gr.taken[key] = 1
    gr.kind = "ap"
    gr.fitted_at = -9
    pico2d.clear_canvas(); g.draw()
    img = grab()
    import hud
    gl, gt, gr_, gb = hud.gun_rect(g)
    K = px.K
    img.crop((gl * K, gt * K, (gr_ + 1) * K, (gb + 1) * K)).save(ROOT / "docs/planning/gun_icons_hud.png")
    x, y = gl + 6, gt + 4
    for i, key in enumerate(("silencer", "bigmag", "reflex", "burst")):
        l = x + i * 22
        ref = Image.open(ROOT / "assets/ui/icons/11" / f"{growth.ICONS[key]}.png").convert("RGBA")
        hit = tot = 0
        for yy in range(11):
            for xx in range(11):
                r, g_, b, a = ref.getpixel((xx, yy))
                if a < 255:
                    continue
                tot += 1
                blk = {img.getpixel(((l + 4 + xx) * K + dx, (y + 1 + yy) * K + dy)) for dx in range(K) for dy in range(K)}
                hit += len(blk) == 1 and max(abs(c1 - c2) for c1, c2 in zip(next(iter(blk)), (r, g_, b))) <= 3
        ok(hit == tot, f"HUD {key}: 아이콘 픽셀 {hit}/{tot} 칸 안 정수배")
    l = x + 4 * 22 + 2
    ref = Image.open(ROOT / "assets/ui/icons/11/ammo_ap.png").convert("RGBA")
    hit = sum(1 for yy in range(11) for xx in range(11) if ref.getpixel((xx, yy))[3] == 255
              and max(abs(a - b) for a, b in zip(img.getpixel(((l + xx) * K, (y + 1 + yy) * K)), ref.getpixel((xx, yy))[:3])) <= 3)
    tot = sum(1 for yy in range(11) for xx in range(11) if ref.getpixel((xx, yy))[3] == 255)
    ok(hit == tot, f"HUD 탄 칸 ammo_ap {hit}/{tot}")
    # 레벨업 카드
    gr.choice = ["barrel", "laser2", "hollow"]
    gr.cards_at = -99
    gr.hover = None
    pico2d.clear_canvas(); g.draw(); gr.draw_cards(g)
    img = grab()
    img.save(ROOT / "docs/planning/gun_icons_cards.png")
    for (l, t, r, b), key in zip(gr.card_rects(), gr.choice):
        ref = Image.open(ROOT / "assets/ui/icons/24" / f"{growth.ICONS[key]}.png").convert("RGBA")
        ix, iy = (l + r) // 2 - 12, t + 23
        pts = [(xx, yy) for yy in range(24) for xx in range(24) if ref.getpixel((xx, yy))[3] == 255]
        hit = sum(1 for xx, yy in pts if max(abs(a - c) for a, c in zip(img.getpixel(((ix + xx) * K, (iy + yy) * K)), ref.getpixel((xx, yy))[:3])) <= 3)
        ok(hit >= len(pts) * .98, f"카드 {key}: 24px 아이콘 {hit}/{len(pts)}")
    # 레벨업 간격
    gr.level = 0
    need, total = [], 0
    for lv in range(8):
        gr.level = lv; total += gr.need(); need.append(total)
    ok(need[0] == 6 and need[6] == 105, f"레벨업 누적 결정 {need} (시험판 4,1 -> 6,3)")
    if fails:
        raise AssertionError(fails)
    print("OK gun icons")


if __name__ == "__main__":
    main()
