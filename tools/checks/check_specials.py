"""특수 좀비 점검: 등장표대로 나오는지, 자폭·돌진·분열·장갑·엘리트가 말한 대로 움직이는지.

    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_specials.py
"""
import os
from pathlib import Path

# check_horde 의 준비 부분(창·게임·frames)을 그대로 쓴다
_here = Path(__file__).resolve().parent
_setup = (_here / "check_horde.py").read_text(encoding="utf-8").split('frames(5)\nsave("title")')[0]
exec(compile(_setup, str(_here / "check_horde.py"), "exec"))

import specials

app.state = "play"
g.growth.need = lambda: 10 ** 9
waves = g.spawner


def step(n):
    for _ in range(n):
        app.update(1 / 60, keys)
    pico2d.clear_canvas()
    app.draw()


def alone(kind, dx, dy=0.0):
    """다른 좀비 없이 한 놈만."""
    g.zombies[:] = []
    waves.next_in = waves.wave_at = 10 ** 9
    g.specials.elite_at = 10 ** 9
    return waves.make(g, g.hero.x + dx, g.hero.y + dy, kind=kind)


def quiet():
    """총과 무기가 방해하지 않게."""
    g.gun_beat = lambda dt: None


g.dev.god = False
step(5)
quiet()
# 1. 등장표: 시간이 되기 전에는 안 나오고, 지나면 알림과 함께 나온다
g.clock = 10.0
assert all(g.specials.pick(g, 10.0) is None for _ in range(500))
got = {g.specials.pick(g, 400.0) for _ in range(600)}
assert {"bomber", "charger", "splitter", "armored"} <= got, got
g.zombies[:] = []
g.clock = 75.1
step(2)
assert any(z.kind == "bomber" for z in g.zombies) and g.news and "자폭" in g.news[0], g.news
print("schedule ok")

# 2. 자폭: 가까이 오면 터져서 주인공이 다친다
z = alone("bomber", 45)
g.hero.hp = 100.0
step(70)
assert not z.alive and g.specials.blasts >= 1 and g.hero.hp <= 90, (z.alive, g.hero.hp)
print("bomber: hp", g.hero.hp)

# 3. 돌진: 예고 후 빠르게 달려온다
g.hero.hp, g.hero.hurt = 100.0, 0.0
z = alone("charger", 180)
z.charge_rest = 0.0
step(20)
assert z.phase and z.phase[0] == "aim"
save("charger_aim")
x0 = z.x
step(75)
assert g.specials.charges == 1 and x0 - z.x > 120, (g.specials.charges, x0 - z.x)
print("charger: ran", round(x0 - z.x), "hp", g.hero.hp)

# 4. 분열: 쓰러지면 작은 놈 셋
g.dev.god = True
z = alone("splitter", 200)
z.health = 0.001
g.damage(z, 5.0, g.hero.x, g.hero.y)
assert sum(o.alive and o.kind == "spawnling" for o in g.zombies) == 3, [o.kind for o in g.zombies]
print("splitter ok")

# 5. 장갑: 몸통은 덜, 머리는 그대로
a, b = alone("armored", 300), None
b = waves.make(g, g.hero.x + 340, g.hero.y, kind="armored")
for o in (a, b):
    o.health = o.full_health = 1000.0
a.hurt(g.hero.x, g.hero.y, 100.0, "torso", 0, False, shot=True)
b.hurt(g.hero.x, g.hero.y, 100.0, "head", 0, False, shot=True)
body, head = 1000 - a.health, 1000 - b.health
assert body < head * 0.7, (body, head)
print(f"armored: body {body:.0f} head {head:.0f}")

# 6. 엘리트: 크고 질기고 회복약을 준다
z = alone("walker", 200)
soft, gems = z.soft, z.gems
g.specials.make_elite(g, z)
assert z.soft < soft / 2.5 and z.gems > gems and z.heavy
heals = len(g.heals)
z.health = 0.001
g.damage(z, 5.0, g.hero.x, g.hero.y)
assert len(g.heals) > heals
print("elite ok")

# 7. 모두 한 화면에 (눈으로 볼 사진)
g.zombies[:] = []
g.news = None
for i, kind in enumerate(("walker", "runner", "bomber", "charger", "splitter", "armored", "brute")):
    o = waves.make(g, g.hero.x - 240 + i * 80, g.hero.y + (90 if i % 2 else 60), kind=kind)
    o.pace = 0.0
    if kind == "walker":
        g.specials.make_elite(g, o)
step(3)
save("specials")
print("check_specials: OK")
