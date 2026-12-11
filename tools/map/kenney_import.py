"""Kenney CC0 도트에서 벌판 소품·바닥·UI를 골라 지금 팔레트로 바꿔 저장한다.

    python tools/map/kenney_import.py <팩 3개를 풀어 둔 폴더>

폴더 안: roguelike-modern-city/, rpg-urban-pack/, ui-pack-pixel-adventure/  (kenney.nl zip을 그대로 푼 것)
-> assets/kenney/field/, assets/kenney/ui/
원본 1점 = 게임 점 2x2 (정수배). 소품 외곽선은 field_props.py와 같은 방식의 1점 어두운 테.
"""
import colorsys
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from field_props import outlined  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "assets" / "kenney"
T = 16
K = 2

# 이름: (열, 행, 가로칸, 세로칸)  — roguelike-modern-city/Tilemap/tilemap_packed.png
GROUND = {
    "road": (11, 19, 1, 1), "road_dash_h": (9, 19, 1, 1), "road_dash_v": (9, 20, 1, 1),
    "road_yellow_h": (13, 19, 1, 1), "road_yellow_v": (13, 20, 1, 1),
    "crosswalk_a": (9, 22, 1, 1), "crosswalk_b": (12, 22, 1, 1),
    "parking_bay": (15, 21, 2, 2), "parking_p": (13, 24, 1, 1), "manhole": (9, 24, 1, 1),
    "sidewalk": (1, 20, 1, 1), "sidewalk_curb": (1, 22, 1, 1),
    "grass_a": (0, 24, 1, 1), "grass_b": (1, 24, 1, 1),
    "dirt_a": (4, 24, 1, 1), "dirt_b": (5, 24, 1, 1),
    "concrete": (2, 24, 1, 1), "gravel": (8, 24, 1, 1),
    "road_edge_v": (17, 21, 1, 1), "road_corner": (17, 22, 1, 1),
    "road_arrow_up": (19, 21, 1, 1), "road_arrow_down": (19, 22, 1, 1),
    "road_arrow_left": (19, 23, 1, 1), "road_arrow_right": (19, 24, 1, 1),
    "road_x": (11, 24, 1, 1), "road_t": (13, 23, 1, 1),
    "sidewalk_broken_a": (0, 21, 1, 1), "sidewalk_broken_b": (1, 21, 1, 1), "sidewalk_drain": (2, 23, 1, 1),
    "grass_dirt_3x3": (0, 25, 3, 3), "dirt_grass_3x3": (10, 25, 3, 3), "dirt_sprouts": (9, 27, 1, 1),
}
# 바닥색 빼고 무늬만 남기는 장식
MARKS = {"mark_crosswalk_a": "crosswalk_a", "mark_crosswalk_b": "crosswalk_b",
         "mark_parking_bay": "parking_bay", "mark_manhole": "manhole"}
PATCHES = {"patch_grass": (0, 25, 3, 3), "patch_dirt": (10, 25, 3, 3)}
PROPS = {
    "barrel_rust": (32, 3, 1, 1), "barrel_steel": (33, 3, 1, 1), "barrel_broken": (34, 3, 1, 1),
    "trashcan": (15, 13, 1, 1), "trashcan_open": (16, 13, 1, 1), "trash_pile": (12, 13, 1, 1),
    "tires": (13, 14, 1, 1), "tires_pair": (14, 14, 1, 1), "hydrant": (15, 14, 1, 1),
    "box": (13, 16, 1, 1), "box_open": (13, 15, 1, 1), "box_stack": (13, 17, 1, 1),
    "cone": (14, 18, 1, 1), "bench": (17, 15, 2, 1),
    "barrier_orange": (24, 5, 2, 1), "barrier_yellow": (24, 6, 2, 1), "concrete_block": (26, 7, 1, 1),
    "fence_wood": (20, 14, 3, 1), "fence_chain_broken": (15, 17, 3, 2),
    "lamp_single": (1, 16, 1, 3), "sign_round": (19, 13, 1, 1),
    "fence_wood_broken": (20, 16, 3, 1), "fence_chain": (19, 17, 1, 2), "traffic_light": (2, 14, 1, 1),
    "box_pair": (14, 17, 1, 1), "crate_drawer": (12, 17, 1, 1),
    "ac_unit": (24, 8, 1, 1), "machine": (26, 8, 1, 1), "vent": (25, 14, 1, 1),
}
# 차는 칸에 딱 맞지 않아 픽셀 상자로 자른다
CARS = {}
LAMP_DOUBLE = (76, 256, 101, 304)
for colour, top, side_h, front_h in (("green", 256, 32, 32), ("grey", 320, 32, 32), ("rust", 384, 32, 32)):
    CARS[f"car_{colour}_left"] = (496, top, 544, top + side_h)
    CARS[f"car_{colour}_right"] = (544, top, 592, top + side_h)
    CARS[f"car_{colour}_down"] = (496, top + side_h, 528, top + side_h + front_h)
    CARS[f"car_{colour}_up"] = (528, top + side_h, 560, top + side_h + front_h)
