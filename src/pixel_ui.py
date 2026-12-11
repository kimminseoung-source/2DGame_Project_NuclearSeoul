"""Drawing on the UI's pixel canvas (2026-11-16, UI v2 "AI 티가 안 나게").

The UI is laid out on a 640 x 360 canvas (top-left origin, like the mockups in tools/ui/) and
every canvas pixel is drawn as a K x K block, so the UI shares the game's chunky pixel grid:
no smoothing, no half-transparent glass. Text is Galmuri at its native 12 px rendered without
anti-aliasing (SDL_ttf "Solid") and scaled x K, with a 1-pixel dark outline instead of a soft
shadow. Rendered text is cached, so drawing it every frame costs nothing new.
"""

from pathlib import Path

import pico2d
import sdl2
from sdl2 import sdlttf

import fast_rects
from settings import HEIGHT, WIDTH

CW, CH = 640, 360
K = WIDTH // CW                     # canvas pixel -> screen pixels (2 at 1280 x 720)
ROOT = Path(__file__).resolve().parents[1]
FONTS = {False: ROOT / "assets/fonts/galmuri/Galmuri11.ttf", True: ROOT / "assets/fonts/galmuri/Galmuri11-Bold.ttf"}
EDGE = (8, 8, 10)

_fonts, _texts, _images, _sprites = {}, {}, {}, {}


def rect(l, t, r, b, colour):
    """Fill canvas pixels l..r, t..b inclusive."""
    fast_rects.one(l * K, HEIGHT - (b + 1) * K, (r + 1) * K - 1, HEIGHT - t * K - 1,
                   colour[0], colour[1], colour[2], colour[3] if len(colour) > 3 else 255)


def sprite(rows, x, y, colours, k=1):
    """Dot art from strings (colours: letter -> RGB), its top-left at canvas (x, y), `k` times.
    Built into a texture once: drawing it pixel by pixel every frame was the slowest part of the HUD."""
    key = (rows, tuple(sorted(colours.items())))
    img = _sprites.get(key)
    if img is None:
        w, h = len(rows[0]), len(rows)
        surface = sdl2.SDL_CreateRGBSurfaceWithFormat(0, w, h, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in colours:
                    r, g, b = colours[ch][:3]
                    sdl2.SDL_FillRect(surface, sdl2.SDL_Rect(i, j, 1, 1), 0xFF000000 | r << 16 | g << 8 | b)
        texture = sdl2.SDL_CreateTextureFromSurface(pico2d.pico2d.renderer, surface)
        sdl2.SDL_SetTextureBlendMode(texture, sdl2.SDL_BLENDMODE_BLEND)
        sdl2.SDL_FreeSurface(surface)
        img = _sprites[key] = pico2d.Image(texture)
    pico2d.Image.draw(img, (x + img.w * k / 2) * K, HEIGHT - (y + img.h * k / 2) * K, img.w * k * K, img.h * k * K)


def frame(l, t, r, b, colour):
    """A 1-canvas-pixel outline."""
    rect(l, t, r, t, colour)
    rect(l, b, r, b, colour)
    rect(l, t, l, b, colour)
    rect(r, t, r, b, colour)


def image(name):
    if name not in _images:
        _images[name] = pico2d.load_image(str(ROOT / "assets" / "ui" / name))
    return _images[name]


def blit(name, x, y, scale=1):
    """Draw a canvas-sized picture with its top-left corner at canvas (x, y), `scale` whole times."""
    img = image(name)
    w, h = img.w * scale, img.h * scale
    pico2d.Image.draw(img, (x + w / 2) * K, HEIGHT - (y + h / 2) * K, w * K, h * K)


def _font(bold):
    if bold not in _fonts:
        if not sdlttf.TTF_WasInit():
            sdlttf.TTF_Init()
        _fonts[bold] = sdlttf.TTF_OpenFont(str(FONTS[bold]).encode("utf-8"), 12)
    return _fonts[bold]


def _text_image(s, colour, bold):
    key = (s, tuple(colour[:3]), bold)
    if key not in _texts:
        surface = sdlttf.TTF_RenderUTF8_Solid(_font(bold), s.encode("utf-8"), sdl2.SDL_Color(*colour[:3]))
        texture = sdl2.SDL_CreateTextureFromSurface(pico2d.pico2d.renderer, surface)
        sdl2.SDL_FreeSurface(surface)
        _texts[key] = pico2d.Image(texture)
        if len(_texts) > 600:                       # evict an old entry, never the item just added
            _texts.pop(next(iter(_texts)))
    return _texts[key]


def width(s, bold=False):
    return _text_image(s, (255, 255, 255), bold).w if s else 0


def text(x, y, s, colour, bold=False, anchor="l", outline=True, scale=1, alpha=1.0):
    """Text with its top at canvas y; anchor l / m / r on x; `scale` 2 for big numbers (each font
    pixel 2 x 2 canvas pixels, still on the grid)."""
    if not s:
        return
    img = _text_image(s, colour, bold)
    w, h = img.w * scale, img.h * scale
    x = x - w if anchor == "r" else x - w // 2 if anchor == "m" else x
    cx, cy = (x + w / 2) * K, HEIGHT - (y + h / 2) * K
    if outline:
        edge = _text_image(s, EDGE, bold)
        edge.opacify(alpha * 0.7 if alpha < 1 else 1.0)
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
            edge.draw(cx + ox * K, cy - oy * K, w * K, h * K)
        edge.opacify(1.0)
    img.opacify(alpha)
    img.draw(cx, cy, w * K, h * K)
    img.opacify(1.0)


def key_cap(x, y, key, label, light, ink, label_colour):
    """A square key cap and what it does; returns the x after it."""
    w = width(key) + 5
    rect(x, y, x + w, y + 12, light)
    frame(x, y, x + w, y + 12, ink)
    text(x + 3, y + 1, key, ink, outline=False)
    text(x + w + 4, y + 1, label, label_colour)
    return x + w + width(label) + 14


def to_canvas(sx, sy):
    """Screen (SDL, top-left origin) to canvas pixels."""
    return sx / K, sy / K
