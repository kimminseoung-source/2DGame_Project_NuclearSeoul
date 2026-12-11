"""Shared colours, fonts and drawing helpers so every panel looks the same."""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

import pico2d
import sdl2
from pico2d import pico2d as canvas


FONT_PATH = Path(pico2d.__file__).parent / "data" / "ConsolaMalgun.ttf"
if getattr(sys, "frozen", False):      # 배포판: 다시 나눠 줘도 되는 글꼴(OFL)만 담는다
    FONT_PATH = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "galmuri" / "Galmuri11.ttf"

# Palette ------------------------------------------------------------------
PANEL = (14, 20, 27)
PANEL_RAISED = (30, 42, 52)
PANEL_ALPHA = 225
BORDER = (64, 80, 92)
BORDER_LIGHT = (135, 170, 157)
TEXT = (232, 230, 220)
MUTED = (150, 165, 175)
DIM = (92, 100, 106)
ACCENT = (252, 218, 143)
PARTY = (97, 197, 156)
ENEMY = (214, 92, 76)
DANGER = (255, 140, 92)
MISS = (181, 197, 209)
CRITICAL = (255, 214, 127)
# Turn resources use BG3's shape language: action circle, bonus triangle,
# reaction star, plus a bar for movement.
ACTION = (96, 200, 118)
BONUS = (240, 152, 64)
REACTION = (186, 132, 236)
MOVE = (112, 168, 214)

_fonts = {}


def enable_blending():
    """Let panels use alpha so the street stays visible behind them."""
    sdl2.SDL_SetRenderDrawBlendMode(canvas.renderer, sdl2.SDL_BLENDMODE_BLEND)


def font(size=16):
    if size not in _fonts:
        _fonts[size] = pico2d.load_font(str(FONT_PATH), size)
    return _fonts[size]


def text_width(text, size=16):
    return sum(size * 0.95 if ord(ch) > 127 else size * 0.55 for ch in text)


def text(x, y, value, color=TEXT, size=16):
    font(size).draw(x, y, value, color)


def text_center(x, y, value, color=TEXT, size=16):
    font(size).draw(x - text_width(value, size) / 2, y, value, color)


# Words over the world (marks over the infected, item names, the exit sign). In the dot look the
# world is drawn shrunk onto a pixel canvas, so words there would come out tiny and blurred: they
# are collected while the world is drawn (camera-relative world units) and written afterwards on
# the screen in the pixel font (play.Game.draw).
world_labels = None


def world_text_center(x, y, value, color=TEXT, size=16):
    if world_labels is not None:
        world_labels.append((x, y, value, color))
    else:
        text_center(x, y, value, color, size)


def panel(left, bottom, right, top, border=BORDER, fill=PANEL, alpha=PANEL_ALPHA):
    pico2d.draw_rectangle(left, bottom, right, top, *fill, alpha, filled=True)
    pico2d.draw_rectangle(left, bottom, right, top, *border)
    # A faint top highlight gives the flat boxes a little depth.
    pico2d.draw_line(left + 1, top - 1, right - 1, top - 1, *[min(255, c + 24) for c in fill])


def bar(left, bottom, width, height, ratio, color, back=(38, 46, 54)):
    pico2d.draw_rectangle(left, bottom, left + width, bottom + height, *back, filled=True)
    ratio = max(0.0, min(1.0, ratio))
    if ratio:
        pico2d.draw_rectangle(left, bottom, left + width * ratio, bottom + height, *color, filled=True)


def action_icon(x, y, radius, available):
    color = ACTION if available else DIM
    pico2d.draw_circle(x, y, radius, *color, filled=available)
    pico2d.draw_circle(x, y, radius, *color)


def bonus_icon(x, y, radius, available):
    color = BONUS if available else DIM
    points = [(x + radius * cos(radians(90 + 120 * i)), y + radius * sin(radians(90 + 120 * i)))
              for i in range(3)]
    if available:
        # Fill by sweeping horizontal lines between the two sides.
        top, left, right = points
        steps = int(top[1] - left[1])
        for step in range(steps + 1):
            t = step / max(1, steps)
            yy = top[1] - step
            pico2d.draw_line(top[0] + (left[0] - top[0]) * t, yy, top[0] + (right[0] - top[0]) * t, yy, *color)
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        pico2d.draw_line(x1, y1, x2, y2, *color)


