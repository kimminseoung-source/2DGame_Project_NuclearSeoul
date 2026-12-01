"""Alley infected (2026-11-29 사용자 가+나+다안, docs/plans/2026-11-29_총소리_좀비배치.md; was the
2026-11-27 off-screen trickle that came straight for the hero - too much like a survivors-like):
- 가) placed at the start (place): wandering, standing and lying ones, by zone. Nobody comes for the
  hero until it sees or hears him (infected.py senses: seen 250, near 90, gunshot 400 / 800 to look).
- 나) the zones and their counts live in zombie_places.py, apart from the map (to be redrawn).
- 다) a weak top-up from off screen: only when the hero stays in one place (a STAY_CELL square) for
  STAY_AFTER s, or fires SHOTS_CALL rounds inside SHOT_WINDOW s (then a pack from the side of the
  shot, after a scream). At most CAP of these extras alive; the far-off ones among them are cleared.
The station defense keeps its own arrivals (play.spawn through the entrances)."""
import sound
import random
from math import atan2, cos, hypot, pi, sin

import area
import zombie_places
from infected import CRAWLER_SHARE, SEEN_BEFORE_STRIKE, Zombie  # SEEN_...: the perf checks use it

ON = False                   # src/main.py turns it on for the real game; off: the old fixed starts
                             # + director arrivals through entrances (what the older checks expect)
CHASE = False                # extras come straight for the hero (2026-11-27 안; 2026-11-29 끔: they look about)
CAP = 10                     # extras alive at once (12-01: was 6; 11-27: 20 rising to 40)
EVERY = (9.0, 15.0)          # s between extras while the hero lingers (12-01: was 14-22; 11-27: 3-5 always)
FIRST_IN = 4.0               # s from the pressure starting to the first extra
STAY_CELL = 360              # px: the square the hero "stays" in
STAY_AFTER = 35.0            # (12-01: was 45) s in one square before extras start coming
SHOT_WINDOW = 20.0           # s back that shots are counted
SHOTS_CALL = 6               # shots inside SHOT_WINDOW that call a pack (the pistol starts with 3)
PACK_ON = True               # gunshot packs (2026-11-29: on again, only past SHOTS_CALL)
PACK_OVER = 2                # a pack may go this far past CAP
PACK = (3, 4)                # infected in a gunshot pack (12-01: was 2-3)
PACK_COOLDOWN = 25.0         # s before another pack (was 12)
PACK_DELAY = 1.2             # s from the warning scream to the pack stepping in (the tell)
PACK_SPREAD = 36             # px the pack stands around its spot
OUT_MARGIN = (40, 110)       # px outside the screen edge where they come in
CULL_DIST = 520              # px outside the screen edge past which an extra is cleared away
CULL_EVERY = 1.0             # s between clean-ups
TRIES = 40


