"""레벨업 작업대 글자 겹침 0 (2026-12-01 마무리, UI_DESIGN_SPEC 5-2). 숨긴 창.
총 카드 전부 × (처음 / 바꿔 끼우기 / 손질 +1 / +2) + 탄 보급 카드를 한 장씩 작업대에 놓고 그려,
꼬리표 글(Galmuri11 폭 측정)이 꼬리표 안에 있고 서로 겹치지 않는지, 이웃 칸·화면 밖으로 안 나가는지 숫자로 본다.
연출 시간(올라옴·탁탁탁·건너뛰기)과 아이콘 48px(24px×2)도 본다.
캡처: docs/planning/bench_z<2|3|4>_<day|night>.png"""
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
    fails = []

    def ok(c, m):
        if not c:
            print("  BAD " + m); fails.append(m)

    for _ in range(20):
        g.update(1 / 60, keys)
    parts = [k for k, c in growth.GUN_CARDS.items() if "slot" in c]
    ammo = [k for k, c in growth.GUN_CARDS.items() if "ammo" in c]
    states = []
    for k in parts:
        slot = growth.GUN_CARDS[k]["slot"]
        other = next(o for o in parts if o != k and growth.GUN_CARDS[o]["slot"] == slot)
        states += [(k, None, 0), (k, other, 1)]
        if growth.GUN_CARDS[k].get("tune"):
            states += [(k, k, 2), (k, k, 3)]
    states += [(k, None, 0) for k in ammo]
    boards = 0
    for key, fitted, taken in states:
        gr.slots = {s: None for s, _ in growth.SLOTS}
        gr.taken = {k: 0 for k in growth.CARDS}
        if fitted:
            gr.slots[growth.GUN_CARDS[key]["slot"]] = fitted
            gr.taken[fitted] = taken if fitted == key else 1
        # three of the longest-text neighbours with it, in each position
        for pos in range(3):
            rest = [k for k in ("dualmag", "hollow", "laser2", "barrel") if k != key][:2]
            gr.choice = rest[:pos] + [key] + rest[pos:]
            gr.cards_at = gr.clock - 5
            gr.hover = pos
            pico2d.clear_canvas(); g.draw()
            boxes = gr.drawn_text
            boards += 1
            for x0, y0, x1, y1, (tl, tt, tr, tb), line in boxes:
                ok(tl + 2 <= x0 - 1 and x1 + 1 <= tr - 2 and tt + 1 <= y0 and y1 <= tb - 1,
                   f"{key}/{fitted}/{taken} '{line}' 꼬리표 밖 ({x0},{y0},{x1},{y1}) in {(tl, tt, tr, tb)}")
                ok(0 <= x0 and x1 <= 639 and 0 <= y0 and y1 <= 359, f"{line} 화면 밖")
            for i, a in enumerate(boxes):
                for b in boxes[i + 1:]:
                    if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                        ok(False, f"{key}: '{a[5]}' ↔ '{b[5]}' 겹침")
            rects = gr.card_rects()
            for a, b in zip(rects, rects[1:]):
                ok(a[2] < b[0], f"칸 겹침 {a} {b}")
            names = [l for l in gr.tag_lines(key) if l[2]]
            if fitted == key:
                ok(names[-1][0].endswith(f"+{taken}"), f"손질 이름 {names}")
            ok(len(gr.tag_lines(key)) <= 6, f"{key} 줄 수 {len(gr.tag_lines(key))}")
    print(f"  보드 {boards}장, 상태 {len(states)}개 검사")
    # 연출 시간·건너뛰기
    gr.choice = ["barrel", "laser2", "hollow"]
    gr.cards_at = gr.clock
    ok(gr.card_turn(0) == 0 and gr.card_turn(2) == 0, "올라오는 중엔 부품 없음")
    gr.clock += growth.BENCH_RISE + growth.PLACE_GAP + growth.PLACE_TIME + .01
    ok(gr.card_turn(0) == 1 and gr.card_turn(1) == 1 and gr.card_turn(2) < .5, "탁 탁 순서")
    gr.cards_at = gr.clock
    ok(gr.skip_intro() and gr.card_turn(2) == 1 and not gr.skip_intro(), "클릭 건너뛰기")
    print(f"  연출: 올라옴 {growth.BENCH_RISE}s, 간격 {growth.PLACE_GAP}s, 건너뛸 수 있는 시간 {growth.BENCH_INTRO:.2f}s, 날아감 {growth.FLY_TIME}s, 내려감 {growth.BENCH_DROP}s, 멈춤 {growth.LEVEL_FREEZE}s")
    # 아이콘 48px, 캡처
    gr.choice = ["barrel", "laser2", "hollow"]
    gr.cards_at = gr.clock - 5; gr.hover = 1
    gr.slots = {s: None for s, _ in growth.SLOTS}; gr.slots["sight"] = "reflex"
    for zoom in (2, 3, 4):
        while g.zoom != zoom:
            g.wheel(1 if g.zoom < zoom else -1)
        for hour, name in ((13, "day"), (1, "night")):
            g.daylight.hour = hour
            for _ in range(15):
                g.update(1 / 60, keys)
            gr.cards_at = gr.clock - 5
            pico2d.clear_canvas(); g.draw()
            img = grab()
            img.save(ROOT / f"docs/planning/bench_z{zoom}_{name}.png")
    K = px.K
    ref = Image.open(ROOT / "assets/ui/icons/24/muzzle_long_barrel.png").convert("RGBA")
    ix, iy = gr.part_at(0)
    pts = [(x, y) for y in range(24) for x in range(24) if ref.getpixel((x, y))[3] == 255]
    hit = sum(max(abs(a - b) for a, b in zip(img.getpixel(((ix + 2 * x) * K, (iy + 2 * y) * K)), ref.getpixel((x, y))[:3])) <= 3
              for x, y in pts)
    ok(hit >= len(pts) * .98, f"부품 그림 48px {hit}/{len(pts)}")
    if fails:
        raise AssertionError(fails[:12])
    print("OK bench text")


if __name__ == "__main__":
    main()
