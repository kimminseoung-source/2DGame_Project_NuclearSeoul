"""Ranged infected prototype: authored key poses, independent glow, interruptible tell.

The alley mixes a few in (play.Game.new_arrival, 2026-11-26); the station defense never gets one.
tools/run_spitter_trial.py is the isolated trial.
"""
from math import atan2, cos, hypot, sqrt
from pathlib import Path

import pico2d
import ui
from area import near_blocks
from infected import Zombie
from settings import DOT, ROOT

WINDUP, RELEASE, RECOVER = .8, .16, 1.2
SHOT_SPEED, SHOT_RANGE, SHOT_DAMAGE = 180.0, 440.0, 12
ATTACK_RANGE = 230.0
ART = ROOT / 'assets/characters/previews/spitter_trial_v1'


def ray_rect_entry(x, y, ux, uy, rect):
    """Entry distance, including a start inside a wall (vision ray_hit returns EXIT)."""
    near, far = 0., float('inf')
    for p, u, lo, hi in ((x, ux, rect[0], rect[2]), (y, uy, rect[1], rect[3])):
        if abs(u) < 1e-9:
            if not lo <= p <= hi:
                return float('inf')
        else:
            a, b = (lo - p) / u, (hi - p) / u
            near, far = max(near, min(a, b)), min(far, max(a, b))
    return near if near <= far else float('inf')


def ray_circle_entry(x, y, ux, uy, cx, cy, radius):
    dx, dy = cx - x, cy - y
    along = dx * ux + dy * uy
    disc = radius * radius - (dx * dx + dy * dy - along * along)
    if dx * dx + dy * dy <= radius * radius:
        return 0.
    if disc < 0 or along < 0:
        return float('inf')
    return max(0., along - sqrt(disc))


EXTRA_BLOCKS = None           # (l, b, r, t) -> 막는 상자들. 벌판 모드가 건물·차를 넣는다
SPLASH = 18.0                 # px: landing within this of the hero hits him (= the tell's ring)
MOUTH = 40.0                  # px above the ground the gob leaves from (bodies are drawn +40)
POP_TIME = .28                # s the splat lasts where it lands


def landing(x, y, aim):
    """Where a gob from (x, y) at `aim` comes down: the aim (no further than SHOT_RANGE), or the
    first wall on the way. The tell and SpitShot both use this, so they always agree."""
    dx, dy = aim[0] - x, aim[1] - y
    length = hypot(dx, dy) or 1.
    ux, uy = dx / length, dy / length
    far = min(length, SHOT_RANGE)
    walls = near_blocks(min(x, x + ux * far) - SpitShot.radius, min(y, y + uy * far) - SpitShot.radius,
                        max(x, x + ux * far) + SpitShot.radius, max(y, y + uy * far) + SpitShot.radius)
    if EXTRA_BLOCKS is not None:
        walls = list(walls) + EXTRA_BLOCKS(min(x, x + ux * far), min(y, y + uy * far),
                                           max(x, x + ux * far), max(y, y + uy * far))
    wall = min((ray_rect_entry(x, y, ux, uy, (l - SpitShot.radius, b - SpitShot.radius,
                                              r + SpitShot.radius, t + SpitShot.radius))
                for l, b, r, t in walls), default=float('inf'))
    far = min(far, wall)
    return x + ux * far, y + uy * far, ux, uy, far


class SpitShot:
    """A lobbed gob (2026-11-27 사용자 "날아가다 떨어져서 거기서 펑 없어지면"): it arcs to the
    locked aim on the ground, its shadow running along the tell's line, and bursts where it lands.
    Only the burst hurts: the hero within SPLASH of it then."""
    radius = 3.

    def __init__(self, owner, aim):
        self.owner = owner
        self.x0 = self.x = owner.x + (owner.facing * 16 if getattr(owner, 'ranged', False) else 0.)
        self.y0 = self.y = owner.y
        self.lx, self.ly, self.ux, self.uy, self.dist = landing(self.x, self.y, aim)
        self.flight = max(.3, self.dist / SHOT_SPEED)
        self.peak = 26. + self.dist * .12
        self.age = 0.
        self.left = self.dist

    @property
    def height(self):
        f = min(1., self.age / self.flight)
        return MOUTH * (1 - f) + 4 * self.peak * f * (1 - f)

    def update(self, dt, game):
        self.age += dt
        f = min(1., self.age / self.flight)
        self.x, self.y = self.x0 + (self.lx - self.x0) * f, self.y0 + (self.ly - self.y0) * f
        self.left = self.dist * (1 - f)
        if f < 1.:
            return True
        hero = game.hero
        if not hero.dead and hypot(hero.x - self.lx, hero.y - self.ly) <= SPLASH:
            if not hero.invulnerable and not game.dev.god:
                game.spit_hit(self)
        if hasattr(game, 'effects'):
            game.effects.append(SpitPop(self.lx, self.ly))
        return False

    def draw(self, cx, cy):
        # Effect only: body art is never drawn in code.
        q = 1 / DOT
        gx, gy = round((self.x - cx) * DOT) / DOT, round((self.y - cy) * DOT) / DOT
        pico2d.draw_rectangle(gx - 2*q, gy - q, gx + 2*q, gy + q, 24, 28, 18, filled=True)   # shadow
        y = gy + self.height
        for ox, oy, r, colour in ((-self.ux * 5, 2, 1, (78, 112, 29)),
                                  (0, 0, 2, (117, 165, 31)), (0, 0, 1, (216, 246, 89))):
            px, py = round((gx + ox) * DOT) / DOT, round((y + oy) * DOT) / DOT
            pico2d.draw_rectangle(px - r*q, py - r*q, px + r*q, py + r*q, *colour, filled=True)


