"""Red-jacket hero in the default game (2026-11-25, docs/plans/2026-11-25_권총주인공_기본연결.md).

Gun in hand -> the D pistol look (8 contact walk keys, FACE-R1 shared head, moving shot keeps the
legs walking). A melee weapon in hand -> the red-jacket melee look (6 walk keys, 3 cut keys).
Q / the bag swaps weapons as before; the drawing follows the weapon in hand.
Ported from tools/pistol_flow_look.py, pistol_gait_look.py, run_pistol_comparison.py (D, refined)
and run_redjacket_trial.py, so the game does not import tools/. Only left/right art exists:
up/down are the side view, backwards replays the walk, a roll shows `settle` + the old afterimages.
BUSAN_HERO=sword keeps the old 3D sword hero.
"""
import json
from math import atan2, ceil, cos, hypot, pi, sin

import pico2d

import growth
import weapons
from play import Game
from rifle_look import make_rifle_look
from settings import DOT, ROOT

PREV = ROOT / "assets/characters/previews"
FLOW = PREV / "hero_pistol_flow_v3"        # fall/down art and the base muzzle points
GAIT = PREV / "hero_pistol_gait_v4"        # D: stride lengths and walk muzzles
IDENTITY = GAIT / "identity"               # FACE-R1: one head drawing shared by all of these
MELEE = PREV / "hero_redjacket_motion_v1"
K = 32 / 54                                # art px -> world, as in the trials

# Pistol recoil feel (2026-11-27 "몸이 뒤로 밀리는걸 없애는게 좋을듯, 너무 약하다, 어색하다",
# docs/plans/2026-11-27_권총_반동.md). The body no longer steps back (weapons.py lunge 0);
# the kick is the view thrown back along the shot, a bigger flash and a spent case instead.
# The numbers live in the gun table (weapons.py pistol "shot" "recoil", 2026-11-27).
# the kick is read from the gun in hand's shot["recoil"] (fire); these are the main gun's, for checks
RECOIL_SHAKE = weapons.WEAPONS[weapons.MAIN_GUN]["shot"]["recoil"]["shake"]            # canvas px thrown back
RECOIL_SHAKE_TIME = weapons.WEAPONS[weapons.MAIN_GUN]["shot"]["recoil"]["shake_time"]  # s to settle
RECOIL_HITSTOP = weapons.WEAPONS[weapons.MAIN_GUN]["shot"]["recoil"]["hitstop"]        # s: one frame
# 2026-11-28 "총쏠때 화면 흔들림이 심해서 멀미남" (docs/plans/2026-11-28_손맛_묶음.md): the view no
# longer moves for a shot (weapons.py shake 0, `jolt` below keeps the stop but not the shake while a
# gun is in hand). The kick is local: the gun end of the drawing and a sight that opens.
CASE_LIFE = 15.0         # s a spent case lies (손맛 ⑨: they pile up; 15 s like the bodies), the last CASE_FADE fading
CASE_FADE = 1.0
CASE_MAX = 50            # cases on the ground at once; past this the oldest goes
CASE_SPEED = (55., 70.)  # world px/s: out sideways (behind the gun), up
CASE_SCATTER = (.45, .3, 5.)   # 2026-11-28 "살짝 다른위치로": +-share of the sideways / up speed, +-px of the floor
CASE_GRAVITY = 420.      # world px/s^2
GUN_COLS = 8             # art px from the muzzle back: the hand and gun (muzzle x 43.5, body middle 32)
GUN_KICK_PX = 1          # art px the gun end jumps back on a shot (1.5 canvas px at the default zoom)...
GUN_KICK_TIME = .08      # ...and is home again after this many s
DRY_SHAKE_TIME = .12     # s the gun end shakes 1 art px either way on an empty click (손맛 ④)
DRY_SHAKE_HZ = 40        # flips per s
# 2026-11-28 사용자 "연결함": the sight IS the stray. Its ticks sit at the real spread at the cursor
# (weapons.spread_at: hip / right-button aim, 레이저 카드 included) plus the bloom from rapid fire,
# which the same aim and laser share scale. SIGHT_GAP is only the least it is drawn at.
SIGHT_GAP = 2            # canvas px: the ticks never closer than this
SIGHT_TICK = 3           # canvas px each tick is long
SIGHT_KICK = 5.6         # world px of stray at the cursor added per shot, hip-fire, no laser (~5 canvas px)...
SIGHT_MAX = 34.          # ...up to this much, rapid fire adding up (~30 canvas px)
SIGHT_SETTLE = 45.       # world px/s it closes again
SIGHT_C = (236, 228, 206)
GUN_HIT_STOP = 1 / 60    # s: the most a gun hit stops the world (head kills: play.HEAD_HITSTOP)
SPREAD_REF = 150.        # world px: spread_now() is the stray this far out (about mid-screen: as before)
BULLET_SPEED = 2600.     # world px/s the drawn bullet flies (the hit is settled at once - see Bullet)
BULLET_LEN = 26.         # world px of its streak
BULLET_HEAD, BULLET_TAIL = (242, 181, 68), (217, 130, 43)   # ART_BIBLE 불빛 #F2B544 -> #D9822B
# 사격 손맛 A/B 시험 (2026-12-01, docs/plans/2026-12-01_사격손맛_AB.md). 기본(빈 값)은 지금 게임 그대로.
#  A = 총 끝만 1px 반동 + 탄 빛줄기 (섬광·탄피·발사음·명중 튐·조준점 벌어짐 없음)
#  B = 작은 반동 + 같은 프레임에 총 끝 작은 섬광(앞으로 향함)·탄피·발사음·명중 튐·조준점 벌어짐
# 피해·명중률·탄약·자세는 셋 다 같다. 켜기: set SHOT_FEEL=A 또는 B (tools/run_shot_feel_ab.cmd)
import os
SHOT_FEEL = os.environ.get("SHOT_FEEL", "").upper()
FLASH_TIME, FLASH_LEN, FLASH_C, FLASH_CORE = .05, 11., (242, 181, 68), (255, 246, 220)  # B: 3프레임, 불빛 #F2B544
POP_TIME, POP_R, POP_C = .06, 3, (255, 214, 150)    # B: 맞은 자리의 짧은 튐
HIT_SPRAY, HIT_BITS = 10, 4   # drops of blood / bits of flesh a bullet's hit throws on along the shot
LEVEL_SLOW = .25         # 손맛 ②: the world runs at this share while the level-up light spreads
# 손맛 ⑦ the hush after a big fight: this many put down within HUSH_WINDOW s, then HUSH_CALM s with
# none - the wind drops to HUSH_LEVEL for HUSH_TIME s (HUSH_DIP to get there) and comes back over HUSH_BACK
HUSH_KILLS, HUSH_WINDOW, HUSH_CALM = 5, 4.0, 0.8
HUSH_LEVEL, HUSH_DIP, HUSH_TIME, HUSH_BACK = .25, .3, 2.5, 1.5


