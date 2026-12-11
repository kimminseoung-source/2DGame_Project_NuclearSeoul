"""새 카드 점검: 보조 무기 셋과 진화가 실제로 움직이는지, 카드가 다양하게 나오는지, 다시 뽑기·건너뛰기.

    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_arsenal.py
"""
import os
import random
from pathlib import Path

# check_horde 의 준비 부분(창·게임·frames)을 그대로 쓴다
_here = Path(__file__).resolve().parent
_setup = (_here / "check_horde.py").read_text(encoding="utf-8").split('frames(5)\nsave("title")')[0]
exec(compile(_setup, str(_here / "check_horde.py"), "exec"))

import arsenal
import growth
import horde_cards

app.state = "play"
g.dev.god = True
need = g.growth.need
g.growth.need = lambda: 10 ** 9
frames(60 * 4, draw_every=10, bot=True)
for key in arsenal.CARDS:
    assert key in growth.CARDS and growth.icon(key, 24, 0, 0, 1), ("card or icon missing", key)

# 1. 보조 무기·폭발탄·진화가 일을 한다
for key, n in (("drone", 3), ("mine", 3), ("bolt", 3), ("giant", 2), ("blast", 3), ("armor", 3),
               ("swarm", 1), ("thunder", 1),
               ("turret", 3), ("flash", 3), ("fortress", 1)):
    g.growth.taken[key] = n
kills = g.kills
g.clock = 200.0
for _ in range(20):
    frames(60, draw_every=6, bot=True)
    while sum(z.alive for z in g.zombies) < 25:
        g.spawner.make(g, *g.spawner.spot(g))
print("arsenal", g.arsenal.counts, "kills in 20 s", g.kills - kills)
assert all(g.arsenal.counts[k] > 0 for k in ("drone", "bolt", "blast", "turret")), g.arsenal.counts
# 지뢰·섬광탄은 좀비가 가까이 와야 하므로 따로: 코앞에 몇 놈 세워 둔다
before = dict(g.arsenal.counts)
g.zombies[:] = []
near = [g.spawner.make(g, g.hero.x + 90 + 12 * i, g.hero.y + 8 * i, kind="walker") for i in range(5)]
for z in near:
    z.health = z.full_health = 10 ** 6
g.arsenal.flash_in = g.arsenal.mine_in = 0.0
g.arsenal.update(g, 1 / 60)
assert g.arsenal.counts["flash"] > before["flash"] and all(z.state == "stagger" for z in near), [z.state for z in near]
mine = g.arsenal.mines[-1]
near[0].x, near[0].y, mine[2] = mine[0], mine[1], 1.0
g.arsenal.update(g, 1 / 60)
assert g.arsenal.counts["mine"] > before["mine"], g.arsenal.counts
print("flash stun and mine ok")
for z in near:
    z.health = z.full_health = 1.0
for _ in range(12):
    g.spawner.make(g, *g.spawner.spot(g))
g.arsenal.turret_in = 0.0
frames(70, draw_every=6, bot=True)
assert len(g.arsenal.drone_spots(g)) == 4
save("arsenal")

# 2. 방호 패드
assert abs(g.arsenal.armor_share(g) - 0.45) < 1e-6

# 3. 카드가 다양하게: 새 판에서 40번 뽑으면 여러 종류가 나오고 한 손에 겹침이 없다
for key in list(g.growth.taken):
    g.growth.taken[key] = 0
g.growth.level = 5
seen = set()
random.seed(9)
for _ in range(40):
    hand = horde_cards.deal(g.growth)
    assert len(hand) == len(set(hand)) == 3, hand
    seen |= set(hand)
print("kinds seen in 40 hands:", len(seen))
assert len(seen) >= 16, seen
g.growth.taken["bolt"] = g.growth.taken["crit"] = 2
assert "thunder" in horde_cards.deal(g.growth), "a ready evolution must be offered"

# 4. 다시 뽑기·건너뛰기
g.growth.taken["bolt"] = g.growth.taken["crit"] = 0
g.growth.need = need
g.growth.xp = g.growth.need()
for _ in range(240):
    app.update(1 / 60, keys)
    if g.growth.choice and g.growth.freeze <= 0:
        break
g.growth.skip_intro()
first = list(g.growth.choice)
for _ in range(40):                          # frames()는 카드를 골라 버리므로 직접 돌린다
    app.update(1 / 60, keys)
save("cards")
g.key_down(sdl2.SDLK_r, keys)
assert horde_cards.rerolls(g.growth) == 1 and g.growth.choice != first, (first, g.growth.choice)
g.growth.skip_intro()
g.key_down(sdl2.SDLK_r, keys)
g.growth.skip_intro()
g.key_down(sdl2.SDLK_r, keys)
assert horde_cards.rerolls(g.growth) == 0 and g.growth.choice
g.growth.skip_intro()
g.hero.hp = 50.0
l, t, r, b = horde_cards.BUTTONS["skip"]
g.press((l + r) / 2 * px.K, (t + b) / 2 * px.K)
assert g.growth.choice is None and g.hero.hp == 75.0, (g.growth.choice, g.hero.hp)
print("reroll x2, skip heals")
# 5. 강해지면 화력 단계가 오르고 총소리가 바뀐다. 가진 강화는 화면에 줄로 보인다
for key in list(g.growth.taken):
    g.growth.taken[key] = 0
g.juice.might = 0
g.grow_stronger()
assert g.might() == 0 and g.sounds.family["shot"][0].startswith("gun__")
for key, n in (("power", 3), ("hands", 3), ("split", 2), ("drone", 2), ("storm", 1)):
    g.growth.taken[key] = n
g.grow_stronger()
assert g.might() >= 3 and g.juice.might == g.might() and g.sounds.family["shot"][0].startswith("gunbig")
assert {"power", "hands", "split", "drone", "storm"} <= {k for k, _ in g.build_list()}
g.clock, g.news = 340.0, None
g.zombies[:] = []
for _ in range(25):
    g.spawner.make(g, *g.spawner.spot(g))
for _ in range(90):
    app.update(1 / 60, keys)
    if g.growth.paused:
        g.growth.choice, g.growth.freeze = None, 0.0
save("build")
print("might", g.might(), "build", g.build_list())
print("check_arsenal: OK")
