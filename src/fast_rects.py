"""같은 색의 네모를 한 번에 그린다. pico2d.draw_rectangle 을 한 프레임에 수천 번 부르면 느려서,
좀비가 많을 때의 그림자·고리·바닥 표시·빛줄기에 쓴다. 좌표는 draw_rectangle 과 같다 (x1, y1, x2, y2)."""
from array import array

import sdl2
from pico2d import pico2d as p2


_one = sdl2.SDL_Rect()          # 하나를 돌려 쓴다 (매번 새로 만드는 것이 draw_rectangle 시간의 절반)


def one(x1, y1, x2, y2, r, g, b, a=255):
    """draw_rectangle(..., filled=True) 와 같다."""
    _one.x, _one.y = int(x1), int(p2.canvas_height - 1 - y2)
    _one.w, _one.h = int(x2 - x1 + 1), int(y2 - y1 + 1)
    sdl2.SDL_SetRenderDrawColor(p2.renderer, r, g, b, a)
    sdl2.SDL_RenderFillRect(p2.renderer, _one)


def fill(boxes, r, g, b, a=255):
    if not boxes:
        return
    top = p2.canvas_height - 1
    ints = array("i")                    # SDL_Rect = int 넷: 하나씩 만들지 않고 숫자만 이어 붙인다
    add = ints.extend
    for x1, y1, x2, y2 in boxes:
        add((int(x1), int(top - y2), int(x2 - x1 + 1), int(y2 - y1 + 1)))
    rects = (sdl2.SDL_Rect * len(boxes)).from_buffer(ints)
    sdl2.SDL_SetRenderDrawColor(p2.renderer, r, g, b, a)
    sdl2.SDL_RenderFillRects(p2.renderer, rects, len(boxes))
