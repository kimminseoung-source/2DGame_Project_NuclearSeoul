"""같은 색의 네모를 한 번에 그린다. pico2d.draw_rectangle 을 한 프레임에 수천 번 부르면 느려서,
좀비가 많을 때의 그림자·고리·바닥 표시·빛줄기에 쓴다. 좌표는 draw_rectangle 과 같다 (x1, y1, x2, y2)."""
import sdl2
from pico2d import pico2d as p2


def fill(boxes, r, g, b, a=255):
    if not boxes:
        return
    top = p2.canvas_height - 1
    rects = (sdl2.SDL_Rect * len(boxes))(*[(int(x1), int(top - y2), int(x2 - x1 + 1), int(y2 - y1 + 1))
                                           for x1, y1, x2, y2 in boxes])
    sdl2.SDL_SetRenderDrawColor(p2.renderer, r, g, b, a)
    sdl2.SDL_RenderFillRects(p2.renderer, rects, len(boxes))
