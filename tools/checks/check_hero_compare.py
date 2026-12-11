"""라이플 주인공과 권총 주인공(시험 스위치 BUSAN_LOOK=pistol)을 같은 장면에서 나란히 찍는다.

    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/check_hero_compare.py
결과: tools/checks/shots/hero_compare.png (정지·걷기·왼쪽), hero_compare.gif (움직임), horde_cmp_*_crowd.png
"""
import os
import random
from pathlib import Path

_here = Path(__file__).resolve().parent
_setup = (_here / "check_horde.py").read_text(encoding="utf-8").split('frames(5)\nsave("title")')[0]
exec(compile(_setup, str(_here / "check_horde.py"), "exec"))

from PIL import Image, ImageDraw, ImageFont
from settings import ROOT

SHOTS = _here / "shots"
app.state = "play"
BOX = 200            # 화면에서 잘라 올 크기 (주인공 둘레)


def grab():
    save("cmp_tmp")
    im = Image.open(SHOTS / "horde_cmp_tmp.png").convert("RGB")
    hero = g.hero
    sx, sy = g.on_screen(hero.x, hero.y + 30)       # 640x360 캔버스 좌표
    k = im.width / 640
    cx, cy = int(sx * k), int(sy * k)
    return im.crop((cx - BOX // 2, cy - BOX // 2, cx + BOX // 2, cy + BOX // 2))


def tick(n=1, walk=(0, 0), zombie=None):
    for _ in range(n):
        g.hero.x += walk[0] / 60
        g.hero.y += walk[1] / 60
        if zombie is not None:
            zombie.x, zombie.y = g.hero.x + zombie.off, g.hero.y
            zombie.health = zombie.full_health
        app.update(1 / 60, keys)
        if g.growth.paused:
            g.growth.choice, g.growth.freeze = None, 0.0
    pico2d.clear_canvas()
    app.draw()


def scene(choice):
    """같은 순서로: 오른쪽 사격 정지, 걷기 4장, 왼쪽 사격 정지."""
    random.seed(7)
    g.hero_choice = choice
    g.reset()
    g.dev.god = True
    g.growth.need = lambda: 10 ** 9
    g.spawner.next_in = g.spawner.wave_at = 10 ** 9
    g.specials.elite_at = 10 ** 9
    g.zombies[:] = []
    tick(30)
    stills, moving = [], []
    sprites.clear()
    z = g.spawner.make(g, g.hero.x + 300, g.hero.y, kind="walker")
    z.off, z.pace = 260, 0.0
    tick(40, zombie=z)
    stills.append(grab())
    for i in range(24):                    # 걸으면서 쏘기
        tick(3, zombie=z, walk=(0, 0))
        moving.append(grab())
    for i in range(4):
        keys[sdl2.SDL_SCANCODE_D] = 1
        for _ in range(7):
            app.update(1 / 60, keys)
            z.x, z.y, z.health = g.hero.x + z.off, g.hero.y, z.full_health
        pico2d.clear_canvas()
        app.draw()
        stills.append(grab())
        moving.append(stills[-1])
        sprites.append(g.pistol_look.sprite)
    keys[sdl2.SDL_SCANCODE_D] = 0
    z.off = -260
    tick(40, zombie=z)
    stills.append(grab())
    moving.append(stills[-1])
    g.zombies[:] = []
    for _ in range(45):
        g.spawner.make(g, *g.spawner.spot(g))
    tick(150)
    save(f"cmp_{choice}_crowd")
    return stills, moving


import sdl2

sprites = []
rows = {c: scene(c) for c in ("rifle", "pistol")}
font = ImageFont.truetype(str(ROOT / "assets/fonts/galmuri/Galmuri11.ttf"), 22)
labels = ["겨누기", "걷기 1", "걷기 2", "걷기 3", "걷기 4", "왼쪽"]
sheet = Image.new("RGB", (110 + BOX * 6, 40 + BOX * 2), (22, 18, 14))
d = ImageDraw.Draw(sheet)
for i, text in enumerate(labels):
    d.text((110 + BOX * i + 60, 8), text, font=font, fill=(236, 228, 206))
for r, (choice, name) in enumerate((("rifle", "지금\n(라이플)"), ("pistol", "예전\n(권총)"))):
    d.text((10, 40 + BOX * r + 70), name, font=font, fill=(242, 181, 68))
    for i, im in enumerate(rows[choice][0]):
        sheet.paste(im, (110 + BOX * i, 40 + BOX * r))
sheet.save(SHOTS / "hero_compare.png")

frames_out = []
for a, b in zip(rows["rifle"][1], rows["pistol"][1]):
    f = Image.new("RGB", (BOX * 2 + 10, BOX + 34), (22, 18, 14))
    f.paste(a, (0, 34))
    f.paste(b, (BOX + 10, 34))
    dd = ImageDraw.Draw(f)
    dd.text((50, 5), "지금 (라이플)", font=font, fill=(242, 181, 68))
    dd.text((BOX + 60, 5), "예전 (권총)", font=font, fill=(242, 181, 68))
    frames_out.append(f.resize((f.width * 2, f.height * 2), Image.NEAREST))
frames_out[0].save(SHOTS / "hero_compare.gif", save_all=True, append_images=frames_out[1:], duration=90, loop=0)
assert g.pistol_look is g.gun_looks["pistol"] and g.hero.weapon["shot"]
# 겨눌 상대가 있으면 걷든 서든 총을 든 자세이고, 한 발마다 몸이 뒤로 밀렸다 돌아온다
g.zombies[:] = []
z = g.spawner.make(g, g.hero.x + 420, g.hero.y, kind="walker")      # 예전 사거리(330)보다 먼 놈
z.off, z.pace = 420, 0.0
seen, kicks = set(), []
tick(30, zombie=z)
for _ in range(90):
    tick(1, zombie=z)
    seen.add(g.pistol_look.sprite)
    kicks.append(g.hero_offset()[0])
assert g.auto_target is z and not (seen - {"aim", "recoil"}), seen
assert min(kicks) < -2 and max(kicks) == 0, (min(kicks), max(kicks))
print("aim poses", sorted(seen), "kick", round(min(kicks), 1))
assert g.pistol_look.gun_shift() == 0 and all(s.startswith("aim_walk") for s in sprites), sprites
print("check_hero_compare: OK", len(frames_out), "frames")
