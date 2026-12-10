"""멀수록 흐릿하게 (2026-12-10 사용자 "시야는 전체가 보이는데 좀 흐릿하면 좋을 것 같은데").

화면 전체는 그대로 보이고, 주인공에게서 멀어질수록 흐려지고 살짝 어두워진다.
방법: 월드 그림을 작게 두 번 줄여(부드럽게 섞임) 흐린 사본을 만들고, 그물 모양 삼각형의 꼭짓점마다
거리에 따른 투명도를 줘서 원본 위에 덮는다. 한 프레임에 텍스처 복사 2번 + 그리기 1번."""
import ctypes
from math import hypot

import sdl2
from pico2d import pico2d as canvas

from settings import HEIGHT, WIDTH

CLEAR_R = 220          # 화면 px: 이 안은 또렷하다
FULL_R = 640           # 이 밖은 가장 흐리다
ALPHA = 225            # 가장 바깥에서 흐린 사본이 덮는 정도
SHADE = 0.76           # 가장 바깥의 밝기
SHRINK = (2, 4)        # 흐린 사본을 만드는 축소 단계
COLS, ROWS = 18, 11    # 그물 칸

_tex = {}


def _small(name, w, h):
    key = (name, w, h)
    if key not in _tex:
        t = sdl2.SDL_CreateTexture(canvas.renderer, sdl2.SDL_PIXELFORMAT_RGBA8888,
                                   sdl2.SDL_TEXTUREACCESS_TARGET, w, h)
        sdl2.SDL_SetTextureScaleMode(t, sdl2.SDL_ScaleModeLinear)
        sdl2.SDL_SetTextureBlendMode(t, sdl2.SDL_BLENDMODE_BLEND)
        _tex[key] = t
    return _tex[key]


def amount(d):
    """거리 d(화면 px)에서 흐림 정도 0..1 (부드러운 S자)."""
    k = max(0.0, min(1.0, (d - CLEAR_R) / (FULL_R - CLEAR_R)))
    return k * k * (3 - 2 * k)


def draw(game):
    if game.zoom_shown != game.zoom:           # 확대가 움직이는 짧은 동안은 건너뛴다
        return
    ren = canvas.renderer
    cw, ch = game.canvas_size
    a = _small("a", cw // SHRINK[0], ch // SHRINK[0])
    b = _small("b", cw // SHRINK[1], ch // SHRINK[1])
    sdl2.SDL_SetTextureScaleMode(game.target, sdl2.SDL_ScaleModeLinear)
    sdl2.SDL_SetRenderTarget(ren, a)
    sdl2.SDL_RenderCopy(ren, game.target, None, None)
    sdl2.SDL_SetTextureScaleMode(game.target, sdl2.SDL_ScaleModeNearest)
    sdl2.SDL_SetRenderTarget(ren, b)
    sdl2.SDL_RenderCopy(ren, a, None, None)
    sdl2.SDL_SetRenderTarget(ren, None)
    # 흐린 사본이 화면에서 차지하는 크기: 원본과 똑같이 (정수 배 확대)
    w, h = cw * game.zoom, ch * game.zoom
    hx = (game.hero.x - game.cam[0]) * WIDTH / game.view_w
    hy = HEIGHT - (game.hero.y - game.cam[1] + 20) * HEIGHT / game.view_h
    verts = (sdl2.SDL_Vertex * ((COLS + 1) * (ROWS + 1)))()
    n = 0
    for j in range(ROWS + 1):
        y = h * j / ROWS
        for i in range(COLS + 1):
            x = w * i / COLS
            k = amount(hypot(x - hx, (y - hy) * 1.25))
            v = verts[n]
            v.position.x, v.position.y = x, y
            light = round(255 * (1 - (1 - SHADE) * k))
            v.color.r = v.color.g = light
            v.color.b = min(255, light + round(10 * k))
            v.color.a = round(ALPHA * k)
            v.tex_coord.x, v.tex_coord.y = i / COLS, j / ROWS
            n += 1
    order = []
    for j in range(ROWS):
        for i in range(COLS):
            p = j * (COLS + 1) + i
            order += (p, p + 1, p + COLS + 1, p + 1, p + COLS + 2, p + COLS + 1)
    indices = (ctypes.c_int * len(order))(*order)
    sdl2.SDL_RenderGeometry(ren, b, verts, n, indices, len(order))
