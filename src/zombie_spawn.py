"""Alley arrivals (2026-11-27 사용자 확정, docs/planning/GAME_LOOP_2026-11-27.md):
no infected placed beforehand; they keep coming in from just outside the screen, a gunshot calls a
pack from outside the screen on the side it was heard, and those that drift far off screen are
cleared away. The senses (seen 250, near 90, gunshot 400, walls hide) stay as they were.
The station defense keeps its own arrivals (play.spawn through the entrances)."""
import random
from math import atan2, cos, hypot, pi, sin

import area
from infected import SEEN_BEFORE_STRIKE

ON = False                   # src/main.py turns it on for the real game; off: the old fixed starts
                             # + director arrivals through entrances (what the older checks expect)
CAP = 20                     # alive at once at the start (the trickle stops here)
CAP_MAX = 40                 # ...rising to this (2026-11-27 기획: 시간이 갈수록 상한↑)
EVERY_MIN = (1.0, 2.0)       # ...and the gap between arrivals falling to this range
RAMP_TIME = 300.0            # s from the start to CAP_MAX / EVERY_MIN
CHASE = True                 # arrivals come straight for the hero (2026-11-27 기획: 감지 없이 처음부터 옴)
PACK_ON = False              # gunshot packs (2026-11-27 기획: 끔, 코드는 남김)
PACK_OVER = 5                # a gunshot pack may go this far past CAP
EVERY = (3.0, 5.0)           # s between trickle arrivals (random in this range)
FIRST_IN = 1.5               # s before the first one after a (re)start
PACK = (3, 5)                # infected in a gunshot pack
PACK_COOLDOWN = 12.0         # s before another gunshot calls another pack
PACK_DELAY = 1.2             # s from the warning groan to the pack stepping in (the tell)
PACK_SPREAD = 36             # px the pack stands around its spot
OUT_MARGIN = (40, 110)       # px outside the screen edge where they come in
CULL_DIST = 520              # px outside the screen edge past which one is cleared away
CULL_EVERY = 1.0             # s between clean-ups
TRIES = 40


def outside(cam, view, x, y):
    """How far (x, y) is outside the screen rectangle (0 inside)."""
    l, b = cam
    r, t = l + view[0], b + view[1]
    dx = max(l - x, 0, x - r)
    dy = max(b - y, 0, y - t)
    return hypot(dx, dy)


def spot(cam, view, toward=None, spread=pi / 3, rng=random, avoid=()):
    """An open spot OUT_MARGIN outside the screen. `toward`: an angle from the screen centre to
    prefer (within `spread`); falls back to any side. None if the whole ring is walled or off map."""
    cx, cy = cam[0] + view[0] / 2, cam[1] + view[1] / 2
    for k in range(TRIES):
        if toward is not None and k < TRIES * 3 // 4:
            a = toward + rng.uniform(-spread, spread)
        else:
            a = rng.uniform(-pi, pi)
        # from the centre along a, to the screen edge, then the margin further out
        ex = view[0] / 2 / max(abs(cos(a)), 1e-6)
        ey = view[1] / 2 / max(abs(sin(a)), 1e-6)
        d = min(ex, ey) + rng.uniform(*OUT_MARGIN)
        x, y = cx + cos(a) * d, cy + sin(a) * d
        if any(l <= x <= r and b <= y <= t for l, b, r, t in avoid):
            continue
        if area.blocked(x, y, area.BODY_PAD + 4) or outside(cam, view, x, y) < OUT_MARGIN[0] * 0.5:
            continue
        return x, y
    return None


