"""벌판 모드의 주인공이 바로 보이게 (2026-12-12 채점 "배경에 묻힘"): 그림을 읽을 때 색을 선명하게 하고,
밝은 테두리 바깥에 진한 어두운 외곽선을 둘러 한 장으로 만든다. 원본 PNG는 그대로다."""
import ctypes

import pico2d
import sdl2
from sdl2 import sdlimage

RIM = 0xFFFFF4C8                 # 밝은 테두리
INK = 0xF50A0608                 # 바로 바깥의 어두운 외곽선
INK_SOFT = 0x960A0608            # 한 점 더 바깥
JACKET_ROWS = 0.66               # 그림 높이의 이 위쪽에 있는 붉은 갈색 = 재킷


def _pixels(path):
    raw = sdlimage.IMG_Load(str(path).encode("utf-8"))
    surface = sdl2.SDL_ConvertSurfaceFormat(raw, sdl2.SDL_PIXELFORMAT_ARGB8888, 0)
    sdl2.SDL_FreeSurface(raw)
    s = surface.contents
    data = ctypes.cast(s.pixels, ctypes.POINTER(ctypes.c_uint32))
    return surface, data, s.w, s.h, s.pitch // 4


def _image(surface):
    texture = sdl2.SDL_CreateTextureFromSurface(pico2d.pico2d.renderer, surface)
    sdl2.SDL_SetTextureBlendMode(texture, sdl2.SDL_BLENDMODE_BLEND)
    sdl2.SDL_FreeSurface(surface)
    return pico2d.Image(texture)


def brighter(r, g, b, jacket):
    """한 점의 새 색: 재킷은 선명한 빨강, 나머지는 조금 밝게. 아주 어두운 선은 그대로."""
    if max(r, g, b) < 34:
        return r, g, b
    if jacket and r - g > 14 and r - b > 14 and g < r * 0.76 and r < 190:
        return min(255, int(r * 1.75) + 34), int(g * 0.72), int(b * 0.6)
    return tuple(min(255, int(c * 1.14) + 5) for c in (r, g, b))


def vivid(path):
    surface, data, w, h, pitch = _pixels(path)
    for y in range(h):
        for x in range(w):
            p = data[y * pitch + x]
            if p >> 24:
                r, g, b = brighter(p >> 16 & 255, p >> 8 & 255, p & 255, y < h * JACKET_ROWS)
                data[y * pitch + x] = p & 0xFF000000 | r << 16 | g << 8 | b
    return _image(surface)


def rim(edge_path, sprite_path):
    """밝은 테두리 그림에 어두운 외곽선 두 점을 바깥으로 두른 그림 (몸 안쪽에는 안 칠한다)."""
    surface, data, w, h, pitch = _pixels(edge_path)
    body_surface, body, bw, bh, body_pitch = _pixels(sprite_path)
    inside = {(x, y) for y in range(min(h, bh)) for x in range(min(w, bw)) if body[y * body_pitch + x] >> 24 > 60}
    sdl2.SDL_FreeSurface(body_surface)
    lit = {(x, y) for y in range(h) for x in range(w) if data[y * pitch + x] >> 24 > 60}
    for x, y in lit:
        data[y * pitch + x] = RIM
    done = lit | inside
    ring = lit
    for colour in (INK, INK_SOFT):
        ring = {(x + dx, y + dy) for x, y in ring for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if 0 <= x + dx < w and 0 <= y + dy < h} - done
        for x, y in ring:
            data[y * pitch + x] = colour
        done |= ring
    return _image(surface)
