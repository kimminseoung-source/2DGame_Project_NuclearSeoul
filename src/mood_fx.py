"""Night dark around the hero + screen-edge vignette (2026-11-26 사용자 "A+D 같이 넣어줘",
밤 시야는 "2안": docs/planning/mood_preview/night_options.png, tools/mood_night_options.py).
- A: at night only a circle around the hero stays bright; outside it the screen is NIGHT_AMBIENT bright.
  Fades in with the dusk (Daylight.light 1 -> 0).
- D: the screen edges are a little darker all the time; when health is low they turn red and deeper.
Each layer is one texture made once at a quarter of the screen size and stretched, so a frame costs
three texture copies."""
import ctypes
import math
import random
import time
import sdl2
from pico2d import pico2d as canvas
from settings import WIDTH, HEIGHT, HERO_HP

NIGHT_RADIUS = 320          # px on screen that stay bright around the hero at night (2안; was 150)
NIGHT_SOFT = 180            # px over which the bright circle fades out
NIGHT_AMBIENT = 0.74        # how bright the screen is outside the circle at full night (2안; was 0.45)
VIG_START = 0.45            # vignette starts this far from the centre (0 centre .. 1 corner)
VIG_STRENGTH = 0.75         # darkest corner alpha, always
LOWHP_STRENGTH = 0.70       # red corner alpha at the lowest health
LOWHP_COLOR = (120, 0, 0)
LOWHP_FROM = 0.5            # red starts below this share of health, full at LOWHP_FULL
LOWHP_FULL = 0.2
STEP = 4                    # mask texel = STEP screen px (stretched, linear filtered)

ASH_COUNT = 56             # 2026-12-02 재·먼지 날림: screen-space flakes (40~70)
ASH_COLORS = ((140, 148, 155), (180, 184, 184))   # #8C949B, #B4B8B8
ASH_ALPHA = (50, 95)
ASH_FALL = (14, 30)         # px/s down
ASH_DRIFT = 10              # px/s sideways (slanting)
FLICKER_EVERY = (2.5, 6.0)  # s between night light flickers
FLICKER_TIME = 0.14         # s a flicker lasts
FLICKER_DARK = 45           # extra dark alpha at the flicker's deepest (full night)
DEATH_RED_TIME = 0.5        # s: the edges turn fully red after the death (slow motion)

_tex = {}
_ash = []                   # [x, y, size, fall, phase, color index, alpha]
_clock = {"last": None, "t": 0.0, "next_flick": 4.0, "flick": -1.0}


def _make(name, w, h, rgb, alpha_of):
    """A w x h texture of one colour whose alpha is alpha_of(x, y) in screen px (centre of the texel)."""
    buf = bytearray(w * h * 4)
    r, g, b = rgb
    i = 0
    for y in range(h):
        for x in range(w):
            buf[i] = r; buf[i + 1] = g; buf[i + 2] = b
            buf[i + 3] = alpha_of((x + 0.5) * STEP, (y + 0.5) * STEP)
            i += 4
    sdl2.SDL_SetHint(sdl2.SDL_HINT_RENDER_SCALE_QUALITY, b"1")
    t = sdl2.SDL_CreateTexture(canvas.renderer, sdl2.SDL_PIXELFORMAT_ABGR8888, sdl2.SDL_TEXTUREACCESS_STATIC, w, h)
    sdl2.SDL_SetHint(sdl2.SDL_HINT_RENDER_SCALE_QUALITY, b"0")
    raw = (ctypes.c_ubyte * len(buf)).from_buffer(buf)
    sdl2.SDL_UpdateTexture(t, None, raw, w * 4)
    sdl2.SDL_SetTextureBlendMode(t, sdl2.SDL_BLENDMODE_BLEND)
    _tex[name] = t
    return t


def night_alpha(d):
    """Darkness alpha (0..255) at distance d px from the hero at full night."""
    t = 0.0 if d < NIGHT_RADIUS else min(1.0, (d - NIGHT_RADIUS) / NIGHT_SOFT)
    return round(255 * t * (1 - NIGHT_AMBIENT))


def vignette_alpha(x, y, strength):
    R = math.hypot(WIDTH / 2, HEIGHT / 2)
    d = math.hypot(x - WIDTH / 2, y - HEIGHT / 2) / R
    return round(255 * strength * max(0.0, (d - VIG_START) / (1 - VIG_START)) ** 1.5)


