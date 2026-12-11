"""마무리 점검: 설정 저장·불러오기, 흔들림 설정이 벌판 모드에 먹는지, 첫 판 팁, 창 벗어나면 멈춤.

    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_final_polish.py
"""
import os
import tempfile
from pathlib import Path

os.environ["BUSAN_DATA"] = tempfile.mkdtemp(prefix="busan_data_")

# check_horde 의 준비 부분(창·게임·frames)을 그대로 쓴다
_here = Path(__file__).resolve().parent
_setup = (_here / "check_horde.py").read_text(encoding="utf-8").split('frames(5)\nsave("title")')[0]
exec(compile(_setup, str(_here / "check_horde.py"), "exec"))

import play
import screens
import sound
import user_data

saved = Path(os.environ["BUSAN_DATA"]) / "settings.json"
screens.set_fullscreen = lambda on: setattr(user_data, "fullscreen", on)     # 점검 중에 화면을 덮지 않는다

# 1. load() 전에는 저장하지 않는다
app.change("sfx", -1)
assert not saved.exists()
user_data.load()
sound.VOL["sfx"] = 0.5
app.change("sfx", -1)
app.change("shake", 1)
app.key(sdl2.SDLK_F11)
assert saved.exists() and play.SHAKE_ON is False and user_data.fullscreen
sound.VOL["sfx"], play.SHAKE_ON, user_data.fullscreen = 1.0, True, False
user_data.load()
assert sound.VOL["sfx"] == 0.4 and play.SHAKE_ON is False and user_data.fullscreen, (sound.VOL, play.SHAKE_ON)
print("settings saved and loaded:", saved.read_text(encoding="utf-8"))

# 2. 설정창에서 끄면 벌판 모드도 안 흔들린다. V 키는 같은 값을 바꾼다.
app.state = "play"
g.dev.god = True
frames(3)
g.juice.shake(g, 6.0, 0.3)
assert g.shake <= 0 and not g.shake_on
g.key_down(sdl2.SDLK_v, keys)
assert play.SHAKE_ON is True and g.juice.shake_on
g.key_down(sdl2.SDLK_v, keys)
assert play.SHAKE_ON is False
play.SHAKE_ON = True
print("shake setting reaches the field mode")

# 3. 첫 판 팁은 정해진 때 보이고 두 번째 판에는 없다
app.runs = 0
app.new_run()
app.tips_on = True
seen = set()
for _ in range(40):
    g.dev.god = True
    g.clock += 1.0
    if app.tip():
        seen.add(app.tip())
assert len(seen) == len(screens.HORDE_TIPS), seen
g.clock = screens.HORDE_TIPS[0][0] + 1
app.draw()
save("final_tip")
app.new_run()
g.clock = screens.HORDE_TIPS[0][0] + 1
assert app.tip() is None
print("tips: first run only,", len(seen))

# 4. 창을 벗어나면 멈춘다
assert not app.paused
app.focus_lost()
assert app.paused
app.choose("설정")
pico2d.clear_canvas()
app.draw()
save("final_settings")
print("focus lost pauses")

# 5. 도움말
app.settings, app.help = False, True
pico2d.clear_canvas()
app.draw()
save("final_help")
print("check_final_polish OK")
