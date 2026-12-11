"""배포판이 제대로 묶였는지 스스로 한 판 돌려 본다. 환경 변수 BUSAN_SELFTEST=<결과 파일>일 때만.

시작 → 30초 사냥 → 보스 → 탈출 성공 화면 → 설정 저장. 결과를 파일에 "OK ..." 또는 오류로 남긴다.
(창 없는 exe는 글자를 출력할 곳이 없어서 파일에 쓴다.) 빠진 그림·글꼴이 있으면 여기서 오류가 난다.
"""
import traceback
from pathlib import Path

import pico2d
import sdl2

import horde
import user_data


def play_through(app):
    g = app.game
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()

    def frames(n):
        for i in range(n):
            pico2d.get_events()
            if g.growth.paused:
                g.growth.skip_intro()
                if g.growth.choice is not None and g.growth.freeze <= 0:
                    g.growth.pick(g, 0)
            app.update(1 / 60, keys)
            if i % 4 == 0:
                pico2d.clear_canvas()
                app.draw()
                pico2d.update_canvas()

    frames(5)                                  # 시작 화면
    app.help = True
    frames(2)
    app.help = False
    app.choose("시작")
    frames(240)
    assert app.state == "play", app.state
    g.dev.god = True
    frames(60 * 30)
    assert g.kills > 0, "no kills"
    kills = g.kills
    g.clock = horde.BOSS_AT
    frames(180)
    boss = g.spawner.boss
    assert boss is not None and boss.alive, "no boss"
    boss.health = 0.001
    g.zombies = [boss]
    g.spawner.boss_call = g.spawner.next_in = 999
    boss.x, boss.y = g.hero.x + 120, g.hero.y
    for _ in range(60 * 20):
        frames(1)
        if not boss.alive:
            break
    frames(60 * 8)
    assert g.left and app.result_shown is not None and app.won, "no victory screen"
    user_data.save()
    assert user_data.path("settings.json").exists() and user_data.path("record.json").exists(), "not saved"
    sounds = len(g.sounds.wavs)
    assert sounds > 0, "no sounds"
    return f"OK kills={kills} sounds={sounds} data={user_data.folder()}"


def run(app, out):
    try:
        result = play_through(app)
    except BaseException:
        result = "FAIL\n" + traceback.format_exc()
    Path(out).write_text(result, encoding="utf-8")
