"""「부산까지」 — top-view real-time sword fight (PRD v4.3+, DESIGN_LOCK).

    .venv\\Scripts\\python.exe src\\main.py

WASD move, left button: hold to raise the weapon and aim (head / torso / legs under the cursor), let go to strike, Space roll, E pick up / leave, 1 bandage,
Tab bag (inventory), mouse wheel zoom, R restart, F1 debug boxes, F2 infected senses on/off, F3 realistic look on/off, F4 dev settings, F5 infected sight, F6 noise rings and entrances, F7 AI director, Esc quit.
(Right button time crawl with exposure is switched off for now: settings.EXPOSURE_ON.)
The earlier 2.5D street game and the prototypes are kept in src/legacy/ (not imported).
"""

import os
import sys

# 2026-12-10: 기본은 벌판의 뱀서 모드. BUSAN_AREA=alley로 켜면 예전 골목 게임.
os.environ.setdefault("BUSAN_AREA", "field")

import pico2d
import sdl2
from pico2d import pico2d as canvas

import bag_screen
import dev_tools
import perf_hud
import screens
import ui
import user_data
from play import Game
import growth
growth.ON = True       # the real game: endless rounds + crystals + level-up cards (2026-11-27)
import zombie_spawn
zombie_spawn.ON = True   # the real game: alley infected come in from off screen (older checks keep the fixed starts)
import demo_mode
demo_mode.apply()        # 3차 발표 시연 모드: BUSAN_DEMO=1일 때만 (기본 꺼짐)
if os.environ.get("BUSAN_HERO") != "sword":   # red-jacket hero, gun + melee swap (2026-11-25)
    from pistol_hero import RedJacketGame as Game
    if os.environ["BUSAN_AREA"] == "field":
        import horde
        horde.activate()
        from horde import HordeGame as Game
from settings import EXPOSURE_ON, HEIGHT, WIDTH

DEV_MODE = os.environ.get("BUSAN_DEV") == "1"     # 개발용 키 F1~F8은 BUSAN_DEV=1일 때만 (2026-12-10)
DEV_KEYS = (sdl2.SDLK_F1, sdl2.SDLK_F2, sdl2.SDLK_F3, sdl2.SDLK_F4,
            sdl2.SDLK_F5, sdl2.SDLK_F6, sdl2.SDLK_F7, sdl2.SDLK_F8)


def bag_mouse(game, event):
    """Hover chooses, a left drag moves a thing between the sheet and the ground, right = use."""
    if event.type == sdl2.SDL_MOUSEMOTION:
        bag_screen.mouse_move(game, event.x, event.y)
    elif event.type == sdl2.SDL_MOUSEBUTTONDOWN:
        bag_screen.mouse_down(game, event.x, event.y, "right" if event.button == sdl2.SDL_BUTTON_RIGHT else "left")
    elif event.button == sdl2.SDL_BUTTON_LEFT:
        bag_screen.mouse_up(game, event.x, event.y)


def main(window_x=None):
    """Open the window and run the game loop (Esc pauses; 나가기 on the title quits)."""
    pico2d.open_canvas(WIDTH, HEIGHT, sync=True)
    if window_x is not None:
        sdl2.SDL_SetWindowPosition(canvas.window, window_x, 120)
    sdl2.SDL_SetWindowTitle(canvas.window, "부산까지".encode("utf-8"))
    ui.enable_blending()
    user_data.load()                     # 지난번 소리 크기·화면 흔들림·전체 화면
    if user_data.fullscreen:
        screens.set_fullscreen(True)
    game = Game()
    app = screens.App(game)              # 시작·일시정지·결과 화면 (2026-12-01, BUSAN_SKIP_TITLE=1 건너뜀)
    if os.environ.get("BUSAN_SELFTEST"):  # 배포판 점검: 창을 숨기고 한 판 돌려 본 뒤 끝낸다
        sdl2.SDL_HideWindow(canvas.window)
        import selftest
        selftest.run(app, os.environ["BUSAN_SELFTEST"])
        pico2d.close_canvas()
        return
    focused = False
    last = pico2d.get_time()
    running = True
    while running:
        now = pico2d.get_time()
        dt = min(0.05, now - last)
        last = now
        keys = sdl2.SDL_GetKeyboardState(None)
        has_focus = bool(sdl2.SDL_GetWindowFlags(canvas.window) & sdl2.SDL_WINDOW_INPUT_FOCUS)
        if focused and not has_focus:
            app.focus_lost()
        focused = has_focus
        for event in pico2d.get_events():
            if event.type == sdl2.SDL_QUIT:
                running = False
                continue
            if not DEV_MODE and event.type == sdl2.SDL_KEYDOWN and event.key in DEV_KEYS:
                continue
            taken, keep = app.event(event, keys)       # Esc: pause (closes the bag / a typed number first)
            if not keep:
                running = False
            if taken:
                continue
            if event.type == sdl2.SDL_KEYDOWN:
                game.key_down(event.key, keys)
            elif event.type == sdl2.SDL_MOUSEBUTTONDOWN and dev_tools.click(
                    game, event.x, event.y, event.button == sdl2.SDL_BUTTON_RIGHT):
                pass                                     # the F4 dev panel took the click
            elif event.type == sdl2.SDL_MOUSEBUTTONUP and game.dev.ate_press:
                dev_tools.release(game)                  # ...and its release (a slider is let go)
            elif event.type == sdl2.SDL_MOUSEMOTION and dev_tools.drag(game, event.x, event.y):
                pass                                     # a slider being dragged
            elif game.bag_open and event.type in (sdl2.SDL_MOUSEMOTION, sdl2.SDL_MOUSEBUTTONDOWN,
                                                  sdl2.SDL_MOUSEBUTTONUP):
                bag_mouse(game, event)               # the bag takes the mouse while it is open
            elif event.type == sdl2.SDL_MOUSEWHEEL and event.y and dev_tools.wheel(game, event.y):
                pass                                 # over the F4 panel: it scrolls
            elif event.type == sdl2.SDL_MOUSEWHEEL and event.y:
                game.wheel(event.y)                  # zoom in / out
            elif event.type == sdl2.SDL_MOUSEMOTION:
                game.aim = (event.x, event.y)
            elif event.type == sdl2.SDL_MOUSEBUTTONDOWN and event.button == sdl2.SDL_BUTTON_LEFT:
                game.press(event.x, event.y)             # raise the weapon, aim with the cursor
            elif event.type == sdl2.SDL_MOUSEBUTTONUP and event.button == sdl2.SDL_BUTTON_LEFT:
                game.release(event.x, event.y)           # the blow
            elif event.type == sdl2.SDL_MOUSEBUTTONDOWN and event.button == sdl2.SDL_BUTTON_RIGHT and EXPOSURE_ON:
                game.slow = True
            elif event.type == sdl2.SDL_MOUSEBUTTONDOWN and event.button == sdl2.SDL_BUTTON_RIGHT:
                game.right_click(event.x, event.y)       # shove (time crawl is off for now)
            elif event.type == sdl2.SDL_MOUSEBUTTONUP and event.button == sdl2.SDL_BUTTON_RIGHT:
                game.slow = False
                game.right_release()                     # the gun is no longer aimed

        app.step(dt, keys)                               # update + draw (+ the screens), timed for F8
    pico2d.close_canvas()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