def _blit(im, x, feet_y, facing, alpha, split=None, shift=0):
    """The 64 px art at the feet. split/shift: the columns from `split` on (the gun end, facing right)
    are drawn `shift` art px further forward (negative: back), the rest where they are."""
    im.opacify(alpha)
    try:
        flip = "" if facing > 0 else "h"
        if not shift or split is None:
            im.composite_draw(0, flip, x, feet_y + 26 / K, 64 / K, 64 / K)
            return
        y = feet_y + 26 / K
        for left, right, move in ((0, split, 0), (split, 64, shift)):
            mid = ((left + right) / 2 - 32 + move) / K * facing
            im.clip_composite_draw(left, 0, right - left, 64, 0, flip, x + mid, y, (right - left) / K, 64 / K)
    finally:
        im.opacify(1.)


class PistolLook:
    """D refined (the F10 '수정 후' path of the comparison trial)."""
    FRAME_TIME = .12
    WALK_KEYS = 8
    LINGER = .18             # s: 쏜 뒤 총을 든 채로 있는 시간
    keys = {}

    def __init__(self, base):
        self.base = base
        self.images = {name: pico2d.load_image(str(FLOW / f"{name}.png")) for name in ("fall", "down")}
        self.sources = {}
        for name in ("low", "raise", "aim", "recoil", "settle", "hurt"):
            self._load(name, IDENTITY / f"{name}.png")
        for gait in ("walk", "aim_walk"):
            for i in range(8):
                folder = IDENTITY / "refinement" if i in (2, 6) else IDENTITY
                self._load(f"{gait}_{i}", folder / f"{gait}_{i}.png")
        self.muzzles = {}                    # the gun table's muzzle points (shot["muzzles"]), later files win
        for name in weapons.WEAPONS["pistol"]["shot"]["muzzles"]:
            self.muzzles.update(json.loads((PREV / name).read_text(encoding="utf-8"))["points"])
        self.STRIDES = json.loads((GAIT / "gait_meta.json").read_text(encoding="utf-8"))["cycle_distance_world"]
        self.reset()

    def _load(self, key, path):
        self.images[key] = pico2d.load_image(str(path))
        self.sources[key] = path

    def __getattr__(self, name):
        return getattr(self.base, name)

    def has(self, pose):
        return pose.startswith("ready_") or pose in ("idle", "walk", "run", "sneak")

    def has_dir(self, pose, angle):
        return False

    def blade_lines(self, *args, **kwargs):
        return None

    STEADY = False          # True: 쏠 때 몸 자세가 안 바뀐다 (벌판 모드, 어지러움)

    def reset(self):
        self.phase = 0.; self.raise_amount = 0.; self.settling = 0.; self.recoil = 0.; self.linger = 0.
        self.was_moving = False; self.seen_shot = None; self.sprite = "low"; self.contacts = []
        self.kick = 0.; self.dry = 0.          # s left of the gun end's kick / empty-click shake
        self.last_state = ("D", "low")

    def advance(self, hero, dt, dx=0., dy=0.):
        self.contacts = []
        if dt <= 0:
            return
        self.kick = max(0., self.kick - dt); self.dry = max(0., self.dry - dt)
        old = self.phase
        self.recoil = max(0., self.recoil - dt); self.linger = max(0., self.linger - dt)
        self.settling = max(0., self.settling - dt)
        shot = hero.slash if hero.slash and hero.slash["weapon"].get("shot") else None
        if shot is not None and shot.get("hit") and shot is not self.seen_shot:
            self.seen_shot = shot; self.recoil = .11; self.linger = self.LINGER
        aimed = hero.ready is not None or hero.aiming is not None or shot is not None or self.linger > 0
        self.raise_amount = max(0., min(1., self.raise_amount + (1 if aimed else -1) * dt / .12))
        moving = hero.moving and hero.roll <= 0 and hypot(dx, dy) > 1e-6
        if moving:
            stride = self.STRIDES["aim_walk" if aimed else "walk"]
            direction = -1 if dx * hero.facing < -.01 else 1
            self.phase = (self.phase + direction * hypot(dx, dy) / stride) % 1
        if self.was_moving and not moving and aimed:
            self.settling = .09
        self.was_moving = moving
        if hero.dead:
            self.sprite = "fall" if hero.dead < .22 else "down"
        elif hero.reeling > 0:
            self.sprite = "hurt"
        elif hero.roll > 0:
            self.sprite = "settle"
        elif moving:
            gait = "aim_walk" if aimed else "walk"
            self.sprite = f"{gait}_{int(self.phase * self.WALK_KEYS) % self.WALK_KEYS}"
        elif self.recoil > 0 and not self.STEADY:
            self.sprite = "recoil"
        elif self.settling > 0 and not self.STEADY:
            self.sprite = "settle"
        elif .12 < self.raise_amount < .88:
            self.sprite = "raise"
        else:
            self.sprite = "aim" if self.raise_amount >= .88 else "low"
        self.last_state = ("D", self.sprite)
        if self.sprite.startswith(("walk_", "aim_walk_")):
            before, after = int(old * 2), int(self.phase * 2)
            if before != after:        # a foot-contact boundary: event timing, not foot IK
                backwards = dx * hero.facing < -.01
                key = (4 if before == 1 else 0) if backwards else (4 if after == 1 else 0)
                self.contacts = [{"key": key, "x": hero.x + 4 / DOT * hero.facing, "y": hero.y + 1 / DOT}]

    def muzzle(self, hero, key):
        px, py = self.muzzles.get(key, self.muzzles["aim"])
        return hero.x + (px - 32) / K * hero.facing, hero.y + (58 - py) / K

    def firing_muzzle(self, hero):
        key = (f"aim_walk_{int(self.phase * self.WALK_KEYS) % self.WALK_KEYS}" if hero.moving
               else "aim" if self.STEADY else "recoil")
        return self.muzzle(hero, key)

    def draw(self, pose, time, x, feet_y, facing, contact=None, distance=None, alpha=1., held=None,
             tint=None, angle=None, **kwargs):
        shift = self.gun_shift()
        split = None
        if shift:
            split = max(1, min(63, round(self.muzzles.get(self.sprite, self.muzzles["aim"])[0]) - GUN_COLS))
        _blit(self.images[self.sprite], x, feet_y, facing, alpha, split, shift)
        return None

    def gun_shift(self):
        """Art px the gun end is drawn forward (negative = back toward the hero) just now."""
        if self.sprite in ("fall", "down", "hurt", "low"):
            return 0
        if self.kick > 0:
            return -ceil(GUN_KICK_PX * self.kick / GUN_KICK_TIME)
        if self.dry > 0:
            return 1 if int(self.dry * DRY_SHAKE_HZ) % 2 else -1
        return 0


