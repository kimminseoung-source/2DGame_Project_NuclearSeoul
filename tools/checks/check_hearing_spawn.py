"""총소리 B안 + 등장 가+나+다 (2026-11-29, docs/plans/2026-11-29_총소리_좀비배치.md). Hidden window, the
real Game.update and Game.fire (pistol). One infected on an open row, its back to the hero:
- 300 px: comes for the hero (alert/search, closer after 4 s), never "investigate"
- 600 px: walks (no run) to the shot spot, looks round 2~3 s, goes back to what it was doing;
  a second shot while it looks round brings it (search)
- 600 px behind a wall: still goes, to a misplaced spot (MUFFLED_OFFSET)
- 900 px: nothing
- lying: stays down with the hero 200 px off; gets up (RISE_TIME) and chases at WAKE_NEAR;
  a shot 600 px off gets it up and over to look
- placed count = the table (zombie_places.py)
- top-up: none before STAY_AFTER s standing, some after; none while moving on; at most CAP;
  SHOTS_CALL shots call a pack from the side of the shot, heading for it."""
import os
import random
import sys
from math import atan2, hypot, pi
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
os.chdir(ROOT)
import pico2d
import sdl2
from settings import WIDTH, HEIGHT, ZOMBIE_SPEED
pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
import area
import infected
import play
import zombie_places as zp
import zombie_spawn as zs
from weapons import WEAPONS
zs.ON = True

DT = 1 / 60
ROW = 610                                   # an open row of the alley (street between the blocks)
keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()
gun = WEAPONS['pistol']
fails, out = [], {}
game = play.Game()
game.sounds.play = lambda *a, **k: None
real_between = area.blocks_between
open_ground = lambda *a, **k: []


def setup(gap, kind='idle'):
    random.seed(1)
    game.reset()
    game.spawner.update = lambda dt, g: None          # only this one infected
    game.hero.x, game.hero.y = 100.0, ROW
    game.hero.hp = 10 ** 6
    z = play.Zombie(game.zombie_look, game.hero.x + gap, ROW)
    z.prone, z.pace, z.heading, z.turn_in = False, 1.0, 0.0, 99   # its back to the hero
    if kind == 'lying':
        z.lie_down()
    game.zombies[:] = [z]
    if not game.senses:
        game.toggle_senses()
    play.blocks_between = infected.blocks_between = area.blocks_between = open_ground
    return z


def shoot():
    game.ammo = 99 if hasattr(game, 'ammo') else None
    game.fire({'angle': pi / 2, 'weapon': gun, 'from': (game.hero.x, game.hero.y)}, gun['shot'])


def run(sec, z=None, log=None):
    for _ in range(int(sec / DT)):
        game.hero.hp = 10 ** 6
        x, y = (z.x, z.y) if z else (0, 0)
        game.update(DT, keys)
        if log is not None and z:
            log.append((z.state, hypot(z.x - x, z.y - y) / DT))


# 300: comes
z = setup(300)
shoot(); run(0.1)
first = z.state
d0 = hypot(z.x - game.hero.x, z.y - game.hero.y)
log = []; run(4, z, log)
out['300'] = f'{first} -> {z.state}, {d0:.0f}->{hypot(z.x - game.hero.x, z.y - game.hero.y):.0f}px'
if first not in ('alert', 'search', 'chase') or any(s == 'investigate' for s, _ in log) \
        or hypot(z.x - game.hero.x, z.y - game.hero.y) > d0 - 100:
    fails.append(f'300 px: {out["300"]}')

# 600: walks over, looks round, goes back
z = setup(600)
shot_at = (game.hero.x, game.hero.y)
shoot(); run(0.05)
first = z.state
game.hero.x, game.hero.y = 60.0, 300.0           # out of its sight (310 px off)
log = []; t = 0.0; arrive = look = None
while t < 30:
    run(DT, z, log); t += DT
    if look is None and z.state == 'lookaround':
        look, arrive = t, hypot(z.x - shot_at[0], z.y - shot_at[1])
    if look is not None and z.state != 'lookaround':
        break
look_len = t - look if look is not None else -1
top = max((v for s, v in log if s == 'investigate'), default=0)
out['600'] = (f'{first}, arrived {arrive and round(arrive)}px from the shot after {look and round(look, 1)}s, '
              f'looked round {look_len:.2f}s, then {z.state}, top speed {top:.0f}px/s (walk {ZOMBIE_SPEED})')
if first != 'investigate' or arrive is None or arrive > 15 or not 1.95 <= look_len <= 3.05 \
        or z.state != 'idle' or top > ZOMBIE_SPEED * 1.05:
    fails.append(f'600 px: {out["600"]}')

# 600, a second shot while it looks round: it comes
z = setup(600)
shoot(); game.hero.x, game.hero.y = 60.0, 300.0
for _ in range(int(30 / DT)):
    run(DT)
    if z.state == 'lookaround':
        break
game.hero.x, game.hero.y = 100.0, ROW
shoot(); run(0.05)
out['600 again'] = z.state
if z.state not in ('search', 'chase'):
    fails.append(f'600 px second shot: {z.state}')