class SpitPop:
    """The splat where a gob lands: a puff and drops thrown out, gone in POP_TIME."""
    DROPS = ((1, 0), (.7, .7), (0, 1), (-.7, .7), (-1, 0), (-.7, -.7), (0, -1), (.7, -.7))

    def __init__(self, x, y):
        self.x, self.y, self.age = x, y, 0.

    def update(self, dt):
        self.age += dt
        return self.age < POP_TIME

    def draw(self, cx, cy):
        p, q = self.age / POP_TIME, 1 / DOT
        x, y = self.x - cx, self.y - cy
        if p < .4:
            r = (2 + p * 10) * q
            pico2d.draw_rectangle(x - r, y - r * .6, x + r, y + r * .6, 216, 246, 89, filled=True)
        for dx, dy in self.DROPS:
            d = SPLASH * (.3 + p * .8)
            px, py = round((x + dx * d) * DOT) / DOT, round((y + dy * d * .6) * DOT) / DOT
            colour = (117, 165, 31) if p < .6 else (78, 112, 29)
            pico2d.draw_rectangle(px - q, py - q, px + q, py + q, *colour, filled=True)

class SpitterLook:
    def __init__(self, folder=ART):
        names = ('idle', 'walk_a', 'walk_b', 'windup', 'release', 'recover', 'hurt', 'down')
        self.images = {key: pico2d.load_image(str(Path(folder) / f'{key}.png'))
                       for name in names for key in (name, name + '_glow')}

    def draw_pose(self, name, x, y, facing, glow=0.):
        k = 32 / 54
        flip = '' if facing > 0 else 'h'
        for key, alpha in ((name, 1.), (name + '_glow', glow)):
            if alpha <= 0:
                continue
            im = self.images[key]
            im.opacify(alpha)
            try:
                im.composite_draw(0, flip, x, y + (58 - 32) / k, 64/k, 64/k)
            finally:
                im.opacify(1.)


class Spitter(Zombie):
    ranged = True

    def __init__(self, look, x, y):
        super().__init__(look, x, y, crawler=False)
        self.pace = .65
        self.aim = (x + 1, y)

    @property
    def reach(self):
        return ATTACK_RANGE

    @property
    def speed(self):
        return 46.0  # no discovery sprint for this heavy mutant

    def hurt(self, from_x, from_y, damage=1, part='torso', push=55, stagger=False, shot=False):
        # Prototype has no crawler sheet; leg hits interrupt instead of making a fake crawl.
        return super().hurt(from_x, from_y, damage, 'torso' if part == 'legs' else part, push, stagger, shot=shot)

    def update(self, dt, hero, game):
        if self.state in ('windup', 'strike', 'recover'):
            self.time += dt
            self.spotted = max(0., self.spotted - dt)
            self.flash = max(0., getattr(self, 'flash', 0.) - dt)
            self.timer -= dt
            if self.timer <= 0:
                if self.state == 'windup':
                    if not hero.dead:
                        game.projectiles.append(SpitShot(self, self.aim))
                    self.state, self.timer = 'strike', RELEASE
                elif self.state == 'strike':
                    self.state, self.timer = 'recover', RECOVER
                else:
                    self.state = 'chase'
            return None
        old = self.state
        super().update(dt, hero, game)
        if self.state == 'windup' and old != 'windup':
            if hero is game.hero and not game.hero_sees(self):
                self.state = 'poised'  # don't launch the prototype from outside the player's view
            else:
                self.windup = self.timer = WINDUP
                self.aim = (hero.x, hero.y)  # locked now, never homes or tracks during the tell
                self.heading = atan2(hero.y - self.y, hero.x - self.x)
                self.facing = 1 if cos(self.heading) >= 0 else -1
        return None

    def draw_body(self, cx, cy):
        glow = 0.
        pose = 'idle'
        if self.state == 'dead':
            pose = 'down'
        elif self.state == 'windup':
            pose, glow = 'windup', .25 + .75 * max(0., 1 - self.timer / WINDUP)
        elif self.state == 'strike':
            pose, glow = 'release', 1.
        elif self.state == 'recover':
            pose = 'recover'
        elif self.state in ('flinch', 'stagger'):
            pose = 'hurt'
        elif self.state in ('chase', 'search'):
            pose = 'walk_a' if int(self.walk * 2) % 2 == 0 else 'walk_b'
        self.look.draw_pose(pose, self.x - cx, self.y - cy, self.facing, glow)
        if self.spotted > 0 and self.alive and self.show_marks:
            ui.world_text_center(self.x - cx, self.y - cy + 72, '!', (255, 220, 90), 22)