def rewards(name=None):
    """(x, y, kind) supplies laid beside the dangerous zones of this area (zombie_places.py)."""
    return [tuple(r) for z in zombie_places.PLACES.get(name or area.AREA, []) for r in z.get("reward", ())]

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
        self.age = 0.0               # s since the (re)start
        self.next_in = FIRST_IN
        self.pack_ready = 0.0        # clock time after which a gunshot may call a pack
        self.pending = []            # [(time it steps in, x, y, size, noise spot)]
        self.cull_in = CULL_EVERY
        self.made = self.packs = self.culled = 0
        self.log = []                # (kind, x, y, outside px) of every arrival: for the checks
        self.placed = []             # (zone name, kind, x, y) of each placed one: for the checks
        self.shots = []              # clock times of recent shots
        self.cell, self.stay = None, 0.0

    def place(self, game, name=None):
        """The infected standing in the area at the start (zombie_places.PLACES), none near the hero."""
        out, keep_out = [], game.zombie_keep_out()
        hx, hy = game.hero.x, game.hero.y
        for zone in zombie_places.PLACES.get(name or area.AREA, []):
            l, b, r, t = zone["zone"]
            kinds = list(zone["kinds"].items())
            for _ in range(zone["count"]):
                for _ in range(zombie_places.SPREAD_TRIES):
                    x, y = random.uniform(l, r), random.uniform(b, t)
                    if (not area.blocked(x, y, area.BODY_PAD + 4)
                            and hypot(x - hx, y - hy) > zombie_places.START_CLEAR
                            and not any(kl <= x <= kr and kb <= y <= kt for kl, kb, kr, kt in keep_out)
                            and all(hypot(x - z.x, y - z.y) > zombie_places.MIN_APART for z in out)):
                        break
                else:
                    continue                                  # the zone is full: one fewer
                roll, kind = random.random(), kinds[-1][0]
                for k, share in kinds:
                    if roll < share:
                        kind = k
                        break
                    roll -= share
                far = hypot(x - hx, y - hy) > zombie_places.RANGED_CLEAR
                if far and random.random() < zombie_places.RANGED_SHARE:     # a ranged spitter (12-01)
                    from spitter import Spitter
                    z, kind = Spitter(game.spitter_look, x, y), "ranged"
                else:
                    z = Zombie(game.zombie_look, x, y, crawler=kind != "lying" and random.random() < CRAWLER_SHARE)
                if kind == "lying":
                    z.prone = False                           # lies down, gets up on its legs
                    z.lie_down()
                elif kind == "wander":
                    z.wander()
                out.append(z)
                self.placed.append((zone["name"], kind, x, y))
        return out

    def recent_shots(self, now):
        self.shots = [t for t in self.shots if now - t <= SHOT_WINDOW]
        return len(self.shots)

    def on_gunshot(self, game, x, y):
        """A gunshot at (x, y): counted; past SHOTS_CALL in SHOT_WINDOW, a pack from outside the
        screen on that side, after a warning scream."""
        self.shots.append(game.clock)
        if not PACK_ON or game.clock < self.pack_ready or self.recent_shots(game.clock) < SHOTS_CALL:
            return False
        cam, view = tuple(game.cam), (game.view_w, game.view_h)
        cx, cy = cam[0] + view[0] / 2, cam[1] + view[1] / 2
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

    def extras(self, game):
        return sum(z.alive and getattr(z, "extra", False) for z in game.zombies)

    def lingering(self, dt, game):
        """True once the hero has stayed STAY_AFTER s in the same STAY_CELL square."""
        h = game.hero
        cell = (int(h.x // STAY_CELL), int(h.y // STAY_CELL))
        if cell != self.cell:
            self.cell, self.stay = cell, 0.0
            self.next_in = max(self.next_in, FIRST_IN)
        self.stay += dt
        return self.stay >= STAY_AFTER

    def update(self, dt, game):
        self.age += dt
        cam, view = tuple(game.cam), (game.view_w, game.view_h)
        extra = self.extras(game)
        # a called pack steps in
        for item in [p for p in self.pending if p[0] <= game.clock]:
            self.pending.remove(item)
            _, x, y, size, noise = item
            room = CAP + PACK_OVER - extra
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
                extra += 1
            self.packs += 1
            if not sound.TIDY:                                 # 2026-11-29: 생길 때 소리 없음
                game.sounds.play("ai_infected_groan_1", 0.9, at=(x, y))
        # the weak top-up: only while the hero lingers in one place
        if self.lingering(dt, game):
            self.next_in -= dt
            if self.next_in <= 0:
                self.next_in = random.uniform(*EVERY)
                if extra < CAP:
                    p = spot(cam, view, avoid=game.zombie_keep_out())
                    if p is not None:
                        z = game.new_arrival(*p)
                        if CHASE:
                            z.state, z.seen_time = "chase", 0.5
                        elif game.senses:                     # wanders somewhere near the hero
                            h = game.hero
                            z.state, z.target, z.memory = "search", (h.x + random.uniform(-200, 200),
                                                                     h.y + random.uniform(-160, 160)), 8.0
                        self.add(game, z, "trickle")
        # clear away the extras far off screen (the placed ones stay where they are)
        self.cull_in -= dt
        if self.cull_in <= 0:
            self.cull_in = CULL_EVERY
            keep = []
            for z in game.zombies:
                far = getattr(z, "extra", False) and outside(cam, view, z.x, z.y) > CULL_DIST
                hunting = z.alive and z.state in ("poised", "windup", "strike", "recover")
                if far and not hunting:
                    self.culled += 1
                    continue
                keep.append(z)
            game.zombies[:] = keep

    def add(self, game, z, kind):
        z.extra = True
        game.zombies.append(z)
        self.made += 1
        self.log.append((kind, z.x, z.y, outside(tuple(game.cam), (game.view_w, game.view_h), z.x, z.y)))
        if kind == "trickle" and not sound.TIDY:          # 2026-11-29: 생길 때 소리 없음
            game.sounds.play("alert", 0.5, at=(z.x, z.y))