"""Alley arrivals from off screen (2026-11-27, src/zombie_spawn.py).
Hidden window, seeded runs of the real Game.update: no infected at the start; every arrival appears
outside the screen, in the open, never in the fenced station; the alive count stays at CAP for the
trickle (CAP + PACK_OVER with packs); a gunshot calls one pack of PACK size after PACK_DELAY, and no
second one inside PACK_COOLDOWN; those far off screen are cleared away."""
import os
import random
import sys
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
import zombie_spawn as zs
zs.ON = True                                 # as src/main.py does
zs.PACK_ON = True                            # packs are off in the game; their check still runs
zs.RAMP_TIME = 10 ** 9                       # the cap part: no ramp

fails = []
game = play.Game()
game.sounds.play = lambda *a, **k: None
DT = 1 / 60
peak, all_log = 0, []
for seed in range(6):
    random.seed(seed)
    game.reset()
    if game.zombies:
        fails.append(f'seed {seed}: {len(game.zombies)} infected at the start')
    game.hero.dead = 0
    for step in range(int(120 / DT)):        # two minutes, the hero standing still
        game.hero.hp = 10 ** 6
        game.spawner.update(DT, game)
        game.clock += DT
        peak = max(peak, sum(z.alive for z in game.zombies))
    all_log += game.spawner.log
    alive = sum(z.alive for z in game.zombies)
    if alive != zs.CAP:
        fails.append(f'seed {seed}: {alive} alive after 2 min, want CAP {zs.CAP}')
if peak > zs.CAP:
    fails.append(f'trickle peak {peak} > CAP {zs.CAP}')
inside = [e for e in all_log if e[3] < zs.OUT_MARGIN[0] * 0.5]
walled = [e for e in all_log if area.blocked(e[1], e[2])]
fenced = [e for e in all_log if (lambda l, b, r, t: l <= e[1] <= r and b <= e[2] <= t)(*game.station_zone)]
if inside or walled or fenced:
    fails.append(f'{len(inside)} on screen, {len(walled)} in walls, {len(fenced)} in the station of {len(all_log)}')
outs = [e[3] for e in all_log]

# gunshot pack
random.seed(11)
game.reset()
game.spawner.next_in = 10 ** 6               # no trickle: only the pack
called = game.spawner.on_gunshot(game, game.hero.x, game.hero.y)
again = game.spawner.on_gunshot(game, game.hero.x, game.hero.y)
before = len(game.zombies)
for _ in range(int((zs.PACK_DELAY - 0.1) / DT)):
    game.spawner.update(DT, game); game.clock += DT
early = len(game.zombies)
for _ in range(int(0.3 / DT)):
    game.spawner.update(DT, game); game.clock += DT
pack = len(game.zombies) - before
if not called or again:
    fails.append(f'gunshot called {called}, second inside cooldown {again}')
if early != before or not zs.PACK[0] <= pack <= zs.PACK[1]:
    fails.append(f'pack: {early - before} before the delay, {pack} after (want {zs.PACK})')
if any(e[3] < zs.OUT_MARGIN[0] * 0.5 - zs.PACK_SPREAD for e in game.spawner.log):
    fails.append('pack member on screen')
if not all(z.state == 'search' and z.target == (game.hero.x, game.hero.y) for z in game.zombies):
    fails.append('pack not heading for the shot')
game.clock += zs.PACK_COOLDOWN
if not game.spawner.on_gunshot(game, game.hero.x, game.hero.y):
    fails.append('no pack after the cooldown')

# a real shot through Game.fire calls it too
random.seed(12)
game.reset()
from weapons import WEAPONS
gun = next(w for w in WEAPONS.values() if w.get('shot'))
game.fire({'angle': 0.0, 'weapon': gun, 'from': (game.hero.x, game.hero.y)}, gun['shot'])
real_shot = len(game.spawner.pending)
if real_shot != 1:
    fails.append(f'Game.fire made {real_shot} pending packs')

# clean-up: one far away and idle goes, one far away hunting stays
game.reset()
game.spawner.next_in = 10 ** 6
far_x = game.cam[0] + game.view_w + zs.CULL_DIST + 200
idle = play.Zombie(game.zombie_look, far_x, game.hero.y)
hunter = play.Zombie(game.zombie_look, far_x, game.hero.y)
hunter.state = 'chase'                       # far off: cleared even chasing (2026-11-27)
near = play.Zombie(game.zombie_look, game.cam[0] + game.view_w + 60, game.hero.y)
game.zombies += [idle, hunter, near]
game.spawner.cull_in = 0
game.spawner.update(DT, game)
if idle in game.zombies or hunter in game.zombies or near not in game.zombies:
    fails.append(f'cull: idle kept {idle in game.zombies}, hunter kept {hunter in game.zombies}, near kept {near in game.zombies}')

# arrivals chase from the start
random.seed(5)
game.reset()
for _ in range(int(20 / DT)):
    game.spawner.update(DT, game); game.clock += DT
if not game.zombies or not all(z.state == 'chase' for z in game.zombies):
    fails.append(f'arrivals not chasing: {[z.state for z in game.zombies]}')
# the ramp: cap and gap at start / end
zs.RAMP_TIME = 300.0
sp = zs.Spawner()
c0, g0 = sp.ramp(); sp.age = 300.0; c1, g1 = sp.ramp()
if (c0, g0, c1, g1) != (zs.CAP, zs.EVERY, zs.CAP_MAX, zs.EVERY_MIN):
    fails.append(f'ramp {c0}{g0} -> {c1}{g1}')
zs.PACK_ON = False
random.seed(13)
game.reset()
if game.spawner.on_gunshot(game, game.hero.x, game.hero.y):
    fails.append('pack called with PACK_ON off')
zs.PACK_ON = True

# the whole Game.update path runs with it on
random.seed(3)
game.reset()
keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
for _ in range(240):
    game.update(DT, keys)
game.draw()
pico2d.close_canvas()

print(f'arrivals {len(all_log)} in 6x2min, trickle peak {peak} (CAP {zs.CAP}), '
      f'off screen by {min(outs):.0f}~{max(outs):.0f}px, pack {pack} after {zs.PACK_DELAY}s, '
      f'ramp cap {c0}->{c1} gap {g0}->{g1}, view {game.view_w:.0f}x{game.view_h:.0f}')
if fails:
    print('FAIL'); [print(' ', f) for f in fails]; sys.exit(1)
print('OK')
