"""Drawn small effects (GPT 2026-12-01, assets/effects/vfx_v1/, 요청서 docs/collab/requests/2026-12-01_효과_스프라이트.md):
gun flame (normal / silencer), smoke, hit spark, blood burst, dust, casing, crystal glint.
Each picture's pixel = one canvas pixel (1/DOT world units). The flames are drawn pointing east and
north-east; any other aim turns the nearer one by a multiple of 90 degrees so the dots stay square.
If the folder is missing, `ok()` is False and the callers keep the old drawn shapes."""
import json
import random
from math import atan2, cos, pi, sin

import pico2d

from settings import DOT, ROOT

FOLDER = ROOT / "assets" / "effects" / "vfx_v1"
FRAME_TIME = 1 / 60                                   # one picture per game frame (요청서: 0.05초 안에 끝남)
FPS = {"flash": 60, "smoke": 14, "spark_hit": 40, "blood_hit": 30, "dust": 20, "crystal_glint": 16}
_img, _pivot = {}, None
on = True                                            # VFX_SPRITES=0 turns them off (comparisons)


_have = None                                         # 폴더가 있는지는 한 번만 본다 (프레임마다 디스크를 읽지 않게)


def ok():
    global _have
    if _have is None:
        _have = FOLDER.is_dir()
    return on and _have


def _load(name):
    global _pivot
    if _pivot is None:
        try:
            _pivot = json.load(open(FOLDER / "pivots.json", encoding="utf-8"))
        except (OSError, ValueError):
            _pivot = {}
    if name not in _img:
        _img[name] = pico2d.load_image(str(FOLDER / name))
    return _img[name]


def frames(prefix):
    n = 0
    while (FOLDER / f"{prefix}_{n + 1}.png").exists():
        n += 1
    return n


_count = {}


def count(prefix):
    if prefix not in _count:
        _count[prefix] = frames(prefix)
    return _count[prefix]


class Fx:
    """One play of `prefix`_1.. at (x, y), the picture's pivot on that point, turned by `rot` (radians)."""
    def __init__(self, prefix, x, y, rot=0.0, fps=None, flip="", rise=0.0):
        self.prefix, self.x, self.y, self.rot, self.flip, self.rise = prefix, x, y, rot, flip, rise
        self.n = max(1, count(prefix))
        self.fps = fps or FPS.get(prefix.split("_")[0], FPS.get(prefix, 30))
        self.age = 0.0

    def update(self, dt):
        self.age += dt
        return self.age < self.n / self.fps

    def draw(self, cam_x, cam_y):
        name = f"{self.prefix}_{min(self.n, int(self.age * self.fps) + 1)}.png"
        img = _load(name)
        px, py = _pivot.get(name, {}).get("pivot", (img.w / 2, img.h / 2))
        ox, oy = (img.w / 2 - px) / DOT, -(img.h / 2 - py) / DOT     # pivot -> centre, y up
        if self.flip == "h":
            ox = -ox
        c, s = cos(self.rot), sin(self.rot)
        cx = self.x + ox * c - oy * s - cam_x
        cy = self.y + ox * s + oy * c + self.rise * self.age - cam_y
        img.composite_draw(self.rot, self.flip, round(cx * DOT) / DOT, round(cy * DOT) / DOT,
                           img.w / DOT, img.h / DOT)


def flame(x, y, ux, uy, silenced=False):
    """The gun flame along (ux, uy): east or north-east art, turned by quarter turns."""
    k = round(atan2(uy, ux) / (pi / 4)) % 8          # nearest of 8 directions
    base = ("flash_s" if silenced else "flash") + ("_ne" if k % 2 else "_e")
    if not silenced and k % 2 == 0 and random.random() < .5 and count("flash_e_alt"):
        base = "flash_e_alt"
    return Fx(base, x, y, rot=(k - k % 2) * pi / 4)


def smoke(x, y, ux, uy):
    return Fx("smoke", x + ux * 6, y + uy * 6, rise=14.0)