def reaction_icon(x, y, radius, available):
    color = REACTION if available else DIM
    points = []
    for i in range(10):
        r = radius if i % 2 == 0 else radius * 0.45
        angle = pi / 2 + i * pi / 5
        points.append((x + r * cos(angle), y + r * sin(angle)))
    if available:
        for px, py in points:
            pico2d.draw_line(x, y, px, py, *color)
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        pico2d.draw_line(x1, y1, x2, y2, *color)


def d20_icon(x, y, radius, face, color, size=16):
    hexagon = [(x + radius * cos(radians(90 + 60 * i)), y + radius * sin(radians(90 + 60 * i)))
               for i in range(6)]
    for (x1, y1), (x2, y2) in zip(hexagon, hexagon[1:] + hexagon[:1]):
        pico2d.draw_line(x1, y1, x2, y2, *color)
    text_center(x, y, str(face), color, size)


# Screen regions -------------------------------------------------------------
# The window is the exploration canvas (world + top HUD strip) with a hotbar
# strip added underneath. Each region is drawn with its own viewport so the
# existing world code keeps its coordinates and the bar starts at y = 0.
WORLD_HEIGHT = 480 + 64
BOTTOM_HEIGHT = 104
SCREEN_WIDTH = 768
SCREEN_HEIGHT = WORLD_HEIGHT + BOTTOM_HEIGHT


def _region(top, height, left=0):
    sdl2.SDL_RenderSetViewport(canvas.renderer, sdl2.SDL_Rect(left, top, SCREEN_WIDTH, height))
    canvas.canvas_height = height


def begin_world(dx=0, dy=0):
    """World region; dx, dy nudge it on screen (screen shake), right and up positive."""
    _region(-dy, WORLD_HEIGHT, dx)


def begin_bottom():
    _region(WORLD_HEIGHT, BOTTOM_HEIGHT)


def end_regions():
    sdl2.SDL_RenderSetViewport(canvas.renderer, None)
    canvas.canvas_height = SCREEN_HEIGHT


def split_mouse(sdl_x, sdl_y):
    """Map an SDL mouse position to ("world", x, y) or ("bottom", x, y)."""
    if sdl_y < WORLD_HEIGHT:
        return "world", sdl_x, WORLD_HEIGHT - 1 - sdl_y
    return "bottom", sdl_x, SCREEN_HEIGHT - 1 - sdl_y


def ring(x, y, radius, color, thickness=3):
    for offset in range(thickness):
        pico2d.draw_circle(x, y, radius - offset, *color)

def dial_point(x, y, radius, degrees):
    """Point on a dial; 0 degrees is 12 o'clock and angles run clockwise."""
    angle = radians(degrees)
    return x + radius * sin(angle), y + radius * cos(angle)


def wedge(x, y, radius, start, end, color, step=0.6):
    """Filled pie slice between two dial angles (clockwise from 12 o'clock)."""
    degrees = start
    while degrees < end:
        pico2d.draw_line(x, y, *dial_point(x, y, radius, degrees), *color)
        degrees += step
    pico2d.draw_line(x, y, *dial_point(x, y, radius, end), *color)


def ellipse(x, y, rx, ry, color, segments=28, dashed=False):
    points = [(x + rx * cos(2 * pi * i / segments), y + ry * sin(2 * pi * i / segments))
              for i in range(segments)]
    for index, ((x1, y1), (x2, y2)) in enumerate(zip(points, points[1:] + points[:1])):
        if dashed and index % 2:
            continue
        pico2d.draw_line(x1, y1, x2, y2, *color)

