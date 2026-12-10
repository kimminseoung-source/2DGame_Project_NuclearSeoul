"""벌판 모드의 손 기술 점검: 직접 조준(머리 치명), 폭탄, 밀쳐내기, 타이밍 장전, 관련 카드.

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
app.state = "play"; g.dev.god = True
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
# 2. bomb
frames(60*3, draw_every=10, bot=True)
z = nearest(); k0 = g.kills
g.right_click(*g.screen_at(z.x, z.y)); step(10); step(20)
print("bomb: thrown", g.skills.bombs_thrown, "kills", g.kills-k0, "cd", round(g.skills.bomb_in,1))
assert g.skills.bombs_thrown == 1 and g.skills.bomb_in > 0
g.right_click(*g.screen_at(z.x, z.y)); assert g.skills.bombs_thrown == 1
# 3. push
g.key_down(sdl2.SDLK_q, keys); step(5)
assert g.skills.pushes == 1 and g.skills.push_in > 0
# 4. perfect reload
g.growth.start_reload(g, left=3); step(1)
for i in range(400):
    s = g.skills.reload_share(g)
    if s is None: break

    if 0.5 < s: g.key_down(sdl2.SDLK_r, keys); break
    step()
step(5)
print("perfect", g.skills.perfects, "hot", g.skills.hot)
assert g.skills.perfects == 1 and g.skills.hot
for k in ("deadeye", "headboom", "bomber"):
    g.growth.taken[k] = 1
frames(60*5, draw_every=5, bot=True)
# 소리: 기술마다 다른 소리, 총소리 변주, 배경음이 상황 따라 바뀐다
names = {n for _, n, _ in g.sounds.log}
for need in ("hit_flesh", "throw", "push", "reload_perfect", "shot"):
    assert need in names, need
shots = {r for (_, n, _), r in zip(g.sounds.log, g.sounds.real) if n == "shot"}
assert len(shots) >= 5 and any(r.startswith("hshot") for r in shots), shots
g.clock = 10.0; g.zombies = []; frames(60 * 4)
early = dict(g.music.vol)
g.clock = horde.BOSS_AT; frames(60 * 4, bot=True)
late = dict(g.music.vol)
print("music early", {k: round(v, 1) for k, v in early.items() if v > 0.05})
print("music boss ", {k: round(v, 1) for k, v in late.items() if v > 0.05}, "boss layer", round(g.music.boss_vol, 2))
assert late["bass"] > early["bass"] and g.music.boss_vol > 0.8
print("shot versions", sorted(shots))
print("check_horde_skills: OK")