BUILDING = {
    "roof_red": (0, 0, 2, 2), "roof_dark": (8, 0, 2, 2), "roof_grey": (16, 0, 2, 2),
    "wall_brick": (1, 5, 3, 4), "wall_grey": (5, 5, 3, 4), "wall_concrete_low": (9, 2, 3, 1),
    "wall_tan": (9, 5, 3, 4), "window": (25, 15, 1, 1), "window_barred": (25, 16, 1, 1),
    "window_broken": (30, 15, 1, 2), "door_glass": (23, 21, 1, 2), "door_dark": (29, 21, 1, 2),
}


# rpg-urban-pack/Tilemap/tilemap_packed.png
URBAN_BUILD = {"door_orange": (13, 10, 1, 1), "window_boarded": (11, 11, 1, 1),
               "window_smashed": (12, 11, 1, 1), "door_open": (14, 11, 1, 1)}
URBAN_TREES = {"tree_round_big": (16, 8, 1, 2), "tree_round_small": (17, 8, 1, 2),
               "tree_autumn_big": (16, 11, 1, 2), "tree_autumn_small": (17, 11, 1, 2)}
URBAN_CARS = {}                                          # 픽셀 상자
for colour, top in (("taxi", 224), ("red", 256)):
    URBAN_CARS[f"car_{colour}_a"] = (240, top, 272, top + 32)
    URBAN_CARS[f"car_{colour}_front"] = (272, top, 288, top + 32)
    URBAN_CARS[f"car_{colour}_b"] = (288, top, 320, top + 32)
    URBAN_CARS[f"car_{colour}_back"] = (320, top, 336, top + 32)
URBAN_CARS["truck_green_front"] = (336, 224, 352, 256)
URBAN_CARS["truck_green_side"] = (336, 256, 368, 272)


def grade(img, sat, val, tint=(70, 80, 74), mix=0.12):
    """채도·명도를 낮추고 회녹색 쪽으로 조금 섞는다."""
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            c = colorsys.hsv_to_rgb(h, s * sat, v * val)
            px[x, y] = tuple(round(c[i] * 255 * (1 - mix) + tint[i] * mix) for i in range(3)) + (a,)
    return out


def ground_grade(name, img):
    if name.startswith(("grass", "patch_grass")):
        return grade(img, 0.50, 0.58, (96, 90, 58), 0.30)
    if name.startswith(("dirt", "patch_dirt")):
        return grade(img, 0.45, 0.55, (84, 88, 80), 0.30)
    if name.startswith(("sidewalk", "concrete", "gravel")):
        return grade(img, 0.60, 0.63, (84, 88, 87), 0.20)
    if "yellow" in name:
        return grade(img, 0.70, 0.80, (74, 80, 80), 0.30)
    return grade(img, 0.45, 0.72, (84, 90, 90), 0.38)       # 아스팔트·흰 선


def double(img):
    return img.resize((img.width * K, img.height * K), Image.NEAREST)


def edge(img):
    """2배 확대한 뒤 사방에 1점 여백을 두고 어두운 테를 두른다."""
    pad = Image.new("RGBA", (img.width + 2, img.height + 2), (0, 0, 0, 0))
    pad.paste(img, (1, 1))
    return outlined(pad)


def key_out(img, drop):
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            if drop(*px[x, y][:3]):
                px[x, y] = (0, 0, 0, 0)
    return out


def tiles(sheet, box, size=T):
    c, r, w, h = box
    return sheet.crop((c * size, r * size, (c + w) * size, (r + h) * size))


# ---- UI ----
# 밝기 -> HUD 색 (어두운 갈색 판 + 황동 테)
RAMP = [(0, (10, 8, 8)), (70, (14, 11, 10)), (95, (24, 18, 14)), (128, (40, 30, 22)),
        (150, (128, 92, 48)), (190, (170, 130, 72)), (255, (232, 214, 170))]


def ramp(img):
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            for (l0, c0), (l1, c1) in zip(RAMP, RAMP[1:]):
                if lum <= l1:
                    f = max(0.0, (lum - l0) / (l1 - l0))
                    px[x, y] = tuple(round(c0[i] + (c1[i] - c0[i]) * f) for i in range(3)) + (a,)
                    break
    return out


# 이름: (크기 폴더, 열, 행, 가로칸, 세로칸, 색 방식)
UI = {
    "panel_plain": ("Large tiles", 1, 1, 1, 1, "ramp"),
    "panel_inset": ("Large tiles", 1, 0, 1, 1, "ramp"),
    "panel_riveted": ("Large tiles", 3, 2, 1, 1, "ramp"),
    "panel_corners": ("Large tiles", 4, 0, 1, 1, "ramp"),
    "frame_empty": ("Large tiles", 6, 2, 1, 1, "ramp"),
    "banner_red": ("Large tiles", 4, 3, 3, 1, "mute"),
    "button": ("Small tiles", 3, 1, 1, 1, "ramp"),
    "button_light": ("Small tiles", 3, 2, 1, 1, "mute"),
    "button_close": ("Small tiles", 4, 1, 1, 1, "ramp"),
    "button_round": ("Small tiles", 0, 1, 1, 1, "ramp"),
    "slot_red": ("Small tiles", 2, 3, 1, 1, "mute"),
    "slot_green": ("Small tiles", 6, 3, 1, 1, "mute"),
    "icon_alert": ("Small tiles", 8, 3, 1, 1, "mute"),
    "icon_plus": ("Small tiles", 9, 3, 1, 1, "mute"),
    "icon_arrow_up": ("Small tiles", 9, 0, 1, 1, "mute"),
}


