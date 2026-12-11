"""벌판 모드의 손 기술 점검: 직접 조준(머리 치명), 폭탄·밀치기 없음, 장전 중 R은 효과 없음, 관련 카드, 줌.

    .venv\Scripts\python.exe tools/checks/run_hidden.py tools/checks/check_horde_skills.py
"""
import os
import random
from pathlib import Path

# check_horde 의 준비 부분(창·게임·frames)을 그대로 쓴다
_here = Path(__file__).resolve().parent
_setup = (_here / "check_horde.py").read_text(encoding="utf-8").split('frames(5)\nsave("title")')[0]
exec(compile(_setup, str(_here / "check_horde.py"), "exec"))

random.seed(3)
app.state = "play"; g.dev.god = True; g.growth.need = lambda: 10 ** 9      # 카드 화면이 뜨면 조준 점검이 멈춘다
def step(n=1):
    for i in range(n):
        app.update(1/60, keys); pico2d.clear_canvas(); app.draw()
frames(60*6, draw_every=10, bot=True)
def nearest():
    return min((z for z in g.zombies if z.alive), key=lambda z: (z.x-g.hero.x)**2+(z.y-g.hero.y)**2)
# 1. manual aim at head
k0 = g.kills; shots0 = g.growth.shots
z = nearest(); g.press(*g.screen_at(z.x, z.y+42))
assert g.holding and g.skills.power(g) > 1
for i in range(240):
    if not any(z.alive for z in g.zombies): break
    z = nearest(); g.aim = g.screen_at(z.x, z.y+42*getattr(z,"scale",1))
    step()

g.release(*g.aim)
print("aim: heads", g.skills.heads, "kills", g.kills-k0, "auto power", g.skills.power(g))
assert g.skills.heads > 0 and not g.holding
# 2. 폭탄·밀치기는 없다: 우클릭과 Q는 아무것도 안 한다
n0 = len(g.zombies); g.right_click(640, 200); g.key_down(sdl2.SDLK_q, keys); step(5)
assert not hasattr(g.skills, "throw") and not hasattr(g.skills, "push")
# 3. 장전 중 R은 아무 효과가 없다 (타이밍 장전은 뺐다)
g.growth.need = lambda: 10 ** 9                  # 카드 화면이 뜨면 장전이 멈춘다
frames(30)
while g.growth.reload is not None: step()
g.growth.start_reload(g, left=3); step(1)
while g.growth.reload is not None and g.skills.reload_share(g) < 0.5: step()
before = (g.growth.reload, g.growth.reloads_begun, g.ammo, g.skills.power(g))
g.key_down(sdl2.SDLK_r, keys)
assert (g.growth.reload, g.growth.reloads_begun, g.ammo, g.skills.power(g)) == before, "R changed a reload"
assert not hasattr(g.skills, "press_reload") and not hasattr(g.skills, "hot")
print("reload R: no effect, reload left", round(before[0], 2))
for k in ("deadeye", "headboom"):
    g.growth.taken[k] = 1
frames(60*5, draw_every=5, bot=True)
# 소리: 기술마다 다른 소리, 총소리 변주, 배경음이 상황 따라 바뀐다
names = {n for _, n, _ in g.sounds.log}
for need in ("hit_flesh", "shot"):
    assert need in names, need
shots = {r for (_, n, _), r in zip(g.sounds.log, g.sounds.real) if n == "shot"}
assert len(shots) >= 4 and all(s.startswith("gun") for s in shots), shots
g.clock = 10.0; g.zombies = []; frames(60 * 4)
early = dict(g.music.vol)
g.clock = horde.BOSS_AT; frames(60 * 4, bot=True)
late = dict(g.music.vol)
print("music early", {k: round(v, 1) for k, v in early.items() if v > 0.05})
print("music boss ", {k: round(v, 1) for k, v in late.items() if v > 0.05}, "boss layer", round(g.music.boss_vol, 2))
assert late["bass"] > early["bass"] and g.music.boss_vol > 0.8
print("shot versions", sorted(shots))
# 걸음: 평소보다 직접 조준 중에 느리다
_update, _push, _wet = g.spawner.update, g.field.push_out, g.field.in_puddle
g.spawner.update = lambda *a: None
g.field.push_out = lambda *a, **k: None; g.field.in_puddle = lambda *a: False
app.state = "play"; g.clock = 30.0
def walked(hold):
    g.zombies = []
    z = g.spawner.make(g, g.hero.x + 260, g.hero.y, kind="brute"); z.pace = 0.0
    z.health = z.full_health = 10 ** 9
    for i in range(sdl2.SDL_NUM_SCANCODES): keys[i] = 0
    if hold: g.press(900, 360)
    keys[sdl2.SDL_SCANCODE_D] = 1; step(30); x = g.hero.x; step(60); d = g.hero.x - x
    if hold:
        save("aiming")
        g.release(900, 360)
    keys[sdl2.SDL_SCANCODE_D] = 0; step(30)
    return d
free, aimed = walked(False), walked(True)
print(f"walk speed: auto {free:.0f} px/s, aiming {aimed:.0f} px/s ({aimed / free:.2f}x)")
assert 0.55 < aimed / free < 0.75, (free, aimed)
g.spawner.update, g.field.push_out, g.field.in_puddle = _update, _push, _wet
# 줌: 시작 1.5, +/- 키와 휠로 1.5~3, 마우스 좌표 -> 월드 -> 화면이 그대로
app.state = "play"; g.clock = 30.0; g.left = False
assert g.zoom_default == 1.5 and g.zoom_steps == (1.5, 2.0, 2.5, 3.0)
for _ in range(5): g.wheel(-1)
assert g.zoom == 1.5
worst = 0.0
for want in (1.5, 2.0, 2.5, 3.0):
    assert g.zoom == want, (g.zoom, want)
    for i in range(30):                          # 부드럽게 옮겨 가는 동안에도 그려진다
        step()
    assert g.zoom_shown == g.zoom
    k = g.zoom * horde.DOT
    for sx, sy in ((0, 0), (640, 360), (1279, 719), (200, 600)):
        bx, by = g.screen_at(*g.mouse_world(sx, sy))
        worst = max(worst, abs(bx - sx), abs(by - sy))
        # 그리는 쪽(캔버스 점 x 배율)과도 같은 자리인가
        wx, wy = g.mouse_world(sx, sy)
        dx = (wx - g.cam[0]) * horde.DOT * g.zoom
        dy = 720 - (wy - g.cam[1]) * horde.DOT * g.zoom
        worst_draw = max(abs(dx - sx), abs(dy - sy))
        assert worst_draw <= 1.001, worst_draw
    for _ in range(200):                         # 새 좀비는 늘 화면 밖
        x, y = g.spawner.spot(g)
        assert abs(x - g.hero.x) > g.view_w / 2 + 30 or abs(y - g.hero.y) > g.view_h / 2 + 30
    print(f"zoom {g.zoom}: canvas {g.canvas_size} view {g.view_w:.0f}x{g.view_h:.0f} world")
    g.key_down(sdl2.SDLK_EQUALS, keys)
assert g.zoom == 3.0
g.key_down(sdl2.SDLK_MINUS, keys); assert g.zoom == 2.5
g.wheel(-1); g.wheel(-1); g.wheel(-1); assert g.zoom == 1.5
print(f"aim round trip error {worst:.3f} px")
assert worst <= 1.001
print("check_horde_skills: OK")
