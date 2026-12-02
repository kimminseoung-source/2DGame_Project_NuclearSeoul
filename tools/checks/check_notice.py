"""알림 쪽지(설계도 5-6)·치직 소리·장면 전환 페이드 점검 (2026-12-02). Numbers only, no sound.
    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_notice.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2
from settings import HEIGHT, WIDTH


def main():
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import notice
    import screens
    import ui
    from pistol_hero import RedJacketGame
    ui.enable_blending()
    out = []
    assert (ROOT / "assets" / "sounds" / "radio_chirp.wav").exists()
    g = RedJacketGame()
    g.dev.no_spawn = True
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
    n = g.notices
    dt = 1 / 60

    def run(sec):
        for _ in range(int(sec * 60)):
            notice.update(g, dt)

    run(0.5)
    assert not n.shown, "no note at the start"
    # 무리: the director enters peak
    g.director.state = "build"; run(0.1)
    g.director.state = "peak"; run(0.1)
    assert [k for _, k in n.shown] == ["horde"], n.shown
    assert n.offset() is not None
    pico2d.clear_canvas(); n.draw(); pico2d.update_canvas()          # draws without error
    # one at a time: dusk replaces it
    import daylight
    g.daylight.hour = daylight.DAY + 0.5; run(0.1)
    g.daylight.hour = daylight.DUSK + 0.1; run(0.1)
    assert [k for _, k in n.shown] == ["horde", "dusk"], n.shown
    assert n.current[0] == "dusk"                                    # only one up
    # gone SHOW s after it came
    run(notice.SHOW + 0.1)
    assert n.current is None and n.offset() is None
    # the same within AGAIN s: held back
    g.director.state = "relax"; run(0.1)
    g.director.state = "peak"; run(0.1)
    assert [k for _, k in n.shown].count("horde") == 1, "horde again within 30 s"
    run(notice.AGAIN)
    g.director.state = "relax"; run(0.1)
    g.director.state = "peak"; run(0.1)
    assert [k for _, k in n.shown].count("horde") == 2, "horde after 30 s"
    out.append(f"notes {[(round(t, 1), k) for t, k in n.shown]} · show {notice.SHOW}s · again {notice.AGAIN}s OK")

    # 장면 전환 페이드: 0.25 dark, action in the dark, 0.25 bright
    app = screens.App(g, skip_title=False)
    app.choose("시작")
    a_max, t, played = 0.0, 0.0, None
    while t < screens.INTRO_TIME + 2 * screens.FADE_HALF + 0.2:
        app.update(dt, keys)
        t += dt
        a_max = max(a_max, app.fade_alpha())
        if played is None and app.state == "play":
            played = t
    assert app.state == "play" and app.fade is None and a_max > 0.95, (app.state, a_max)
    assert abs(played - (screens.INTRO_TIME + screens.FADE_HALF)) < 0.05, played
    out.append(f"fade: play at {played:.2f}s (intro {screens.INTRO_TIME}+{screens.FADE_HALF}), peak alpha {a_max:.2f} OK")
    pico2d.close_canvas()
    print("\n".join(out))
    print("check_notice: PASS")


main()