def _textures():
    if not _tex:
        # the night mask is twice the screen so the hero can be anywhere on it; its centre is the hero
        nw, nh = 2 * WIDTH // STEP, 2 * HEIGHT // STEP
        _make("night", nw, nh, (0, 0, 0), lambda x, y: night_alpha(math.hypot(x - WIDTH, y - HEIGHT)))
        vw, vh = WIDTH // STEP, HEIGHT // STEP
        _make("vig", vw, vh, (0, 0, 0), lambda x, y: vignette_alpha(x, y, VIG_STRENGTH))
        _make("red", vw, vh, LOWHP_COLOR, lambda x, y: vignette_alpha(x, y, LOWHP_STRENGTH))
    return _tex


def night_amount(light):
    return max(0.0, min(1.0, 1.0 - light))


def lowhp_amount(hp):
    share = hp / HERO_HP
    return max(0.0, min(1.0, (LOWHP_FROM - share) / (LOWHP_FROM - LOWHP_FULL)))


def _ash_init():
    rnd = random.Random(7)
    for _ in range(ASH_COUNT):
        _ash.append([rnd.uniform(0, WIDTH), rnd.uniform(0, HEIGHT), rnd.choice((2, 2, 3)),
                     rnd.uniform(*ASH_FALL), rnd.uniform(0, 6.28), rnd.randrange(2), rnd.randint(*ASH_ALPHA)])


def tick(dt):
    """Move the ash and run the flicker clock (real time; game rules untouched)."""
    if not _ash:
        _ash_init()
    c = _clock
    c["t"] += dt
    wind = math.sin(c["t"] * 0.7) * 6
    for a in _ash:
        a[0] = (a[0] + (ASH_DRIFT + wind + math.sin(c["t"] * 1.3 + a[4]) * 5) * dt) % WIDTH
        a[1] += a[3] * dt
        if a[1] > HEIGHT:
            a[1] -= HEIGHT + 4
    if c["t"] >= c["next_flick"]:
        c["flick"] = c["t"]
        c["next_flick"] = c["t"] + random.uniform(*FLICKER_EVERY)


def flicker_amount():
    """0..1: how deep the night light's dip is now (a short triangle)."""
    since = _clock["t"] - _clock["flick"]
    if _clock["flick"] < 0 or since > FLICKER_TIME:
        return 0.0
    return 1 - abs(since / FLICKER_TIME * 2 - 1)


def draw_ash(ren):
    sdl2.SDL_SetRenderDrawBlendMode(ren, sdl2.SDL_BLENDMODE_BLEND)
    rect = sdl2.SDL_Rect()
    for x, y, size, _, _, ci, alpha in _ash:
        r, g, b = ASH_COLORS[ci]
        sdl2.SDL_SetRenderDrawColor(ren, r, g, b, alpha)
        rect.x, rect.y, rect.w, rect.h = int(x), int(y), size, size
        sdl2.SDL_RenderFillRect(ren, rect)


def draw(game):
    """Screen-space layers over the world, under the HUD."""
    tex = _textures()
    ren = canvas.renderer
    now = time.perf_counter()
    last = _clock["last"]
    _clock["last"] = now
    tick(0.0 if last is None else min(0.1, now - last))
    night = night_amount(game.daylight.light)
    if night > 0:
        hx = (game.hero.x - game.cam[0]) * WIDTH / game.view_w
        hy = HEIGHT - (game.hero.y - game.cam[1]) * HEIGHT / game.view_h
        sdl2.SDL_SetTextureAlphaMod(tex["night"], round(255 * night))
        sdl2.SDL_RenderCopy(ren, tex["night"], None,
                            sdl2.SDL_Rect(round(hx - WIDTH), round(hy - HEIGHT), 2 * WIDTH, 2 * HEIGHT))
        f = flicker_amount()
        if f > 0:                                  # the light dips for a blink
            sdl2.SDL_SetRenderDrawBlendMode(ren, sdl2.SDL_BLENDMODE_BLEND)
            sdl2.SDL_SetRenderDrawColor(ren, 0, 0, 0, round(FLICKER_DARK * night * f))
            sdl2.SDL_RenderFillRect(ren, None)
    draw_ash(ren)
    full = sdl2.SDL_Rect(0, 0, WIDTH, HEIGHT)
    sdl2.SDL_RenderCopy(ren, tex["vig"], None, full)
    red = 0.0 if getattr(game, "won_in", None) is not None else lowhp_amount(game.hero.hp)   # 탈출 장면은 맑게
    if game.hero.dead:                             # the death: edges go deep red over the slow motion
        red = max(red, min(1.0, game.hero.dead / DEATH_RED_TIME))
    if red > 0:
        sdl2.SDL_SetTextureAlphaMod(tex["red"], round(255 * red))
        sdl2.SDL_RenderCopy(ren, tex["red"], None, full)