class Spawner:
    def __init__(self):
        self.age = 0.0               # s since the (re)start: drives the ramp
        self.next_in = FIRST_IN
        self.pack_ready = 0.0        # clock time after which a gunshot may call a pack
        self.pending = []            # [(time it steps in, x, y, size, noise spot)]
        self.cull_in = CULL_EVERY
        self.made = self.packs = self.culled = 0
        self.log = []                # (kind, x, y, outside px) of every arrival: for the checks

    def on_gunshot(self, game, x, y):
        """A gunshot at (x, y): a pack from outside the screen on that side, after a warning."""
        if not PACK_ON or game.clock < self.pack_ready:
            return False
        cam, view = tuple(game.cam), (game.view_w, game.view_h)
        cx, cy = cam[0] + view[0] / 2, cam[1] + view[1] / 2
        hero = game.hero
        # the side it was heard: from the screen centre toward the shot (the aim when it is the hero)
        toward = atan2(y - cy, x - cx) if hypot(x - cx, y - cy) > 30 else game.look
        p = spot(cam, view, toward, avoid=game.zombie_keep_out())
        if p is None:
            return False
        self.pack_ready = game.clock + PACK_COOLDOWN
        size = random.randint(*PACK)
        self.pending.append((game.clock + PACK_DELAY, p[0], p[1], size, (x, y)))
        game.sounds.play("ai_infected_scream", 0.8, at=p)      # the tell: something answers out there
        if self.packs == 0:
            game.message = "총소리에 무리가 몰려온다"
        return True

    def ramp(self):
        """(cap, gap range) now: from CAP / EVERY at the start to CAP_MAX / EVERY_MIN at RAMP_TIME."""
        k = min(1.0, self.age / RAMP_TIME)
        cap = round(CAP + (CAP_MAX - CAP) * k)
        gap = tuple(a + (b - a) * k for a, b in zip(EVERY, EVERY_MIN))
        return cap, gap

    def update(self, dt, game):
        self.age += dt
        cap, gap = self.ramp()
        cam, view = tuple(game.cam), (game.view_w, game.view_h)
        alive = sum(z.alive for z in game.zombies)
        # a called pack steps in
        for item in [p for p in self.pending if p[0] <= game.clock]:
            self.pending.remove(item)
            _, x, y, size, noise = item
            room = CAP + PACK_OVER - alive
            for _ in range(max(0, min(size, room))):
                for _ in range(10):
                    qx, qy = x + random.uniform(-PACK_SPREAD, PACK_SPREAD), y + random.uniform(-PACK_SPREAD, PACK_SPREAD)
                    if not area.blocked(qx, qy):
                        break
                else:
                    qx, qy = x, y
                z = game.new_arrival(qx, qy)
                z.state, z.target, z.memory = "search", noise, 8.0
                self.add(game, z, "pack")
                alive += 1
            self.packs += 1
            game.sounds.play("ai_infected_groan_1", 0.9, at=(x, y))
        # the steady trickle
        self.next_in -= dt
        if self.next_in <= 0:
            self.next_in = random.uniform(*gap)
            if alive < cap:
                p = spot(cam, view, avoid=game.zombie_keep_out())
                if p is not None:
                    z = game.new_arrival(*p)
                    if CHASE:                                 # straight for the hero
                        z.state, z.seen_time = "chase", SEEN_BEFORE_STRIKE
                    elif game.senses:                         # wanders somewhere near the hero
                        h = game.hero
                        z.state, z.target, z.memory = "search", (h.x + random.uniform(-200, 200),
                                                                 h.y + random.uniform(-160, 160)), 8.0
                    self.add(game, z, "trickle")
        # clear away those far off screen (not one after the hero)
        self.cull_in -= dt
        if self.cull_in <= 0:
            self.cull_in = CULL_EVERY
            keep = []
            for z in game.zombies:
                far = outside(cam, view, z.x, z.y) > CULL_DIST
                hunting = z.alive and z.state in ("poised", "windup", "strike", "recover")
                if far and not hunting:                       # far off: gone, chasing or not
                    self.culled += 1
                    continue
                keep.append(z)
            game.zombies[:] = keep

    def add(self, game, z, kind):
        game.zombies.append(z)
        self.made += 1
        self.log.append((kind, z.x, z.y, outside(tuple(game.cam), (game.view_w, game.view_h), z.x, z.y)))
        if kind == "trickle":
            game.sounds.play("alert", 0.5, at=(z.x, z.y))
