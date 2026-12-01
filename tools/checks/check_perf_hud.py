"""F8 개발용 성능 표시 (src/perf_hud.py, 2026-11-28). 기본 꺼짐이면 화면에 없고, F8로 켜면 왼쪽 위 상자에
FPS·프레임·업데이트/그리기·좀비 수가 나오고, 다시 F8이면 사라지는지 숫자로 본다. F1/F4/F5/F6/F7과 안 겹치는지도.
    .venv\\Scripts\\python.exe tools\\checks\\run_hidden.py tools\\checks\\check_perf_hud.py"""
import ctypes
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2
from pico2d import pico2d as canvas


def grab(W, H):
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, W, H, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    sdl2.SDL_RenderReadPixels(canvas.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, s.contents.pixels, s.contents.pitch)
    raw = ctypes.string_at(s.contents.pixels, s.contents.pitch * H)
    pitch = s.contents.pitch
    sdl2.SDL_FreeSurface(s)
    return raw, pitch


def main():
    from settings import HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import ui
    ui.enable_blending()
    import zombie_spawn
    zombie_spawn.ON = True
    import dev_tools
    import perf_hud
    import pixel_ui as px
    import play
    random.seed(3)
    g = play.Game(); g.dev.god = True
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    bad = []

    def ok(cond, what):
        print(("  ok  " if cond else "  BAD ") + what)
        if not cond:
            bad.append(what)

    # the box area in screen pixels (canvas l=4,t=40 → x K)
    K = px.K
    box = (500 * K, 66 * K, 636 * K, 118 * K)   # 2026-12-01: top right (perf_hud.draw)

    def region_after_frame():
        perf_hud.step(g, 1 / 60, keys)
        pico2d.clear_canvas(); g.draw()             # step already showed the frame: draw again to read it
        raw, pitch = grab(WIDTH, HEIGHT)
        pico2d.update_canvas()
        l, t, r, b = box
        return b"".join(raw[y * pitch + l * 4: y * pitch + r * 4] for y in range(t, b))

    ok(g.dev.perf is False, "기본은 꺼짐")
    for _ in range(90):
        perf_hud.step(g, 1 / 60, keys)
    st = perf_hud.meter(g).stats()
    print("  1초 통계", {k: round(v, 2) for k, v in st.items()})
    ok(55 <= st["fps"] <= 65, "FPS 값이 dt(1/60)와 맞음")
    ok(st["update_avg"] > 0 and st["draw_avg"] > 0, "업데이트·그리기 ms가 잡힘")
    ok(len(perf_hud.meter(g).samples) <= 62, "최근 1초만 남김")

    # off vs off: the same frame is (almost) the same; on: the box changes it
    g.dev.freeze = True; g.dev.no_spawn = True
    off1 = region_after_frame()
    ok(perf_hud.text_lines(g)[3][0].startswith("좀비"), "좀비 수 줄이 있음")
    for other in (sdl2.SDLK_F1, sdl2.SDLK_F5, sdl2.SDLK_F6, sdl2.SDLK_F7):
        dev_tools.key(g, other); dev_tools.key(g, other)      # on and off again
    ok(g.dev.perf is False, "F1/F5/F6/F7은 F8 표시를 건드리지 않음")
    ok(dev_tools.key(g, sdl2.SDLK_F8) is True and g.dev.perf, "F8로 켬")
    on = region_after_frame()
    diff_on = sum(a != b for a, b in zip(off1, on))
    dev_tools.key(g, sdl2.SDLK_F8)
    ok(not g.dev.perf, "F8 다시 누르면 끔")
    off2 = region_after_frame()
    diff_off = sum(a != b for a, b in zip(off1, off2))
    print("  상자 영역 바뀐 바이트: 켬", diff_on, "/ 끔", diff_off, "/ 전체", len(off1))
    ok(diff_on > len(off1) * 0.2, "켜면 상자가 보임")
    ok(diff_off < diff_on * 0.2, "끄면 상자가 없음")
    for s, _ in perf_hud.text_lines(g):
        print("   ", s)
    print("PASS" if not bad else "FAIL: " + ", ".join(bad))
    if bad:
        raise AssertionError(bad)


if __name__ == "__main__":
    main()