def main(src):
    src = Path(src)
    city = Image.open(src / "roguelike-modern-city/Tilemap/tilemap_packed.png").convert("RGBA")
    field, ui = OUT / "field", OUT / "ui"
    field.mkdir(parents=True, exist_ok=True)
    ui.mkdir(parents=True, exist_ok=True)
    saved = []

    def save(img, folder, name):
        img.save(folder / f"{name}.png")
        saved.append((folder.name, name, img.size))

    for name, box in GROUND.items():
        save(double(ground_grade(name, tiles(city, box))), field, f"tile_{name}")
    for name, base in MARKS.items():
        raw = tiles(city, GROUND[base])
        keyed = key_out(raw, lambda r, g, b: max(r, g, b) < 100)     # 아스팔트(어두운 회색) 지움
        save(double(grade(keyed, 0.45, 0.68, (84, 90, 90), 0.30)), field, name)
    for name, box in PATCHES.items():
        raw = tiles(city, box)
        if name == "patch_grass":
            raw = key_out(raw, lambda r, g, b: r > g)       # 둘레 흙색을 지운다
        else:
            raw = key_out(raw, lambda r, g, b: g > r)       # 둘레 풀색을 지운다
        save(double(ground_grade(name, raw)), field, name)
    for name, box in PROPS.items():
        img = tiles(city, box)
        img = img.crop(img.getbbox())
        sat, val = (0.55, 0.68)
        if name.startswith(("lamp", "fence", "sign")):
            val = 0.60
        save(edge(double(grade(img, sat, val))), field, f"prop_{name}")
    for name, box in CARS.items():
        img = city.crop(box)
        img = img.crop(img.getbbox())
        save(edge(double(grade(img, 0.48, 0.55, (62, 62, 58), 0.15))), field, name)
    img = city.crop(LAMP_DOUBLE)
    save(edge(double(grade(img.crop(img.getbbox()), 0.55, 0.60))), field, "prop_lamp_double")
    for name, box in BUILDING.items():
        save(double(grade(tiles(city, box), 0.50, 0.60)), field, f"build_{name}")

    urban = Image.open(src / "rpg-urban-pack/Tilemap/tilemap_packed.png").convert("RGBA")
    for name, box in URBAN_BUILD.items():
        save(double(grade(tiles(urban, box), 0.50, 0.60)), field, f"build_{name}")
    for name, box in URBAN_TREES.items():
        img = tiles(urban, box)
        img = img.crop(img.getbbox())
        tint = (112, 84, 48) if "autumn" in name else (82, 96, 52)
        save(edge(double(grade(img, 0.50, 0.58, tint, 0.38))), field, f"prop_{name}")
    for name, box in URBAN_CARS.items():
        img = urban.crop(box)
        img = img.crop(img.getbbox())
        save(edge(double(grade(img, 0.45, 0.55, (62, 62, 58), 0.18))), field, name)

    for name, (size_dir, c, r, w, h, how) in UI.items():
        size = 32 if size_dir.startswith("Large") else 16
        sheet = Image.open(src / "ui-pack-pixel-adventure/Tilesheets" / size_dir /
                           "Thick outline/tilemap_packed.png").convert("RGBA")
        img = tiles(sheet, (c, r, w, h), size)
        img = img.crop(img.getbbox())
        if how == "ramp":
            img = ramp(img)
        elif name == "banner_red":
            img = grade(img, 0.85, 0.62, (60, 30, 24), 0.12)
        else:
            img = grade(img, 0.75, 0.82, (60, 46, 34), 0.10)
        save(double(img), ui, name)

    (OUT / "LICENSE.txt").write_text(
        "assets/kenney/ 의 그림은 Kenney (www.kenney.nl) 팩을 잘라 색을 바꾼 것.\n"
        "라이선스: Creative Commons Zero (CC0 1.0)  https://creativecommons.org/publicdomain/zero/1.0/\n\n"
        "- Roguelike Modern City   https://kenney.nl/assets/roguelike-modern-city\n"
        "- RPG Urban Pack          https://kenney.nl/assets/rpg-urban-pack  (차·나무·문·창문)\n"
        "- UI Pack - Pixel Adventure  https://kenney.nl/assets/ui-pack-pixel-adventure\n\n"
        "변환 스크립트: tools/map/kenney_import.py\n", encoding="utf-8")
    for folder, name, size in saved:
        print(f"{folder}/{name}.png {size[0]}x{size[1]}")
    print(len(saved), "files")


if __name__ == "__main__":
    main(sys.argv[1])