# 600 behind a wall: still goes, the spot misplaced
z = setup(600)
wall = (380, ROW - 60, 400, ROW + 60)
area.blocks_between = lambda *a, **k: [wall]
shoot(); run(0.05)
off = hypot(z.target[0] - 100, z.target[1] - ROW) if z.target else -1
out['600 wall'] = f'{z.state}, spot off by {off:.0f}px'
if z.state != 'investigate' or not 0 < off <= play.MUFFLED_OFFSET * 1.5:
    fails.append(f'600 px behind a wall: {out["600 wall"]}')
area.blocks_between = open_ground

# 900: nothing
z = setup(900)
shoot(); log = []; run(3, z, log)
out['900'] = z.state
if any(s != 'idle' for s, _ in log):
    fails.append(f'900 px: {sorted(set(s for s, _ in log))}')

# lying
z = setup(200, 'lying'); run(2)
stays = z.state
game.hero.x = z.x - (infected.WAKE_NEAR - 20)
t, rise = 0.0, None
while t < 3:
    run(DT); t += DT
    if rise is None and z.state == 'rise':
        rise = t
    if rise is not None and z.state != 'rise':
        break
rise_len = t - rise if rise is not None else -1
out['lying'] = f'200px: {stays}; {infected.WAKE_NEAR - 20}px: up in {rise_len:.2f}s -> {z.state}'
if stays != 'lying' or not abs(rise_len - infected.RISE_TIME) < 0.05 or z.state not in ('chase', 'poised', 'windup'):
    fails.append(f'lying: {out["lying"]}')
z = setup(600, 'lying')
shoot(); run(0.05); first = z.state
run(infected.RISE_TIME + 0.1)
out['lying 600 shot'] = f'{first} -> {z.state}'
if first != 'rise' or z.state != 'investigate':
    fails.append(f'lying, shot 600 px: {out["lying 600 shot"]}')
play.blocks_between = infected.blocks_between = area.blocks_between = real_between

# placed count
random.seed(2)
game.reset()
want = sum(p['count'] for p in zp.PLACES.get(area.AREA, []))
kinds = {}
for _, k, _, _ in game.spawner.placed:
    kinds[k] = kinds.get(k, 0) + 1
out['placed'] = f'{len(game.zombies)} of {want} {kinds}'
if len(game.zombies) != want or any(z.state == 'chase' for z in game.zombies):
    fails.append(f'placed: {out["placed"]}')


# top-up: standing, moving on, cap
def topup(sec, move_every=None):
    random.seed(4)
    game.reset()
    game.zombies[:] = []
    sp, first, peak, t = game.spawner, None, 0, 0.0
    spots = [(100.0, ROW), (700.0, ROW), (1300.0, ROW), (700.0, 190.0)]
    while t < sec:
        if move_every and int(t / move_every) != int((t - DT) / move_every):
            game.hero.x, game.hero.y = spots[int(t / move_every) % len(spots)]
        sp.update(DT, game); game.clock += DT; t += DT
        if first is None and sp.made:
            first = t
        peak = max(peak, sp.extras(game))
    return first, sp.made, peak


first, made, peak = topup(600)
moved = topup(300, move_every=30)
out['top-up'] = (f'standing: first after {first and round(first, 1)}s, {made} in 10 min, peak {peak}; '
                 f'moving every 30s: {moved[1]}')
if first is None or first < zs.STAY_AFTER or peak > zs.CAP or moved[1] != 0:
    fails.append(f'top-up: {out["top-up"]}')

# shots call a pack from the side of the shot
random.seed(6)
game.reset()
game.zombies[:] = []
game.hero.x, game.hero.y = 700.0, ROW             # mid-map, the camera on him
game.cam = [game.hero.x - game.view_w / 2, game.hero.y - game.view_h / 2]; game.clamp_camera()
cx, cy = game.cam[0] + game.view_w / 2, game.cam[1] + game.view_h / 2
shot = (cx + 250, cy)                             # a shot heard to the right of the screen centre
game.look = 0.0
for i in range(zs.SHOTS_CALL):
    game.spawner.on_gunshot(game, *shot)
    game.clock += 1.0
pending = len(game.spawner.pending)
for _ in range(int((zs.PACK_DELAY + 0.2) / DT)):
    game.spawner.update(DT, game); game.clock += DT
pack = [z for z in game.zombies if getattr(z, 'extra', False)]
sides = [abs((atan2(z.y - cy, z.x - cx) - 0.0 + pi) % (2 * pi) - pi) for z in pack]
out['pack'] = (f'{zs.SHOTS_CALL} shots in {zs.SHOTS_CALL}s: {pending} pending, {len(pack)} came, '
               f'side off the aim up to {max(sides, default=0):.2f} rad')
if pending != 1 or not zs.PACK[0] <= len(pack) <= zs.PACK[1] or max(sides, default=9) > pi / 3 + 0.4 \
        or not all(z.state == 'search' and z.target == shot for z in pack):
    fails.append(f'pack: {out["pack"]}')

game.draw()
pico2d.close_canvas()
for k, v in out.items():
    print(f'{k}: {v}')
if fails:
    print('FAIL'); [print(' ', f) for f in fails]; sys.exit(1)
print('OK')