# ---- 9칸 늘이기 틀 (2026-12-01, UI_DESIGN_SPEC 7장 "틀·꼬리표 그리기 도구") --------------------------
# All framed UI (HUD plates, the pause board, the result paper, tags, menu boards) goes through
# frame9(). When GPT's drawing assets/ui/frames/<name>.png exists it is drawn as a 9-slice (corners
# kept, edges and middle stretched, whole pixel-canvas units); until then a stand-in is drawn from
# the shapes we already have (hud.metal_plate, a flat paper sheet, a wooden board).
FRAMES_DIR = Path(__file__).resolve().parents[1] / "assets" / "ui" / "frames"
FRAME_CORNER = 6                       # canvas px of a corner (spec: 6 x 6 dots)
_frame_imgs = {}
FALLBACK = {"hud": "plate", "gun": "plate", "board": "board", "board_hot": "board_hot", "paper": "paper",
            "tag": "paper", "cloth": "board", "note": "paper"}
WOOD, WOOD_EDGE, WOOD_LIT = (58, 46, 36), (122, 96, 72), (90, 74, 60)
PAPER_C, PAPER_EDGE, PAPER_SHADE = (230, 224, 210), (90, 74, 60), (196, 188, 170)
HOT = (242, 181, 68)                   # the one accent (spec 3: #F2B544)


def frame_image(name):
    """The drawn frame for `name`, or None while it does not exist yet."""
    if name not in _frame_imgs:
        path = FRAMES_DIR / f"{name}.png"
        _frame_imgs[name] = pico2d.load_image(str(path)) if path.exists() else None
    return _frame_imgs[name]


UNIFIED = False        # 2026-12-10 뱀서 모드: 모든 틀을 갈색+주황 하나로 (타이틀 화면에 맞춤)
UNI_FILL, UNI_OUT, UNI_EDGE, UNI_LIT = (36, 27, 20), (18, 12, 8), (150, 104, 52), (74, 54, 36)


def panel(l, t, r, b, hot=False):
    """The one frame of the unified look: dark brown, a dark outline, an orange-brown inner edge."""
    import pixel_ui as px
    px.rect(l, t, r, b, UNI_FILL)
    px.frame(l, t, r, b, UNI_OUT)
    px.frame(l + 1, t + 1, r - 1, b - 1, HOT if hot else UNI_EDGE)
    px.rect(l + 2, t + 2, r - 2, t + 2, UNI_LIT)


def frame9(l, t, r, b, name="hud", hot=False):
    """A frame filling canvas pixels l..r, t..b (pixel_ui canvas, top-left origin). `hot` = the
    accent edge (a hovered menu board). Returns how it was drawn: "art" or the stand-in's name."""
    import pixel_ui as px
    if UNIFIED:
        panel(l, t, r, b, hot)
        return "unified"
    img = frame_image(name)
    if img is not None:
        c = FRAME_CORNER
        w, h = r - l + 1, b - t + 1
        iw, ih = img.w, img.h
        cols = ((0, c, l, c), (c, iw - 2 * c, l + c, w - 2 * c), (iw - c, c, r + 1 - c, c))
        rows = ((ih - c, c, t, c), (c, ih - 2 * c, t + c, h - 2 * c), (0, c, b + 1 - c, c))   # image rows bottom-up
        for sx, sw, dx, dw in cols:
            for sy, sh, dy, dh in rows:
                if dw > 0 and dh > 0:
                    img.clip_draw(sx, sy, sw, sh, (dx + dw / 2) * px.K, px.HEIGHT - (dy + dh / 2) * px.K,
                                  dw * px.K, dh * px.K)
        if hot:
            px.frame(l, t, r, b, HOT)
        return "art"
    kind = FALLBACK.get(name, "plate")
    if kind == "plate":
        import hud
        hud.metal_plate(l, t, r, b)
    elif kind == "paper":
        px.rect(l, t, r, b, PAPER_C)
        px.rect(l, b, r, b, PAPER_SHADE)              # the sheet's lower edge, a little darker
        px.frame(l, t, r, b, PAPER_EDGE)
    else:                                             # a wooden board: dark planks, a lit top
        px.rect(l, t, r, b, WOOD)
        px.frame(l, t, r, b, WOOD_EDGE)
        px.rect(l + 1, t + 1, r - 1, t + 1, WOOD_LIT)
        for y in range(t + 7, b - 2, 7):              # plank seams
            px.rect(l + 2, y, r - 2, y, (46, 36, 28))
    if hot:
        px.frame(l, t, r, b, HOT)
        px.frame(l - 1, t - 1, r + 1, b + 1, HOT)
    return kind