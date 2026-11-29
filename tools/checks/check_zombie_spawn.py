"""Alley infected (2026-11-29 가+나+다, src/zombie_spawn.py + zombie_places.py; was the 2026-11-27 trickle).
Hidden window, seeded runs: the placed ones are in the open, outside the station and START_CLEAR of the
hero, none chasing; the top-up extras appear outside the screen, in the open, never in the station, and
stay at most CAP alive; a pack only past SHOTS_CALL shots and not inside PACK_COOLDOWN; far-off extras
are cleared, far-off placed ones stay; the whole Game.update path runs."""
import os
import random
import sys
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
os.chdir(ROOT)
import pico2d
import sdl2
from pico2d import pico2d as p2

create = p2.SDL_CreateWindow
p2.SDL_CreateWindow = lambda t, x, y, w, h, f: create(t, x, y, w, h, (f | sdl2.SDL_WINDOW_HIDDEN) & ~sdl2.SDL_WINDOW_SHOWN)
from settings import WIDTH, HEIGHT
pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
import area
import play
import zombie_places as zp
import zombie_spawn as zs
zs.ON = True                                 # as src/main.py does

fails = []
game = play.Game()
game.sounds.play = lambda *a, **k: None
DT = 1 / 60
want = sum(z['count'] for z in zp.PLACES.get(area.AREA, []))
in_station = lambda x, y: (lambda l, b, r, t: l <= x <= r and b <= y <= t)(*game.station_zone)

# placed at the start
counts = []
for seed in range(6):
    random.seed(seed)
    game.reset()
    counts.append(len(game.zombies))
    for z in game.zombies:
        if area.blocked(z.x, z.y) or in_station(z.x, z.y):
            fails.append(f'seed {seed}: placed one in a wall / the station at {z.x:.0f},{z.y:.0f}')
        if hypot(z.x - game.hero.x, z.y - game.hero.y) <= zp.START_CLEAR:
            fails.append(f'seed {seed}: placed {hypot(z.x - game.hero.x, z.y - game.hero.y):.0f}px from the hero')
        if z.state not in ('idle', 'wander', 'lying') or getattr(z, 'extra', False):
            fails.append(f'seed {seed}: placed one starts {z.state}')
if min(counts) < want - 2:
    fails.append(f'placed {counts}, want ~{want}')

# the top-up: the hero standing still for 10 min, extras only (placed cleared)
peak, all_log = 0, []
for seed in range(3):
    random.seed(seed)
    game.reset()
    game.zombies[:] = []
    for _ in range(int(600 / DT)):
        game.spawner.update(DT, game)
        game.clock += DT
        peak = max(peak, game.spawner.extras(game))
    all_log += game.spawner.log
if peak > zs.CAP or peak == 0:
    fails.append(f'extras peak {peak}, want 1..CAP {zs.CAP}')
inside = [e for e in all_log if e[3] < zs.OUT_MARGIN[0] * 0.5]
walled = [e for e in all_log if area.blocked(e[1], e[2])]
fenced = [e for e in all_log if in_station(e[1], e[2])]
if inside or walled or fenced:
    fails.append(f'{len(inside)} on screen, {len(walled)} in walls, {len(fenced)} in the station of {len(all_log)}')
outs = [e[3] for e in all_log] or [0]

# packs: none below SHOTS_CALL, one at it, none inside the cooldown
random.seed(11)
game.reset()
below = [game.spawner.on_gunshot(game, game.hero.x, game.hero.y) for _ in range(zs.SHOTS_CALL - 1)]
called = game.spawner.on_gunshot(game, game.hero.x, game.hero.y)
again = game.spawner.on_gunshot(game, game.hero.x, game.hero.y)
if any(below) or not called or again:
    fails.append(f'pack: below {below}, at SHOTS_CALL {called}, inside cooldown {again}')
zs.PACK_ON = False
game.reset()
if any(game.spawner.on_gunshot(game, game.hero.x, game.hero.y) for _ in range(zs.SHOTS_CALL + 2)):
    fails.append('pack called with PACK_ON off')
zs.PACK_ON = True

# clean-up: a far-off extra goes, a far-off placed one stays
game.reset()
game.spawner.next_in = 10 ** 6
far_x = game.cam[0] + game.view_w + zs.CULL_DIST + 200
extra = play.Zombie(game.zombie_look, far_x, game.hero.y); extra.extra = True
placed = play.Zombie(game.zombie_look, far_x, game.hero.y + 40)
game.zombies += [extra, placed]
game.spawner.cull_in = 0
game.spawner.update(DT, game)
if extra in game.zombies or placed not in game.zombies:
    fails.append(f'cull: extra kept {extra in game.zombies}, placed kept {placed in game.zombies}')

# the whole Game.update path runs with it on
random.seed(3)
game.reset()
keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
for _ in range(240):
    game.update(DT, keys)
game.draw()
pico2d.close_canvas()

print(f'placed {counts} (table {want}), extras {len(all_log)} in 3x10min standing, peak {peak} (CAP {zs.CAP}), '
      f'off screen by {min(outs):.0f}~{max(outs):.0f}px, pack at {zs.SHOTS_CALL} shots')
if fails:
    print('FAIL'); [print(' ', f) for f in fails]; sys.exit(1)
print('OK')