class MeleeLook:
    """Red jacket with a blade: distance-driven walk and a contact-timed three-key cut."""
    FRAME_TIME = .13
    keys = {}

    def __init__(self, base):
        self.base = base
        names = ("idle", "guard", "windup", "impact", "recover") + tuple(f"walk_{i}" for i in range(6))
        self.images = {name: pico2d.load_image(str(MELEE / f"{name}.png")) for name in names}
        self.travel = 0.
        self.last_state = ("melee", "idle")

    def __getattr__(self, name):
        return getattr(self.base, name)

    def has(self, pose):
        return pose.startswith("ready_") or pose in ("idle", "run", "walk")

    def has_dir(self, pose, angle):
        return False

    def blade_lines(self, *args, **kwargs):
        return None

    def reset(self):
        self.travel = 0.

    def frame(self, pose, time, contact=None):
        if pose in ("walk", "run", "sneak") or (pose.startswith("ready_") and not pose.startswith("ready_stand_")):
            return f"walk_{int(self.travel / 64 * 6) % 6}"
        if pose in ("chop", "swing", "swingh", "stab"):
            hit = .48 if contact is None else contact
            if time < hit:
                return "windup"
            return "impact" if (time - hit) / max(1e-6, 1 - hit) < .38 else "recover"
        if pose.startswith("ready_stand_"):
            return "windup"
        return "guard" if pose == "push" else "idle"

    def draw(self, pose, time, x, feet_y, facing, contact=None, distance=None, alpha=1., held=None,
             tint=None, angle=None, **kwargs):
        key = self.frame(pose, time, contact)
        self.last_state = ("melee", key)
        _blit(self.images[key], x, feet_y, facing, alpha)
        return None


def dev_tools_open(game):
    """The F4 panel takes typed keys while it is being edited."""
    return getattr(getattr(game, "dev", None), "editing", None) is not None


class Bullet:
    """The bullet seen flying (2026-11-29 "총알이 나가는게 보이면 좋겠음"): a short bright streak from
    the muzzle to where the shot stopped (the body it hit, a wall, the range's end), then gone.
    Only the drawing flies: the hit is settled the moment the trigger goes (Game.fire), so the
    blood, the stop and the kill land with the shot - at BULLET_SPEED the whole range takes ~0.16 s,
    and a hit decided later would let a body that stepped aside still bleed where it was.
    Drawn over the night dark (draw_screen) so it shows at night too."""

    def __init__(self, x, y, ux, uy, length, kind=None):
        self.x0, self.y0, self.ux, self.uy, self.length = x, y, ux, uy, length
        self.kind = kind                                  # None / "last" (thick) / "echo" (green)
        self.dist = 0.

    def update(self, dt):
        self.dist += BULLET_SPEED * dt
        return self.dist - BULLET_LEN < self.length       # until its tail reaches the end

    def segment(self):
        """(tail, head) world points of the streak now, kept within the line."""
        head = min(self.dist, self.length)
        tail = max(0., min(self.dist - BULLET_LEN, self.length))
        return ((self.x0 + self.ux * tail, self.y0 + self.uy * tail),
                (self.x0 + self.ux * head, self.y0 + self.uy * head))


class Casing:
    """A spent brass case: out behind the gun, falls to the feet, one small bounce, lies, fades."""

    def __init__(self, x, y, side, ground):
        self.x, self.y, self.ground = x, y, ground
        import random
        sx, sy, floor = CASE_SCATTER
        self.vx = CASE_SPEED[0] * side * (1 + random.uniform(-sx, sx))
        self.vy = CASE_SPEED[1] * (1 + random.uniform(-sy, sy))
        self.ground = ground + random.uniform(-floor, floor)   # each lands a little apart
        self.age, self.bounced = 0., False

    def update(self, dt):
        self.age += dt
        if self.bounced and self.vx == self.vy == 0.:
            return self.age < CASE_LIFE                  # lying still: nothing to move
        self.x += self.vx * dt; self.y += self.vy * dt; self.vy -= CASE_GRAVITY * dt
        if self.y <= self.ground and self.vy < 0:
            self.y = self.ground
            if self.bounced:
                self.vx = self.vy = 0.
            else:
                self.bounced, self.vx, self.vy = True, self.vx * .4, -self.vy * .3
        return self.age < CASE_LIFE

    def draw(self, cam_x, cam_y):
        fade = max(0., 1 - max(0., self.age - (CASE_LIFE - CASE_FADE)) / CASE_FADE)
        if fade <= 0:
            return
        x = round((self.x - cam_x) * DOT) / DOT
        y = round((self.y - cam_y) * DOT) / DOT
        import vfx_sprites                           # 2026-12-01: the brass picture, turning in the air
        if vfx_sprites.ok() and vfx_sprites.count("casing"):
            n = 1 if (self.bounced and self.vx == 0.) else 1 + int(self.age * 24) % 4
            img = vfx_sprites._load(f"casing_{n}.png")
            img.opacify(fade)
            img.draw(x + 1 / DOT, y + .5 / DOT, img.w / DOT, img.h / DOT)
            img.opacify(1.)
            return
        pico2d.draw_rectangle(x, y, x + 1.99 / DOT, y + .99 / DOT,
                              int(214 * fade), int(170 * fade), int(70 * fade), filled=True)


class MuzzleFlash:
    """B: a small flash at the gun end, pointing along the shot, gone in FLASH_TIME (no red burst
    over the hero). Silenced: the core only, shorter."""
    def __init__(self, x, y, ux, uy, small=False):
        self.x, self.y, self.ux, self.uy, self.small, self.age = x, y, ux, uy, small, 0.

    def update(self, dt):
        self.age += dt
        return self.age < FLASH_TIME * (.67 if self.small else 1)

    def draw(self, cam_x, cam_y):
        x, y = self.x - cam_x, self.y - cam_y
        p = self.age / FLASH_TIME
        if not self.small:
            n = FLASH_LEN * (1 - .5 * p)
            nx, ny = -self.uy, self.ux
            for side, k in ((0, 1.), (1, .55), (-1, .55)):
                pico2d.draw_line(x, y, x + self.ux * n * k + nx * side * 3, y + self.uy * n * k + ny * side * 3, *FLASH_C)
        pico2d.draw_circle(x + self.ux * 2, y + self.uy * 2, 1 if self.small else 2, *FLASH_CORE, filled=True)


class HitPop:
    """B: where the bullet went in, a quick bright pop in the same frame as the shot."""
    def __init__(self, x, y):
        self.x, self.y, self.age = x, y, 0.

    def update(self, dt):
        self.age += dt
        return self.age < POP_TIME

    def draw(self, cam_x, cam_y):
        r = max(1, round(POP_R * (1 - self.age / POP_TIME) + .5))
        pico2d.draw_circle(self.x - cam_x, self.y - cam_y, r, *POP_C, filled=True)


def gun_in_hand(hero):
    return bool(hero.weapon.get("shot"))


RifleLook = make_rifle_look(PistolLook, K)


class RedJacketGame(Game):
    """The default game with the red-jacket hero: pistol in hand, the machete in the bag."""

    def __init__(self):
        super().__init__()
        # 2026-12-01: 총마다 그림 묶음 하나(라이플 좌우 hero_rifle_lr_v1, 권총 기존). pistol_look = 지금 든 총의 그림.
        self.gun_looks = {"pistol": PistolLook(self.hero_look), "rifle": RifleLook(self.hero_look)}
        self.pistol_look = self.gun_looks[weapons.MAIN_GUN]
        self.melee_look = MeleeLook(self.hero_look)
        self.foot_contacts = 0
        self.reset()

    def reset(self):
        # growth.py (2026-11-27): a fresh gun table for the run, before the hero takes it in hand
        self.growth = growth.Growth() if growth.ON else None
        super().reset()
        if not hasattr(self, "pistol_look"):
            return                                   # Game.__init__'s own reset, looks not loaded yet
        hero = self.hero
        hero.weapon = weapons.WEAPONS[weapons.MAIN_GUN]
        self.ammo = hero.weapon["shot"]["start"]     # the gun table's starting rounds (2026-11-27: 3)
        if self.growth is not None:
            self.ammo = self.growth.mag()            # endless rounds: a full magazine, reloads after
            if not growth.AMMO_PICKUP:
                self.supplies = [s for s in self.supplies if s.kind != "ammo"]
            self.growth.apply(self)
        self.bag[weapons.item(weapons.DEFAULT)] = self.bag.get(weapons.item(weapons.DEFAULT), 0) + 1
        hero.walk_while_shooting = True
        hero.distance_step_audio = False             # D plays its own contact steps
        self.mags = {}                               # 2026-12-01: 가방에 넣은 총의 남은 탄(총마다 따로)
        for key in weapons.CYCLE:
            if key != weapons.MAIN_GUN and key != weapons.DEFAULT and weapons.WEAPONS[key].get("shot"):
                self.bag[weapons.item(key)] = self.bag.get(weapons.item(key), 0) + 1
        self.pistol_look = self.gun_looks[weapons.MAIN_GUN]
        for look in self.gun_looks.values():
            look.reset()
        self.melee_look.reset()
        self.sight_bloom = 0.                        # world px of stray added by rapid fire (hip, no laser)
        self.bullets = []                            # Bullet: drawn flying, over the dark
        self.dry_clicks = 0                          # empty-gun clicks (checks)
        self.hush_at, self.hush_share = -99., 1.     # when the last hush began, the wind's share now
        self._wear()

    def equip(self, key):
        """2026-12-01 Q 무기 바꾸기: 총마다 남은 탄을 따로 두고, 총 카드·탄은 새로 든 총의 표에 덧씌운다."""
        hero = self.hero
        before, held, ammo = hero.weapon, weapons.key_of_weapon(hero.weapon), self.ammo
        super().equip(key)
        if hero.weapon is before:
            return
        if before.get("shot"):
            self.mags[held] = ammo
        if hero.weapon.get("shot"):
            if self.growth is not None:
                self.growth.reload = 0; self.growth.burst_left = 0
                self.growth.apply(self)
            full = self.growth.mag() if self.growth is not None else hero.weapon["shot"]["start"]
            self.ammo = self.mags.pop(key, full)
            self.pistol_look = self.gun_looks[key]
            self.pistol_look.reset()
        self.sounds.play("reload", 0.45)             # 바꿀 때 짧은 "착"
        self._wear()

    def next_weapon(self):
        """Q: 라이플 -> 권총 -> 칼 -> 라이플 (weapons.CYCLE), 가방에 있는 것만."""
        order = weapons.CYCLE
        held = weapons.key_of_weapon(self.hero.weapon)
        i = order.index(held) if held in order else -1
        for key in order[i + 1:] + order[:i + 1]:
            if key != held and self.bag.get(weapons.item(key)):
                return self.equip(key)
        return super().next_weapon()

    def _wear(self):
        hero = self.hero
        gun = gun_in_hand(hero)
        hero.look = self.pistol_look if gun else self.melee_look
        hero.walk_while_shooting = gun
        hero.distance_step_audio = not gun

    def update(self, dt, keys):
        hero = self.hero
        grow = self.growth
        self.sight_bloom = max(0., self.sight_bloom - SIGHT_SETTLE * dt)
        self.hush_step()
        self.bullets = [b for b in getattr(self, "bullets", []) if b.update(dt)]
        if grow is not None and not (self.left or self.bag_open):
            grow.update(self, dt * self.dev.speed)
            if grow.paused and grow.freeze > 0 and LEVEL_SLOW > 0:
                dt *= LEVEL_SLOW                     # the light spreading: the world slows, then stands
            elif grow.paused:                        # level up: the world stands while choosing
                self.ease_zoom(dt)
                return
        self._wear()
        x, y, t = hero.x, hero.y, hero.time
        hurt0 = hero.hurt
        standing = [z for z in self.zombies if z.alive] if grow is not None else ()
        hp = hero.hp
        super().update(dt, keys)
        if self.hero is not hero:
            self._wear()
            return
        if grow is not None:
            for z in standing:                       # each one put down leaves a crystal
                if not z.alive:
                    grow.drop(z)
            if 0 < hero.hp < hp and grow.vest_cut():  # 방탄 조끼: part of the blow given back
                hero.hp += (hp - hero.hp) * grow.vest_cut()
            if hero.hurt > hurt0 and hero.hp < hp:   # a blow landed this frame (변이 카드)
                scale = grow.blow_scale()            # 피의 대가: 17% -> 21%
                if scale != 1.0 and hero.hp > 0:
                    hero.hp = max(0.0, hp - (hp - hero.hp) * scale)
                    if hero.hp <= 0 and not hero.dead:
                        hero.dead = 0.001
                        self.deaths += 1
                        self.death_cause = "피폭체에게 당했다"
                        self.death_time = self.clock
                if hero.hp > 0:
                    grow.struck(self)                # 아드레날린
            if (grow.trigger and grow.taken["rapid"] and gun_in_hand(hero) and self.ammo > 0
                    and hero.slash is None and hero.free and self.aim[0] is not None):
                self.click(*self.aim)                # 연사 개조: held = it keeps firing
            if (grow.burst_left > 0 and gun_in_hand(hero) and self.ammo > 0
                    and hero.slash is None and hero.free and self.aim[0] is not None):
                self.click(*self.aim)                # 점사 개조: the rest of the three
            elif grow.burst_left > 0 and (self.ammo <= 0 or not gun_in_hand(hero)):
                grow.burst_left = 0
            self.laser_notice()
        self._wear()
        if gun_in_hand(hero):
            if self.aim[0] is not None and (hero.ready is not None or hero.slash):
                hero.face_toward(self.mouse_world(*self.aim)[0])
            self.pistol_look.advance(hero, max(0., hero.time - t), hero.x - x, hero.y - y)
            from dodge_fx import Dust
            for contact in self.pistol_look.contacts:
                self.foot_contacts += 1
                self.sounds.play("step", .08 if hero.sneaking else .20)
                if not hero.sneaking:
                    self.effects.append(Dust(contact["x"], contact["y"], atan2(hero.y - y, hero.x - x), kind="step"))
        elif hero.moving:
            self.melee_look.travel += hypot(hero.x - x, hero.y - y)

    def fire(self, slash, shot):
        """Same damage/ammo/noise rules as Game.fire, but the bullet leaves the drawn muzzle."""
        import area
        from slash_fx import Spark, Tracer
        from vision_cone import ray_hit
        hero = self.hero
        grow = self.growth
        last = self.ammo == 1
        self.ammo -= 1
        kind = None                                  # 변이 카드 (growth.py): how this bullet looks
        if grow is not None and last and grow.has("last"):   # 마지막 한 발: one to the body, thrown far
            slash["torso_hits"], slash["push_k"], kind = 1, growth.LAST_PUSH, "last"
            self.sounds.play("boom" if self.sounds.has("boom") else "head", 1.0)   # 쾅 (stand-in)
        pierce = grow.pierce() if grow is not None else 0
        if grow is not None and grow.echo > 0 and grow.has("echo"):   # 메아리 탄
            grow.echo -= 1
            pierce = max(pierce, growth.ECHO_PIERCE)
            kind = kind or "echo"
        if grow is not None and growth.GUN:
            if grow.has("burst"):                    # 점사: the first of three starts the rest
                grow.burst_left = growth.BURST_SHOTS - 1 if grow.burst_left <= 0 else grow.burst_left - 1
            if grow.kind == "ap":
                slash["pierce_hits"] = growth.AP_TORSO
            kind = kind or (grow.kind if grow.kind != "normal" else None)
        silenced = grow is not None and growth.GUN and grow.has("silencer")
        slash["kind"] = kind
        if self.aim[0] is not None:
            hero.face_toward(self.mouse_world(*self.aim)[0], force=True)
        ox, oy = self.pistol_look.firing_muzzle(hero)
        angle = slash["angle"]
        if self.aim[0] is not None:
            ax, ay = self.mouse_world(*self.aim)
            angle = atan2(ay - oy, ax - ox)
            # 2026-11-29 "멀어질수록 퍼지는게 커지는방식": an angle, so the farther the more it strays;
            # spread_now() is the stray at SPREAD_REF px (bloom, right-button aim, laser all in it)
            import random
            angle += random.uniform(-1, 1) * self.spread_angle()     # what the sight shows
        ux, uy = cos(angle), sin(angle)
        reach = shot["range"]
        limit = min(reach, ray_hit(ox, oy, ux, uy, area.sight_blocks(ox - reach, oy - reach, ox + reach, oy + reach)))
        struck, at = None, limit
        for z in self.zombies:
            if not z.alive:
                continue
            for up in weapons.body_points(z):
                dx, dy = z.x - ox, z.y + up - oy
                t = dx * ux + dy * uy
                if 0 < t < at and abs(dx * uy - dy * ux) <= shot["width"]:
                    struck, at = z, t
        if struck is not None:                       # where the line crosses it: head or torso
            # 2026-11-28 [확정] (가) "ㅇㅇ": the cursor on the body it hit picks the part, the stray only
            # decides hit or miss (rapid fire at the torso never turns into a head shot). Off the body
            # (shooting along a path, or the stray carried it into another one) the crossing height
            # still decides - there is no aimed part to keep (docs/plans/2026-11-28_손맛_묶음.md).
            aimed = weapons.part_at(struck, *self.mouse_world(*self.aim)) if self.aim[0] is not None else None
            part = aimed if aimed in ("head", "torso") else weapons.bullet_part(struck, ox, oy, ux, uy, at)
            slash["aim"] = (struck, part)
            if SHOT_FEEL != "A":
                self.bullet_hit_fx(struck, part, ox, oy, ux, uy, at, aimed is not None)
            if SHOT_FEEL == "B":
                self.effects.append(HitPop(*self.hit_point(struck, ux)))
        if struck is not None and pierce:
            behind = []                              # 관통탄: the next ones on the line behind it
            for z in self.zombies:
                if not z.alive or z is struck:
                    continue
                for up in weapons.body_points(z):
                    dx, dy = z.x - ox, z.y + up - oy
                    tz = dx * ux + dy * uy
                    if at < tz < limit and abs(dx * uy - dy * ux) <= shot["width"]:
                        behind.append((tz, id(z), z))
                        break
            behind.sort()
            slash["pierce"] = [z for _, _, z in behind[:pierce]]
            if slash["pierce"]:
                at = max(at, behind[min(len(behind), pierce) - 1][0])
        if self.growth is not None:
            self.growth.shots += 1
        self.bullets.append(Bullet(ox, oy, ux, uy, at, kind))   # the bullet seen flying (손맛, 2026-11-29)
        if SHOT_FEEL == "B":
            self.effects.append(MuzzleFlash(ox, oy, ux, uy, small=silenced))
        elif SHOT_FEEL != "A":
            import vfx_sprites                       # 2026-12-01 진짜 총 화염 그림 + 연기 (없으면 옛 원+Spark)
            if vfx_sprites.ok():
                self.effects.append(vfx_sprites.flame(ox, oy, ux, uy, silenced))
                if not silenced:
                    self.effects.append(vfx_sprites.smoke(ox, oy, ux, uy))
            else:
                self.effects.append(Tracer(ox, oy, ox + ux * at, oy + uy * at, line=False))   # the muzzle flash
                self.effects.append(Spark(ox, oy, big=not silenced))   # 소음기: a small flash
        cases = [e for e in self.effects if isinstance(e, Casing)]
        if len(cases) >= CASE_MAX:                   # 손맛 ⑨: they pile up, the oldest goes past 50
            drop = {id(e) for e in cases[:len(cases) - CASE_MAX + 1]}
            self.effects = [e for e in self.effects if id(e) not in drop]
        if SHOT_FEEL != "A":
            self.effects.append(Casing(ox - 10 * hero.facing, oy - 4, -hero.facing, hero.y + 2))
            self.sounds.play("shot", .35 if silenced else 1.)     # 소음기: "퍽" (the shot, quiet)
        kick = shot["recoil"]                       # the gun in hand's kick (its table)
        self.hitstop = max(self.hitstop, kick["hitstop"])
        if kick["shake"] > 0 and (kick["shake"] >= self.shake_amp or self.shake <= 0):   # 0 since 2026-11-28
            self.shake, self.shake_amp, self.shake_len = kick["shake_time"], kick["shake"], kick["shake_time"]
            self.shake_dir = (-ux, -uy)              # the scene jumps back toward the shooter
        self.pistol_look.kick = GUN_KICK_TIME        # the gun end jumps back...
        if SHOT_FEEL != "A":
            self.sight_bloom = min(SIGHT_MAX, self.sight_bloom + SIGHT_KICK * (grow.bloom_k() if grow else 1.))   # ...and the sight opens
        slash["last"] = self.ammo <= 0               # the magazine's last round (손맛 ①)
        if self.senses:
            self.make_noise(shot["noise"])
        return struck

    def laser_point(self):
        """레이저 조준기: (x, y, zombie or None) where the red dot is - the first body on the line from
        the muzzle to the cursor, else the cursor (a wall stops it)."""
        grow = self.growth
        hero = self.hero
        if (grow is None or not growth.GUN or not grow.has("laser2") or not gun_in_hand(hero)
                or self.aim[0] is None or hero.dead):
            return None
        import area
        from vision_cone import ray_hit
        ox, oy = self.pistol_look.firing_muzzle(hero)
        ax, ay = self.mouse_world(*self.aim)
        d = hypot(ax - ox, ay - oy) or 1.
        ux, uy = (ax - ox) / d, (ay - oy) / d
        at = min(d, ray_hit(ox, oy, ux, uy, area.sight_blocks(ox - d, oy - d, ox + d, oy + d)))
        hit = None
        for z in self.zombies:
            if not z.alive:
                continue
            for up in weapons.body_points(z):
                dx, dy = z.x - ox, z.y + up - oy
                t = dx * ux + dy * uy
                if 0 < t <= at + 2 and abs(dx * uy - dy * ux) <= 6:
                    hit, at = z, t
        return ox + ux * at, oy + uy * at, hit

    def laser_notice(self):
        """레이저의 대가: a wandering one the red dot touches turns to look where it came from."""
        import infected
        p = self.laser_point()
        if p is not None and p[2] is not None and p[2].state in ("idle", "wander"):
            p[2].investigate(self.hero.x, self.hero.y)
            self.laser_noticed = getattr(self, "laser_noticed", 0) + 1

    def on_wound(self, z, part, shot):
        """할로포인트탄: a torso hit makes it falter a second, the same one once in 3 s."""
        grow = self.growth
        if (grow is None or not growth.GUN or not shot or grow.kind != "hollow" or part != "torso"
                or self.clock - getattr(z, "hollow_at", -99.) < growth.HOLLOW_GAP):
            return
        z.hollow_at = self.clock
        z.reel(self.hero.x, self.hero.y, 0, "flinch", growth.HOLLOW_FLINCH)

    def switch_rounds(self):
        """E (2026-11-30 "e를 탄교체로"): the next kind of rounds owned, then a reload; one kind: nothing."""
        grow = self.growth
        if (grow is not None and growth.GUN and len(grow.kinds) > 1 and not grow.paused
                and not self.bag_open and not self.left and not self.hero.dead):
            return grow.switch_rounds(self, 1)
        return False

    def on_kill(self, z, shot, zx, zy, sx, sy):
        """처형 (growth.py): a kill with the blade bursts - the near ones reel, a short stop, blood all round."""
        grow = self.growth
        if grow is None or shot or not grow.has("exec"):
            return
        from slash_fx import Blood
        self.exec_count = getattr(self, "exec_count", 0) + 1
        for o in self.zombies:
            if o is not z and o.alive and hypot(o.x - z.x, o.y - z.y) <= growth.EXEC_RADIUS:
                o.reel(z.x, z.y, growth.EXEC_PUSH, "stagger", growth.EXEC_REEL)
        self.hitstop = max(self.hitstop, growth.EXEC_STOP)
        for k in range(8):
            self.effects.append(Blood(zx, zy - 4, k * pi / 4, 10, infected=True, owner=z, speed=(80, 200)))

    def bullet_hit_fx(self, z, part, ox, oy, ux, uy, at, on_body):
        """손맛 (2026-11-28 "ㅇㅇ"): where the bullet went in - at the cursor's height on the body, else
        where the line crosses it, kept inside the part - a small spray of the infected's murky blood
        and a few dark bits of flesh fly on along the shot. The white flash stays (jolt)."""
        from slash_fx import Blood
        lo, hi = next(((lo, hi) for p, lo, hi in weapons.PARTS if p == part), (0, 14)) if not z.prone else (0, 14)
        up = (self.mouse_world(*self.aim)[1] - z.y) if on_body else (oy + uy * ((z.x - ox) / ux if abs(ux) > .25 else at) - z.y)
        s = getattr(z, "scale", 1.0)
        up = max(lo * s + 1, min(hi * s - 1, up))
        ang = atan2(uy, ux)
        self.last_hit_fx = (z, up)                   # checks
        self.effects.append(Blood(z.x, z.y, ang, HIT_SPRAY, infected=True, owner=z, height=up))
        self.effects.append(Blood(z.x, z.y, ang, HIT_BITS, infected=True, owner=z, height=up, size=(2, 3),
                                  speed=(90, 190), spread=.35, dark=True))

        import vfx_sprites                           # 2026-12-01: the burst where it went in (그림)
        if vfx_sprites.ok():
            self.effects.append(vfx_sprites.Fx("blood_hit_g", z.x - ux * 4, z.y + up, flip="h" if ux < 0 else ""))
    def hit_point(self, z, ux):
        """World point where the bullet went into z (bullet_hit_fx's height)."""
        hz = getattr(self, "last_hit_fx", None)
        return z.x - ux * 4, z.y + (hz[1] if hz and hz[0] is z else 20)

    def wound_fx(self, z, zx, zy, sx, sy):
        """A gun's hit that does not drop it: its blood came from bullet_hit_fx; the sound and flash stay."""
        if not gun_in_hand(self.hero):
            return super().wound_fx(z, zx, zy, sx, sy)
        self.sounds.play("slash_hit", 0.8)
        self.jolt("light", z)

    def jolt(self, weight, z=None):
        """A gun in hand: the stop and the white flash, but the view stays still (2026-11-28 멀미:
        the screen shakes only when the hero is hit - play.hero_hit_fx)."""
        if not gun_in_hand(self.hero):
            return super().jolt(weight, z)
        from play import FLASH_TIME, JOLTS
        # a hit with the gun stops the world for one frame at most (2026-11-28 "잠깐 느려지는거같음");
        # a finishing head shot still adds play.HEAD_HITSTOP after this
        self.hitstop = max(self.hitstop, min(GUN_HIT_STOP, JOLTS[weight][0]))
        if z is not None:
            z.flash = FLASH_TIME

    def click(self, sx, sy):
        hero = self.hero
        if gun_in_hand(hero) and self.ammo <= 0 and hero.free:
            self.pistol_look.dry = DRY_SHAKE_TIME    # 손맛 ④: "틱" (play.click) and the gun shakes
            self.dry_clicks += 1
        return super().click(sx, sy)

    def hush_step(self):
        """손맛 ⑦: after a big fight (HUSH_KILLS within HUSH_WINDOW s, then HUSH_CALM s of none) the
        wind drops for a moment - the quiet after."""
        kills = getattr(self, "kill_times", None)
        if kills:
            last = kills[-1]
            if self.clock - last >= HUSH_CALM:
                if sum(1 for t in kills if last - t <= HUSH_WINDOW) >= HUSH_KILLS:
                    self.hush_at = self.clock
                kills.clear()
        t = self.clock - self.hush_at
        if t < HUSH_DIP:
            share = 1 - (1 - HUSH_LEVEL) * t / HUSH_DIP
        elif t < HUSH_TIME:
            share = HUSH_LEVEL
        elif t < HUSH_TIME + HUSH_BACK:
            share = HUSH_LEVEL + (1 - HUSH_LEVEL) * (t - HUSH_TIME) / HUSH_BACK
        else:
            share = 1.
        if share != self.hush_share:
            self.sounds.hush(share)
            self.hush_share = share

    def spread_now(self):
        """World px the next bullet may stray at the cursor: the gun table's spread (aim, laser) and
        the bloom, scaled by the same share."""
        shot = self.hero.weapon.get("shot") or (self.growth.gun()[0] if self.growth else weapons.WEAPONS[weapons.MAIN_GUN])["shot"]
        s = weapons.spread_at(shot, self.hero.aiming)
        base = (self.growth.base_shot() if self.growth else growth._BASE[weapons.MAIN_GUN]["shot"])["spread_hip"]
        return s * (1 + self.sight_bloom / base)

    def spread_angle(self):
        """Radians either way the next bullet may stray."""
        return atan2(self.spread_now(), SPREAD_REF)

    def cursor_reach(self):
        """World px from the muzzle to the cursor (where the sight is drawn)."""
        if self.aim[0] is None:
            return SPREAD_REF
        ox, oy = self.pistol_look.firing_muzzle(self.hero)
        ax, ay = self.mouse_world(*self.aim)
        return hypot(ax - ox, ay - oy)

    def spread_at_cursor(self):
        """World px the bullet may stray at the cursor's distance (the angle, so farther = more)."""
        return self.cursor_reach() * self.spread_now() / SPREAD_REF

    def sight_size(self):
        """Canvas px from the cursor to the sight's ticks = the real spread there."""
        import pixel_ui as px
        from settings import WIDTH
        return max(SIGHT_GAP, self.spread_at_cursor() * WIDTH / self.view_w / px.K)

    def draw_sight(self):
        """Four short ticks round the cursor; they open with each shot and close again (손맛 A)."""
        hero = self.hero
        hidden = not (not gun_in_hand(hero) or self.aim[0] is None or hero.dead or self.left or self.bag_open
                      or (self.growth is not None and self.growth.paused))
        if hidden != getattr(self, "cursor_hidden", None):   # the sight stands in for the OS cursor
            self.cursor_hidden = hidden
            import sdl2
            sdl2.SDL_ShowCursor(sdl2.SDL_DISABLE if hidden else sdl2.SDL_ENABLE)
        if not hidden:
            return
        import pixel_ui as px
        cx, cy = (round(v) for v in px.to_canvas(*self.aim))
        g = round(self.sight_size())
        n = SIGHT_TICK - 1
        c = SIGHT_C
        grow = self.growth                           # 마지막 한 발: the last round blinks red
        if grow is not None and growth.GUN and grow.kind != "normal":
            c = growth.AMMO[grow.kind][1]            # the rounds' colour
        p = self.laser_point()
        if p is not None:                            # 레이저: the red dot
            from settings import HEIGHT, WIDTH
            lx = round((p[0] - self.cam[0]) * WIDTH / self.view_w / px.K)
            ly = round(HEIGHT / px.K - (p[1] - self.cam[1]) * HEIGHT / self.view_h / px.K)
            px.rect(lx - 1, ly - 1, lx + 1, ly + 1, (*growth.LASER_RED, 120))
            px.rect(lx, ly, lx, ly, growth.LASER_RED)
        if grow is not None and growth.GUN and grow.has("reflex") and self.hero.aiming is not None:
            for k in range(8):                       # 반사경: a small ring and a dot
                a = k * pi / 4
                px.rect(round(cx + cos(a) * 3), round(cy + sin(a) * 3), round(cx + cos(a) * 3), round(cy + sin(a) * 3), c)
            px.rect(cx, cy, cx, cy, c)
            return
        if grow is not None and grow.has("last") and self.ammo == 1 and int(self.clock * 6) % 2 == 0:
            c = growth.LAST_RED
        px.rect(cx - g - n, cy, cx - g, cy, c)
        px.rect(cx + g, cy, cx + g + n, cy, c)
        px.rect(cx, cy - g - n, cx, cy - g, c)
        px.rect(cx, cy + g, cx, cy + g + n, c)

    def draw_aim(self, cx, cy):
        hero = self.hero
        flow = self.pistol_look
        if not gun_in_hand(hero):
            return super().draw_aim(cx, cy)
        if self.aim[0] is None or hero.dead or self.left or self.bag_open or hero.slash or flow.raise_amount < .88:
            return
        import area
        import ui
        from vision_cone import ray_hit
        sx, sy = flow.muzzle(hero, flow.sprite)
        tx, ty = self.mouse_world(*self.aim)
        ang = atan2(ty - sy, tx - sx)
        ux, uy = cos(ang), sin(ang)
        length = hero.weapon["shot"]["range"]
        far = min(length, ray_hit(sx, sy, ux, uy, area.sight_blocks(sx - length, sy - length, sx + length, sy + length)))
        aiming = hero.aiming is not None             # right button: shows where the shot lands
        colour = (196, 170, 92) if aiming else (176, 172, 158) if self.ammo else (120, 60, 54)
        for distance in ():                          # 2026-11-29 "총 경로 회색선 없어지면": the dotted line is gone
            x = round((sx + ux * distance - cx) * DOT) / DOT
            y = round((sy + uy * distance - cy) * DOT) / DOT
            pico2d.draw_rectangle(x, y, x + 1.99 / DOT, y + 1.99 / DOT, *colour, filled=True)
        target = self.aimed(*self.aim) if aiming else None
        if target is not None:
            z, part = target
            if part == "head":                       # one shot: a head shows red
                colour = (222, 84, 62)

            low, high, half = (0, 14, weapons.PART_HALF_WIDTH * 2) if z.prone else next(
                (lo, hi, weapons.PART_HALF_WIDTH) for p, lo, hi in weapons.PARTS if p == part)
            s = getattr(z, "scale", 1.0)
            left, right = z.x - half * s - cx, z.x + half * s - cx
            bottom, top = z.y + low * s - cy, z.y + min(high, 56) * s - cy
            for x0, y0, dx, dy in ((left, top, 1, -1), (right, top, -1, -1), (left, bottom, 1, 1), (right, bottom, -1, 1)):
                pico2d.draw_rectangle(min(x0, x0 + 5 * dx), y0 - 1, max(x0, x0 + 5 * dx), y0, *colour, filled=True)
                pico2d.draw_rectangle(x0, min(y0, y0 + 5 * dy), x0 + 1, max(y0, y0 + 5 * dy), *colour, filled=True)
            ui.world_text_center(z.x - cx, z.y + (24 if z.prone else 62 * s) - cy, weapons.PART_NAMES[part], colour, 12)


    # ---- growth (growth.py, 2026-11-27): the trigger held, the cards, crystals and the bar ----
    def press(self, sx, sy):
        grow = self.growth
        if grow is not None and grow.paused:
            if grow.skip_intro():                    # 작업대 연출 중 클릭: 바로 고르기
                return
            i = grow.card_at(sx, sy)
            if grow.choice == [] or i is not None:
                grow.pick(self, i if i is not None else 0)
            return
        super().press(sx, sy)
        if grow is not None and gun_in_hand(self.hero):
            grow.trigger = True

    def release(self, sx, sy):
        grow = self.growth
        if grow is not None:
            grow.trigger = False
            if grow.paused:
                return
        super().release(sx, sy)

    def key_down(self, key, keys):
        grow = self.growth
        if grow is not None and grow.paused:
            import sdl2
            if grow.skip_intro():                    # 작업대 연출 중 키: 바로 고르기
                return
            if sdl2.SDLK_1 <= key <= sdl2.SDLK_3:
                grow.pick(self, key - sdl2.SDLK_1)
            return
        import sdl2
        if key == sdl2.SDLK_e and not self.bag_open and not dev_tools_open(self):
            self.switch_rounds()
            return
        if (key == sdl2.SDLK_r and not (self.left or self.hero.dead or self.bag_open)
                and not dev_tools_open(self)):
            self.manual_reload()
            return
        super().key_down(key, keys)

    def manual_reload(self):
        """R: 탄창이 덜 찼으면 미리 갈아 끼운다."""
        grow = self.growth
        if grow is None or grow.reload is not None or "shot" not in self.hero.weapon or self.ammo >= grow.mag():
            return
        grow.start_reload(self, left=self.ammo)

    def draw_world(self, cx, cy):
        if self.growth is not None:
            self.growth.draw_ground(cx, cy)          # on the floor, under everyone
        super().draw_world(cx, cy)

    def draw_bullets(self):
        """Each flying bullet as a streak of canvas pixels, bright head, darker tail."""
        if not getattr(self, "bullets", None):
            return
        import pixel_ui as px
        from settings import HEIGHT, WIDTH
        kx, ky = WIDTH / self.view_w / px.K, HEIGHT / self.view_h / px.K
        for b in self.bullets:
            (tx, ty), (hx, hy) = b.segment()
            n = max(1, round(hypot(hx - tx, hy - ty) * kx))
            for i in range(n + 1):
                f = i / n
                x = round((tx + (hx - tx) * f - self.cam[0]) * kx)
                y = round(HEIGHT / px.K - (ty + (hy - ty) * f - self.cam[1]) * ky)
                if b.kind == "echo":
                    c = growth.ECHO_GREEN[0] if f > .6 else growth.ECHO_GREEN[1]
                elif b.kind in growth.AMMO:
                    c = growth.AMMO[b.kind][1]
                else:
                    c = BULLET_HEAD if f > .6 else BULLET_TAIL
                w = 1 if b.kind == "last" else 0             # 마지막 한 발: a thicker streak
                px.rect(x - w, y - w, x + w, y + w, c)

    def draw_screen(self):
        super().draw_screen()
        self.draw_bullets()
        self.draw_sight()
        if self.growth is not None and not self.bag_open:
            self.growth.draw_screen(self)