"""Screen UI over the world (2026-11-15 "UI적인 측면을 많이 개선해 보자, 인벤토리 등등").

- bottom left: the status panel - the health bar and the status icons (bleeding, slowed, sneaking: condition.py)
- bottom middle: quick slots (bag contents with their keys)
- top left: the goal and how many infected are left
- above the slots: the latest message, fading away
- Tab: the bag laid out on a ground sheet (2026-11-16, bag B v4; 2026-11-18 cells, not weight):
  each thing has a shape and keeps the spot it was put in (bag_grid), dragged with a green / red
  landing preview, a bar of taken cells, the ground nearby on the same grid, the body with its
  wounds and the gear in hand. Pixel canvas + Galmuri (pixel_ui), not smooth shapes
- the area summary once the hero has left

Everything scales with the window (settings.UI_SCALE). Item icons are drawn here from simple
shapes so any new supply kind only needs an entry in supplies.KINDS.
"""

from math import pi, sin
import zombie_attacks
import pico2d

import bag_grid
import pixel_ui as px
import ui
from area import CREDIT, EXIT_NAME
from settings import DOT, EXPOSURE_ON, HEIGHT, HERO_HP, UI_SCALE, WIDTH
import weapons
import supplies as supply_rules
from supplies import KINDS, item_name, item_text

U = UI_SCALE
PANEL = (14, 16, 20)
EDGE = (70, 74, 80)
TEXT = (226, 222, 210)
DIM = (150, 150, 150)
MESSAGE_TIME = 4.0


def size(px):
    return round(px * U)


def panel(l, b, r, t, alpha=210):
    pico2d.draw_rectangle(l, b, r, t, *PANEL, alpha, filled=True)
    pico2d.draw_rectangle(l, b, r, t, *EDGE)


def draw_icon(kind, x, y, s):
    """A small picture of a supply centred at (x, y), s = half size in screen px."""
    _, body, band = KINDS[kind][:3]
    if kind == "can":                                       # tin can: body, rim, label
        pico2d.draw_rectangle(x - s * 0.6, y - s * 0.8, x + s * 0.6, y + s * 0.8, *body, filled=True)
        pico2d.draw_rectangle(x - s * 0.6, y - s * 0.25, x + s * 0.6, y + s * 0.35, *band, filled=True)
        pico2d.draw_rectangle(x - s * 0.6, y + s * 0.65, x + s * 0.6, y + s * 0.8, 200, 200, 205, filled=True)
    elif kind == "bandage":                                 # rolled bandage with a loose end
        pico2d.draw_rectangle(x - s * 0.7, y - s * 0.5, x + s * 0.4, y + s * 0.5, *body, filled=True)
        pico2d.draw_rectangle(x + s * 0.4, y - s * 0.5, x + s * 0.8, y - s * 0.2, *body, filled=True)
        pico2d.draw_rectangle(x - s * 0.7, y - s * 0.1, x + s * 0.4, y + s * 0.1, *band, filled=True)
    else:                                                   # pill bottle
        pico2d.draw_rectangle(x - s * 0.45, y - s * 0.8, x + s * 0.45, y + s * 0.5, *body, filled=True)
        pico2d.draw_rectangle(x - s * 0.5, y + s * 0.5, x + s * 0.5, y + s * 0.8, *band, filled=True)


def bag_items(game):
    """(kind, count) for every kind the hero carries, in the order supplies.KINDS lists them."""
    return [(kind, n) for kind, n in game.bag.items() if n and kind in KINDS and (EXPOSURE_ON or kind != "pill")]


NOTE_PAPER = (200, 192, 168)       # note.png's paper
FOLD_SHADE = (150, 142, 120)       # the paper turned over


# 2026-12-01 UI_DESIGN_SPEC 5-1: the body plate took the top left, so the goal note moved to the top right
NOTE_X = 634 - 172                 # canvas x of the open note's left edge


def note_rect(game):
    """The goal note on the pixel canvas (l, t, r, b): whole, or folded to a tab."""
    if game.note_folded:
        return 634 - px.width("목표", True) - 18, 7, 634, 7 + 15
    return NOTE_X, 7, NOTE_X + 172, 7 + 46


# ---- HUD 배치 (2026-12-01, UI_DESIGN_SPEC 5-1): 몸 틀 왼쪽 위, 총 틀 오른쪽 아래 ----
BODY_L, BODY_T = 6, 6              # canvas px (spec: margin 4 dots; the pixel canvas is 640 x 360)
BODY_W, BODY_H = 146, 32
GUN_R, GUN_B = 634, 354
SLOT_W, SLOT_GAP = 20, 2


# 벌판 모드: 맨 위 경험치 줄 아래에 큰 체력바 (2026-12-11 화면 채점)
XP_H = 13                          # canvas px: 경험치 줄 두께 (그중 안쪽 9) — 8은 너무 얇아 보였다
HORDE_BODY = (6, 12, 170, 40)      # l, t, r, b
LEVEL_RECT = (175, 12, 213, 40)    # 레벨 배지: 체력과 시계 사이
LEVEL_POP = 0.45                   # s: 레벨이 오르면 배지가 튄다


def body_rect(game):
    if getattr(game, "horde", False):
        return HORDE_BODY
    return BODY_L, BODY_T, BODY_L + BODY_W, BODY_T + BODY_H


def gun_rect(game):
    """The gun plate (l, t, r, b), bottom right: the part slots on top, the weapon row under them."""
    if getattr(game, "horde", False):
        return horde_gun_rect(game)
    w = {**game.hero.weapon, **getattr(game, "gun_show", {})}     # 그림만 바꾼 총은 이름·그림도
    img = px.image(f"../weapons/{w['sprite']}.png")
    gun = magazine_width(game) + 4 if "shot" in w else 0
    row = img.w * 2 + 10 + max(px.width(w["name"]) + gun, px.width("Q 바꾸기"))
    slots = 0
    grow = getattr(game, "growth", None)
    if grow is not None and "shot" in w:
        import growth
        if growth.GUN:
            slots = 4 * (SLOT_W + SLOT_GAP) + 8 + px.width(growth.AMMO[grow.kind][0])
    width = max(row, slots) + 12
    height = 36 + (16 if slots else 0)
    return GUN_R - width, GUN_B - height, GUN_R, GUN_B


def hud_rects(game):
    """The fighting HUD's boxes on the pixel canvas (checks: the share of the screen it covers)."""
    rects = [body_rect(game), gun_rect(game), note_rect(game)]
    items = bag_items(game)
    if items:
        n = len(items)
        left = 320 - (n * 26 + (n - 1) * 4) // 2
        rects.append((left, 313, left + n * 30, 351))
    return rects


def fold_mark(x, y, right):
    """The fold mark (2026-11-16, the user's sketch): a small filled triangle, no hatching ("빗금
    ㄴㄴ"), its point to the right on the folded tab (opens) and to the left on the open note
    (folds). 6 x 11 px at (x, y); each row one pixel longer than the last, so both slanted edges
    are clean 45-degree steps ("삼각형 똑바로": rows that grew by two left gaps in the edge)."""
    for j in range(11):
        reach = 5 - abs(j - 5)                                 # 0, 1, .. 5 (the point) .. 1, 0
        for i in range(reach + 1):
            edge = i == 0 or i == reach
            col = x + (i if right else 5 - i)
            px.rect(col, y + j, col, y + j, INK_C if edge else FOLD_SHADE)


# 총 다섯 가지의 그림 (22 x 10 점). m 밝은 쇠, d 어두운 쇠, w 나무, c 그 총의 색
GUN_ART = (
    ("......................",
     ".....mmmmmmmmmmm......",
     ".....mddddddddddcc....",
     ".....mmmmmmmmmmm......",
     "......wwwdd...........",
     "......www.d...........",
     ".....wwwdd............",
     ".....www..............",
     "......................",
     "......................"),
    ("...mmmmmmmmm..........",
     "...mddddddddcc........",
     "....wwdmmmm...........",
     "....ww.d..............",
     "...ww.....mmmmmmmmm...",
     "..........mddddddddcc.",
     "...........wwdmmmm....",
     "...........ww.d.......",
     "..........ww..........",
     "......................"),
    ("......................",
     "..........ccccccccccc.",
     "...mmmmmmmmmmmmmmmmmm.",
     "wwwmddddddddddddddddc.",
     "wwwmmmmmmwwwwwwwmmmmm.",
     "wwww..dd.wwwwwww......",
     "www...dd..............",
     "ww....................",
     "......................",
     "......................"),
    ("........dccccd........",
     "........ddddd.........",
     "....mmmmmmmmmmmm......",
     "mmmmmccccccccccccccccc",
     "mddmmmmmmmmmmmmmmm....",
     "md...dd..mmm..........",
     "mm...dd..mm...........",
     ".....d...mm...........",
     "......................",
     "......................"),
    ("......................",
     ".......mmmmmmmmmmmm...",
     "......mccccccccccccmm.",
     "wwwmmmmcdddddddddccdm.",
     "wwwddddcdddddddddccdm.",
     "wwwmmmmccccccccccccmm.",
     "ww...dd..dddd.mmm.....",
     ".....dd..dccd.........",
     ".........dddd.........",
     "......................"),
)
GUN_COLOUR = ((255, 176, 60), (255, 226, 60), (255, 112, 60), (110, 220, 255), (255, 110, 180))


def gun_icon(tier, x, y, k=2):
    """그 단계 총의 그림 (22k x 10k)."""
    px.sprite(GUN_ART[tier], x, y, {"m": (196, 200, 208), "d": (104, 108, 118), "w": (150, 100, 60),
                                    "c": GUN_COLOUR[tier]}, k)


def horde_gun_note(game):
    """총 칸 아래 작은 글: 장전 중이면 그것, 아니면 다음 총까지 남은 조건 (+ 바꿀 수 있는 탄)."""
    grow = game.growth
    if grow is None or grow.paused:                 # 카드 화면 뒤에는 "장전 중"을 안 보인다
        return ""
    if grow.reload is not None:
        return "장전 중"
    after = game.next_gun()
    note = "마지막 단계" if after is None else f"다음 무기 Lv {after[0]}  {after[1]}"
    if len(grow.kinds) > 1:
        import growth
        note += f" · E {growth.AMMO[grow.kind][0]}"
    return note


def horde_gun_rect(game):
    name = game.gun_show.get("name") or game.hero.weapon["name"]
    top = px.width(name) + magazine_width(game) + 10
    width = 54 + max(top, px.width(horde_gun_note(game)), 120) + 8
    return GUN_R - width, GUN_B - 36, GUN_R, GUN_B


def draw_horde_gun(game):
    """오른쪽 아래 무기칸: 총 그림 + 이름 + 탄 + 다음 총."""
    tier = game.juice.might
    l, t, r, b = horde_gun_rect(game)
    changed = tier > 0 and game.clock - getattr(game, "gun_changed_at", -9) < 1.2
    ui.panel(l, t, r, b, hot=changed and int(game.clock * 8) % 2 == 0)
    gun_icon(tier, l + 6, t + 8)
    name = game.gun_show.get("name") or game.hero.weapon["name"]
    px.text(l + 56, t + 5, name, GUN_COLOUR[tier])          # 보통 글꼴: 굵은 "총"은 "층"처럼 보인다
    draw_magazine(game, l + 62 + px.width(name), t + 8)
    px.text(l + 56, t + 20, horde_gun_note(game), (190, 182, 166))


def draw_hud(game):
    """The HUD of UI v2 on the pixel canvas (2026-11-16, "AI 티가 안 나게" -> v2, now in the game):
    the goal on a taped note, health and the statuses that ask for something, quick slots, the
    latest message. No boxes, no rounded chips; Galmuri with a 1 px outline."""
    hero = game.hero
    if getattr(game, "horde", False) and (hero.dead or game.left):
        return                                     # 결과 화면 뒤에는 HUD를 남기지 않는다
    if getattr(game, "horde", False) and getattr(game, "won_in", None) is not None:
        game.draw_horde_hud()                      # 구조 장면: 큰 알림만
        return
    # the screen edge goes red, dithered: while bleeding, and for a moment when hit (2026-11-16 C:
    # the old "긁힘! 체력 -12%" line is gone, the hit is felt instead)
    if getattr(game, "horde", False):                  # 벌판: 붉은 테두리는 "체력 절반 이하"라는 한 가지 뜻만
        edge = hero.hp <= (zombie_attacks.LOW if zombie_attacks.ON else 50)
    else:
        edge = game.condition.bleeding or game.hurt_flash > 0
    if edge and not hero.dead:
        px.blit("bleed_edge.png", 0, 0)
    # goal: a taped, torn note; a click folds it to a small tab and opens it again
    # (2026-11-16 "쪽지를 접고 펼 수 있게": open, it hid what was drawn over the hero in a corner)
    horde = getattr(game, "horde", False)
    if horde:
        game.draw_horde_hud()                      # 뱀서 모드: 남은 시간·처치 수 (쪽지·시각·배낭 칸 없음)
    elif game.note_folded:
        l, t, r, b = note_rect(game)
        ui.frame9(l, t, r, b, "note") if ui.frame_image("note") else px.rect(l, t, r, b, NOTE_PAPER)
        px.rect(l, b, r, b, FOLD_SHADE)                               # the fold's shadow
        px.text(l + 4, t + 1, "목표", INK_C, bold=True, outline=False)
        fold_mark(r - 10, t + 2, right=True)
    else:
        px.blit("note.png", NOTE_X, 7)
        defending = game.defense is not None
        goal = "기차가 올 때까지 버티기" if defending else f"{EXIT_NAME}로"
        nx = NOTE_X + 14
        px.text(nx, 15, goal, INK_C, bold=True, outline=False)
        px.rect(nx, 29, nx + px.width(goal, True), 29, BLOOD)             # a pen underline
        px.text(nx, 32, "군인·시민을 지키기" if defending else "F로 기차 기다리기", PENCIL, outline=False)
        fold_mark(NOTE_X + 156, 12, right=False)
    day = game.daylight                             # the hour, under the goal note
    if not horde:
        px.text(632, 54 if not game.note_folded else 26, f"{day.clock} {day.name}", anchor="r", colour= LIGHT if day.light > 0.5 else (150, 170, 220))
    if game.defense is not None:                   # the station: time left until the train
        left = max(0, int(game.defense + 0.99))
        people = sum(1 for s in game.people if s.alive)
        px.text(320, 10, f"기차 도착까지 {left}초", ORANGE if left > 10 else (236, 214, 150), bold=True, anchor="m", scale=2)
        px.text(320, 40, f"군인·시민 {people}/{len(game.people)}", LIGHT, anchor="m")
    if EXPOSURE_ON:
        px.text(180, 15, f"피폭 {game.exposure:.0f}%", LIGHT)
    draw_status(game)
    # quick slots: plain squares with a bevel like the wrecks' metal (bible: only filled ones, plates)
    items = [] if horde else bag_items(game)
    n = len(items) if BIBLE_HUD or horde else max(3, len(items))
    left = 320 - (n * 26 + (n - 1) * 4) // 2
    for i in range(n):
        l, t = left + i * 30, 326
        if BIBLE_HUD:
            metal_plate(l, t, l + 25, t + 25)
        else:
            if i < len(items):
                px.rect(l, t, l + 25, t + 25, (20, 22, 26))
            px.frame(l, t, l + 25, t + 25, (64, 66, 70))
            px.rect(l + 1, t + 1, l + 24, t + 1, (84, 86, 90))
        if i < len(items):
            kind, count = items[i]
            px.blit(f"bag/icon_{kind}.png", l + 5, t + 4)
            px.text(l + 24, t + 13, str(count), LIGHT, anchor="r")
            key = supply_rules.QUICK_KEYS.get(kind)
            if key:
                px.text(l + 1, t - 13, key, GREY_C)
    if not horde:
        px.text(left + n * 30 + 2, 336, "Tab", GREY_C)
    if not (horde and game.growth is not None and game.growth.paused):
        draw_cursor_ammo(game)
    # the latest message, a hard outline, gone after a while
    age = game.clock - game.message_at
    quiet = False
    if game.message and not horde and not quiet and (age < MESSAGE_TIME or game.left):      # 벌판은 알림 띠(ticker.py)
        if BIBLE_HUD:                                   # on a small plate (ART_BIBLE 6)
            half = px.width(game.message, True) // 2 + 8
            metal_plate(320 - half, 281, 320 + half, 300)
            px.text(320, 286, game.message, PAPER, bold=True, anchor="m")
        else:
            px.text(320, 286, game.message, (236, 214, 150), bold=True, anchor="m")


# 체력바 손맛 (2026-11-28 "ㅇㅇ"; 11-29 "출혈까지 합쳐서 같이 흰색으로 되니까 별로임"): the red bar
# drops to the new health at once. Each loss leaves its own white piece (game.hp_ghosts):
# - a blow (more than HP_BLOW_STEP of the bar in one frame): the whole lost part, held HP_TRAIL_HOLD s,
#   then draining at HP_TRAIL_DRAIN of the bar per s; the bar shakes
# - bleeding (a little every frame): nothing until a tick of the bar runs out, then that tick alone
#   shows white for HP_BLEED_GHOST s - on its own, whatever a blow's piece is doing
HP_TRAIL_HOLD, HP_TRAIL_DRAIN = 0.5, 0.5
HP_BLOW_STEP = 0.01          # share of the bar lost in one frame that counts as a blow (bleeding: ~0.0003)
HP_BLEED_GHOST = 0.35        # s a tick lost to bleeding stays white
HP_TICKS = 16                # ticks on the health bar (tick_bar)
HP_SHAKE_TIME, HP_SHAKE_PX, HP_SHAKE_HZ = 0.2, 1, 30
HP_TRAIL_C, HP_TRAIL_TOP = (236, 232, 222), (255, 252, 244)


def _ticks_left(share):
    return sum(1 for i in range(HP_TICKS) if share >= (i + 1) / HP_TICKS - 0.5 / HP_TICKS)


def health_shares(game):
    """(shown, trail): the red share (the real health, at once) and the top of the white (the
    highest piece left, for the old plain bar). Keeps game.hp_ghosts: [lo, hi, born, kind] pieces
    of the bar just lost, kind "blow" or "bleed" (see HP_* above). Real time (game.clock)."""
    share = max(0.0, min(1.0, game.hero.hp / HERO_HP))
    was = getattr(game, "hud_share", share)
    last = getattr(game, "hud_clock", game.clock)
    dt = max(0.0, game.clock - last)
    ghosts = getattr(game, "hp_ghosts", None)
    if ghosts is None:
        ghosts = game.hp_ghosts = []
    if share < was - 1e-9:
        if was - share > HP_BLOW_STEP:                   # a blow: one piece, the bar shakes
            ghosts.append([share, was, game.clock, "blow"])
            game.hud_hit_at = game.clock
        else:                                            # bleeding: only when a tick runs out
            for i in range(_ticks_left(share), _ticks_left(was)):
                edge = (i + 1) / HP_TICKS - 0.5 / HP_TICKS
                ghosts.append([edge - 1e-6, edge, game.clock, "bleed"])
    keep = []
    for g in ghosts:
        age = game.clock - g[2]
        if g[3] == "blow":
            if age >= HP_TRAIL_HOLD:
                g[1] -= HP_TRAIL_DRAIN * dt              # drains down to where the blow left the bar
            g[0] = max(g[0], share) if share > g[0] else g[0]   # healed back over part of it
            if g[1] > g[0]:
                keep.append(g)
        elif age < HP_BLEED_GHOST and g[1] > share:
            keep.append(g)
    game.hp_ghosts = keep
    trail = max([share] + [g[1] for g in keep])
    game.hud_health, game.hud_trail, game.hud_share, game.hud_clock = share, trail, share, game.clock
    return share, trail


def health_shake(game):
    """Canvas px the health bar is pushed sideways just now (a loss shakes it)."""
    t = game.clock - getattr(game, "hud_hit_at", -9)
    if not 0 <= t < HP_SHAKE_TIME:
        return 0
    return HP_SHAKE_PX if int(t * HP_SHAKE_HZ) % 2 == 0 else -HP_SHAKE_PX


# ART_BIBLE.md (2026-11-25) UI pieces: things the hero carries - a dark blue-grey metal plate with a
# rusty edge and rivets, bars cut into ticks, paper-coloured figures. F4 "HUD 아트 바이블" compares.
BIBLE_HUD = True
PLATE, PLATE_EDGE, PLATE_LIT, RIVET = (38, 45, 53), (82, 92, 102), (110, 119, 128), (140, 148, 155)
PAPER, BIBLE_RED, BIBLE_RED_DARK, BIBLE_AMBER = (230, 224, 210), (184, 57, 44), (142, 42, 34), (217, 130, 43)


def metal_plate(l, t, r, b):
    """A riveted plate: dark fill, a 1 px rusty edge, a lit top line, a rivet in each corner."""
    if ui.UNIFIED:
        ui.panel(l, t, r, b)
        return
    px.rect(l, t, r, b, PLATE)
    px.frame(l, t, r, b, PLATE_EDGE)
    px.rect(l + 1, t + 1, r - 1, t + 1, PLATE_LIT)
    for cx, cy in ((l + 2, t + 2), (r - 3, t + 2), (l + 2, b - 3), (r - 3, b - 3)):
        px.rect(cx, cy, cx + 1, cy + 1, RIVET)


def tick_bar(l, t, ticks, shown, trail, colour=BIBLE_RED, width=4, gap=1, height=6, ghosts=None):
    """A bar of separate ticks (ART_BIBLE 6): full ticks in colour, the just-lost part white, the rest
    dark. ghosts: [lo, hi, ...] pieces (health_shares) - a tick is white when one covers it; without
    them everything up to `trail` is."""
    for i in range(ticks):
        x = l + i * (width + gap)
        edge = (i + 1) / ticks
        at = edge - 0.5 / ticks
        lost = (any(g[0] < at <= g[1] for g in ghosts) if ghosts is not None else trail >= at)
        if shown >= at:
            fill, top = colour, (220, 96, 76)
        elif lost:
            fill, top = HP_TRAIL_C, HP_TRAIL_TOP
        else:
            fill, top = (26, 32, 38), (26, 32, 38)
        px.rect(x, t, x + width - 1, t + height - 1, fill)
        px.rect(x, t, x + width - 1, t, top)


AMMO_TICKS = 30          # magazine ticks on the weapon plate; a bigger magazine shows the number only
TICK_W, TICK_GAP, TICK_H = 2, 1, 6
ROUND_LIT, ROUND_SPENT = (217, 160, 70), (52, 58, 66)
RING_R, RING_X, RING_Y = 6, 12, 10         # canvas px: the reload ring's radius and offset from the cursor
RING_FLASH = 0.15                          # s of a white flash when the ring fills (손맛 ⑤, 2026-11-28 + "철컥")
RING_FLASH_C = (255, 255, 255)


def magazine(game):
    """(rounds, magazine size): the magazine size from growth (확장 탄창), else the rounds themselves."""
    rounds = max(0, game.ammo)
    grow = getattr(game, "growth", None)
    return rounds, (grow.mag() if grow is not None else rounds)


def magazine_width(game):
    rounds, size = magazine(game)
    w = px.width(str(rounds), True) + 4
    return w + min(size, AMMO_TICKS) * (TICK_W + TICK_GAP)       # 큰 탄창도 같은 길이의 막대


def draw_magazine(game, x, y):
    """On the weapon plate (2026-11-28 "커서 옆 숫자가 조준 방해"): a magazine strip - one tick per
    round, lit while loaded, dark once spent - then the count (ART_BIBLE: a thing the hero carries)."""
    rounds, size = magazine(game)
    if size <= AMMO_TICKS:
        for i in range(size):
            l = x + i * (TICK_W + TICK_GAP)
            px.rect(l, y, l + TICK_W - 1, y + TICK_H - 1, ROUND_LIT if i < rounds else ROUND_SPENT)
        x += size * (TICK_W + TICK_GAP) + 3
    else:                                                 # 큰 탄창(진화한 총): 같은 길이의 막대가 비율만큼 찬다
        whole = AMMO_TICKS * (TICK_W + TICK_GAP) - TICK_GAP
        px.rect(x, y, x + whole - 1, y + TICK_H - 1, ROUND_SPENT)
        lit = round(whole * rounds / size) if size else 0
        if lit > 0:
            px.rect(x, y, x + lit - 1, y + TICK_H - 1, ROUND_LIT)
        x += AMMO_TICKS * (TICK_W + TICK_GAP) + 3
    px.text(x, y - 3, str(rounds), BIBLE_RED if rounds <= 0 else PAPER, bold=True)


def reload_share(game):
    """0..1 of the reload done, or None when there is no ring (rounds left / not a gun)."""
    if game.ammo > 0:
        return None
    grow = getattr(game, "growth", None)
    if grow is None or grow.reload is None:
        return 0.0                                      # empty, the reload not begun: the empty ring
    whole = getattr(grow, "reload_whole", None) or grow.reload_time()
    return max(0.0, min(1.0, 1 - grow.reload / whole)) if whole > 0 else 1.0


def draw_ring(cx, cy, share, colour=BIBLE_RED):
    """A red ring at (cx, cy): the 1 px rim always, the inside filling clockwise from the top by share."""
    import math
    for dy in range(-RING_R, RING_R + 1):
        for dx in range(-RING_R, RING_R + 1):
            d = math.hypot(dx, dy)
            if d > RING_R + 0.5:
                continue
            if d > RING_R - 1.5:                         # a 2 px rim (reads over the street)
                px.rect(cx + dx, cy + dy, cx + dx, cy + dy, colour)
            elif share > 0:
                turn = (math.atan2(dx, -dy) / (2 * math.pi)) % 1.0     # 0 at the top, clockwise
                if turn < share:
                    px.rect(cx + dx, cy + dy, cx + dx, cy + dy, colour)


def draw_cursor_ammo(game):
    """No count by the cursor any more (it covered the aim). Only when the magazine is empty: a red
    ring by the cursor that fills over the reload time and is gone once loaded, with a short flash."""
    hero = game.hero
    share = reload_share(game)
    was = getattr(game, "ring_share", None)
    if was is not None and share is None:               # the ring just filled: flash it
        game.ring_flash = game.clock
    game.ring_share = share
    if not BIBLE_HUD or "shot" not in hero.weapon or game.aim[0] is None or hero.dead or game.bag_open:
        return
    cx, cy = round(game.aim[0] / px.K) + RING_X, round(game.aim[1] / px.K) + RING_Y
    if share is not None:
        draw_ring(cx, cy, share)
    elif game.clock - getattr(game, "ring_flash", -9) < RING_FLASH:
        draw_ring(cx, cy, 1.0, RING_FLASH_C)


def draw_body_status(game):
    """카드 화면 뒤에는 체력만."""
    shown, _ = health_shares(game)
    draw_horde_health(game, 0, shown)


def draw_status(game):
    """Bottom left: health (number + a square pixel bar with the pale trail) and only the statuses
    that ask for something - bleeding (bandage), slowed - plus sneaking. Wounds are in the bag."""
    hero, cond = game.hero, game.condition
    if getattr(game, "horde", False) and game.growth is not None and game.growth.paused:
        return draw_body_status(game)                   # 카드 화면 뒤: 총 칸(탄 0·장전)은 숨긴다
    if getattr(game, "horde", False):
        draw_horde_gun(game)
        return draw_body_and_states(game, hero, cond)
    w = {**hero.weapon, **getattr(game, "gun_show", {})}  # the weapon in hand: the gun plate, bottom right
    img = px.image(f"../weapons/{w['sprite']}.png")
    gl, gt, gr, gb = gun_rect(game)
    kick = 1 if game.clock - getattr(game, "shot_at", -9) < 0.08 and not getattr(game, "horde", False) else 0   # 쏠 때 틀이 1도트 뒤로 (벌판은 안 흔든다)
    gl, gr = gl + kick, gr + kick
    if BIBLE_HUD:                                       # the weapon on its own plate (ART_BIBLE 6)
        ui.frame9(gl, gt, gr, gb, "gun")
    wx, y = gl + 6, gb - 34
    px.blit(f"../weapons/{w['sprite']}.png", wx, y + 6, 2)
    px.text(wx + img.w * 2 + 4, y + 2, w["name"], LIGHT)
    if "shot" in w and BIBLE_HUD:                       # the rounds on the plate (not by the cursor)
        draw_magazine(game, wx + img.w * 2 + 8 + px.width(w["name"]), y + 5)
    if "shot" in w and not BIBLE_HUD:                   # a gun: its rounds (bible: by the cursor instead)
        px.text(wx + img.w * 2 + 8 + px.width(w["name"]), y + 2, f"{game.ammo}발", BLOOD if game.ammo <= 0 else ORANGE, bold=True)
    px.text(wx + img.w * 2 + 4, y + 16, "Q 바꾸기", GREY_C)
    draw_body_and_states(game, hero, cond)


def draw_body_and_states(game, hero, cond):
    """왼쪽의 체력 틀과 그 아래 상태 줄."""
    pct = max(0, round(hero.hp / HERO_HP * 100))
    shown, trail = health_shares(game)
    bl, bt, br, bb = body_rect(game)
    jolt = round(health_shake(game) / 2)                # 맞으면 몸 틀이 1~2도트 덜컹
    x, y = bl + 6 + jolt, bt + 4
    if getattr(game, "horde", False):
        draw_horde_health(game, jolt, shown)
    elif BIBLE_HUD:                                     # ART_BIBLE 6: a metal plate, a ticked bar
        ui.frame9(bl + jolt, bt, br + jolt, bb, "hud")
        px.text(x, y, f"{pct}", PAPER if pct > 50 else BIBLE_AMBER if pct > 25 else BIBLE_RED, bold=True, scale=2)
        tick_bar(x + px.width(f"{pct}", True) * 2 + 6 + health_shake(game), y + 8, HP_TICKS, shown, trail,
                 ghosts=game.hp_ghosts)
    else:
        px.text(x, y, f"{pct}", LIGHT if pct > 50 else ORANGE if pct > 25 else BLOOD, bold=True, scale=2)
        bx, by, bw = x + px.width(f"{pct}", True) * 2 + 6, y + 11, 96          # the bar right after the number
        px.rect(bx - 1, by - 1, bx + bw, by + 5, (8, 8, 10))
        if trail > 0:
            px.rect(bx, by, bx + max(0, int(bw * trail) - 1), by + 4, (150, 120, 112))
        if shown > 0.005:
            px.rect(bx, by, bx + max(0, int(bw * shown) - 1), by + 4, BLOOD)
            px.rect(bx, by, bx + max(0, int(bw * shown) - 1), by, (210, 80, 64))    # 1 px highlight
    ix, sy = bl + 2, bb + 4                     # the status line under the body plate
    shown_states = []
    if cond.bleeding:
        shown_states.append(("drop", "출혈", (226, 120, 100)))
    if hero.slowed > 0.05:
        shown_states.append(("snail", "느림", (150, 170, 200)))
    if hero.sneaking:
        shown_states.append((None, "은신", (150, 190, 160)))
    for icon, label, colour in shown_states:
        if icon and not getattr(game, "horde", False):
            px.blit(f"bag/icon_{icon}.png", ix, sy - 2)
            ix += 16
        px.text(ix, sy, label, colour)
        ix += px.width(label) + 8


HEART = ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")
SKULL = ("0111110", "1111111", "1001001", "1111111", "0110110", "0101010")


def pixel_icon(rows, x, y, colour, k=1):
    """작은 그림 글자: 1인 칸만 k배로 찍는다."""
    px.sprite(tuple(rows), x, y, {"1": tuple(colour[:3])}, k)


BIG_HEART = ("01110001110", "11111011111", "11111111111", "11111111111", "01111111110",
             "00111111100", "00011111000", "00001110000", "00000100000")
POP_TIME = 0.55              # s: 잃은 하트 조각이 튀는 시간


def heart(x, y, halves, colour, empty=(70, 40, 38)):
    """도트 하트 (2배). halves: 0 빈 칸, 1 반, 2 가득."""
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        pixel_icon(BIG_HEART, x + dx, y + dy, (22, 10, 10), 2)
    pixel_icon(BIG_HEART, x, y, empty, 2)
    if halves:
        rows = BIG_HEART if halves >= 2 else tuple(row[:6] + "00000" for row in BIG_HEART)
        pixel_icon(rows, x, y, colour, 2)
        px.rect(x + 4, y + 2, x + 7, y + 3, (255, 188, 174))


def draw_hearts(game, jolt):
    """왼쪽 위 하트 6칸. 잃은 하트는 튀어 오르며 희게 번쩍이고, 1칸 남으면 두근거린다."""
    l, t, r, b = body_rect(game)
    l, r = l + jolt, r + jolt
    have = zombie_attacks.halves_of(game.hero.hp)
    low = have <= 2 and not game.hero.dead
    ui.panel(l, t, r, b, hot=low and int(game.clock * 6) % 2 == 0)
    pops = [(i, game.clock - at) for i, at in getattr(game, "heart_pops", ()) if 0 <= game.clock - at < POP_TIME]
    for n in range(zombie_attacks.HEARTS_MAX):
        x, y = l + 6 + n * 26, t + 6
        fill = max(0, min(2, have - n * 2))
        hit = [age for i, age in pops if i // 2 == n]
        colour = (232, 56, 50)
        if hit and min(hit) < 0.3:
            y -= round(5 * sin(min(hit) / 0.3 * pi))
            if min(hit) < 0.1:
                colour = (255, 255, 255)
        elif low and fill and (game.clock * 2.4) % 1 < 0.25:
            y -= 2
            colour = (255, 110, 90)
        heart(x, y, fill, colour)
    for i, age in pops:                                  # 떨어져 나간 반쪽
        f = age / POP_TIME
        x = l + 6 + i // 2 * 26 + (12 if i % 2 else 0) + round((8 if i % 2 else -8) * f)
        y = t + 8 + round(-16 * f + 44 * f * f)
        px.rect(x, y, x + 7, y + 7, (255, 90, 70, round(255 * (1 - f))))


def draw_horde_health(game, jolt, shown):
    """왼쪽 위 큰 체력바: 하트 + 막대 + 가운데 숫자. 잃은 만큼은 잠깐 흰 조각으로 남는다."""
    if zombie_attacks.ON:
        return draw_hearts(game, jolt)
    l, t, r, b = body_rect(game)
    l, r = l + jolt, r + jolt
    hp = max(0, round(game.hero.hp))
    low = shown <= 0.25 and not game.hero.dead
    ui.panel(l, t, r, b, hot=low and int(game.clock * 6) % 2 == 0)
    pixel_icon(HEART, l + 6, t + 8, (232, 72, 58) if not low else (255, 120, 90), 2)
    bl, bt, br, bb = l + 25, t + 5, r - 6, b - 5
    w = br - bl + 1
    px.rect(bl - 1, bt - 1, br + 1, bb + 1, ui.UNI_OUT)
    px.rect(bl, bt, br, bb, (58, 30, 24))
    for lo, hi, *_ in game.hp_ghosts:
        a, z = bl + round(w * lo), bl + round(w * hi) - 1
        if z >= a:
            px.rect(a, bt, min(br, z), bb, HP_TRAIL_C)
    fill = round(w * shown)
    if fill > 0:
        colour = (190, 52, 40) if shown > 0.5 else (214, 112, 32) if shown > 0.25 else (214, 44, 32)
        px.rect(bl, bt, bl + fill - 1, bb, colour)
        px.rect(bl, bt, bl + fill - 1, bt + 2, tuple(min(255, c + 36) for c in colour))
    px.text((bl + br) // 2, bt + 3, f"{hp} / {round(HERO_HP)}", (255, 250, 238), bold=True, anchor="m")


def draw_xp(game, grow):
    """맨 위를 가로지르는 경험치 줄 + 레벨 배지. 레벨이 오르면 배지가 커지며 번쩍한다."""
    if game.hero.dead or game.left or getattr(game, "won_in", None) is not None:
        return
    import growth
    share = max(0.0, min(1.0, grow.xp / grow.need()))
    px.rect(0, 0, 639, XP_H, ui.UNI_OUT)
    px.rect(0, 0, 639, XP_H - 2, (40, 32, 26))
    if share > 0:
        right = round(639 * share)
        full = share >= 0.9 and int(grow.clock * 6) % 2 == 0
        px.rect(0, 0, right, XP_H - 2, growth.GREEN_LIGHT if full else growth.GREEN)
        px.rect(0, 0, right, 1, growth.GREEN_LIGHT)
        px.rect(max(0, right - 1), 0, right, XP_H - 2, (255, 255, 255))     # 차오르는 끝
    for x in range(64, 640, 64):                                          # 눈금
        px.rect(x, 0, x, XP_H - 2, (18, 12, 8, 150))
    px.rect(0, XP_H - 1, 639, XP_H - 1, ui.UNI_EDGE)
    px.rect(0, 0, 4 + px.width("경험치"), XP_H - 2, (20, 14, 10, 235))                          # 라벨 바탕: 차오른 색 위에서도 읽히게
    px.text(2, 0, "경험치", (255, 252, 238), anchor="l", outline=False)
    level = grow.level + 1
    if level != getattr(game, "hud_level", level) and level > 1:
        game.hud_level_at = game.clock
    game.hud_level = level
    age = game.clock - getattr(game, "hud_level_at", -9)
    pop = round(3 * max(0.0, 1 - age / LEVEL_POP)) if age >= 0 else 0
    l, t, r, b = LEVEL_RECT
    mid = (l + r) // 2
    ui.panel(l - pop, t - min(pop, 2), r + pop, b + pop, hot=True)
    px.text(mid, t + 2, "레벨", (236, 228, 206), anchor="m")
    px.text(mid, t + 14, str(level), (255, 255, 255) if pop else ui.HOT, bold=True, anchor="m")


def draw_stamina(game):
    """Breath (stamina.py) as a thin pixel bar under the hero's feet, only while it is not full:
    what to watch is where the fight is, not in a corner (2026-11-16 "기력을 넣자")."""
    from stamina import MAX
    from settings import STAMINA_ON
    if not STAMINA_ON:
        draw_roll_dots(game)
        return
    hero, st = game.hero, game.hero.stamina
    if hero.dead or (st.value >= MAX - 0.5 and st.tired_flash <= 0):
        return
    k = game.zoom * DOT                               # screen px per world unit
    sx = (hero.x - game.cam[0]) * k / px.K
    sy = (HEIGHT - (hero.y - game.cam[1]) * k) / px.K + 4
    l, t, w = round(sx) - 11, round(sy), 22
    colour = BLOOD if st.tired_flash > 0 else ORANGE if st.winded else ROAD
    px.rect(l - 1, t - 1, l + w, t + 2, BLOOD if st.tired_flash > 0 else INK_C)   # out of breath: red edge
    px.rect(l, t, l + w - 1, t + 1, (40, 40, 38))
    filled = round(w * st.value / MAX)
    if filled:
        px.rect(l, t, l + filled - 1, t + 1, colour)


def draw_roll_dots(game):
    """Rolls stored (stamina.Charges, 2026-11-21) as small dots under the hero's feet, only while one
    is used or coming back. Juice: a dot that comes back pops bigger and brighter for a moment; Space
    with none left flashes the dots red; the one coming back fills from the left."""
    import stamina
    hero, ch = game.hero, game.hero.rolls
    if hero.dead or (ch.full and ch.pop <= 0 and ch.empty <= 0):
        return
    k = game.zoom * DOT
    sx = (hero.x - game.cam[0]) * k / px.K
    sy = (HEIGHT - (hero.y - game.cam[1]) * k) / px.K + 4
    n, w, gap = int(round(stamina.ROLL_CHARGES)), 4, 3
    left = round(sx) - (n * w + (n - 1) * gap) // 2
    t = round(sy)
    for i in range(n):
        l = left + i * (w + gap)
        edge = BLOOD if ch.empty > 0 else INK_C
        if i == ch.left - 1 and ch.pop > 0:            # just came back: bigger, brighter
            px.rect(l - 2, t - 2, l + w + 1, t + 3, edge)
            px.rect(l - 1, t - 1, l + w, t + 2, LIGHT)
            continue
        px.rect(l - 1, t - 1, l + w, t + 2, edge)
        px.rect(l, t, l + w - 1, t + 1, (40, 40, 38))
        if i < ch.left:
            px.rect(l, t, l + w - 1, t + 1, ROAD)
        elif i == ch.left and ch.coming > 0:           # the one coming back fills from the left
            fill = int(w * ch.coming)
            if fill:
                px.rect(l, t, l + fill - 1, t + 1, GREY_C)


# ---- Tab: the bag laid out on a ground sheet (2026-11-16, bag B v4, "이대로 구현") --------------
# Drawn on the 640x360 pixel canvas (pixel_ui) like docs/planning/ui_redesign/v4_bag_b_grid.png;
# the fixed art is exported by tools/ui/build_bag_art.py. Where things lie: bag_grid.
CELL = 34                                 # canvas px of one 0.1 cell
SHEET_GRID = (212, 96)                    # top-left of the sheet's grid
SHEET_MARGIN = 12
NEAR_ORIGIN = (SHEET_GRID[0] + bag_grid.BAG_GRID[0] * CELL + SHEET_MARGIN + 26, SHEET_GRID[1])
LIGHT, INK_C, GREY_C = (222, 216, 198), (34, 30, 28), (122, 122, 118)
ROAD, BLOOD, ORANGE = (196, 170, 92), (168, 34, 30), (214, 128, 52)
PENCIL = (78, 74, 70)
FOOT_BAG, FOOT_BAG_CHOSEN, FOOT_BAG_EDGE = (74, 80, 58), (108, 114, 86), (50, 54, 38)
FOOT_NEAR, FOOT_NEAR_CHOSEN, FOOT_NEAR_EDGE = (40, 42, 46), (62, 64, 68), (70, 72, 76)
# where blows leave marks on the body outline (canvas px from its top-left), in order
WOUND_SPOTS = [(26, 30), (3, 28), (37, 38), (14, 70), (36, 46), (10, 80), (20, 8)]


def nearby_items(game):
    from supplies import PICK_RANGE
    return [s for s in game.supplies if not s.taken
            and (s.x - game.hero.x) ** 2 + (s.y - game.hero.y) ** 2 <= (PICK_RANGE * 2.5) ** 2]


def bag_layout(game):
    """{"bag": placed, "near": placed, "near_left": count} - placed as bag_grid.pack gives."""
    near, left = bag_grid.pack([(s.kind, s) for s in nearby_items(game)], bag_grid.NEAR_GRID)
    return {"bag": bag_grid.placed(game), "near": near, "near_left": len(left)}


def grid_origin(side):
    return SHEET_GRID if side == "bag" else NEAR_ORIGIN


def cell_at(cx, cy):
    """(side, col, row) under a canvas point, or None."""
    for side, (cols, rows) in (("bag", bag_grid.BAG_GRID), ("near", bag_grid.NEAR_GRID)):
        gx, gy = grid_origin(side)
        if cx < gx or cy < gy:
            continue
        col, row = int((cx - gx) // CELL), int((cy - gy) // CELL)
        if col < cols and row < rows:
            return side, col, row
    return None


def chosen(game, layout=None):
    layout = layout or bag_layout(game)
    return bag_grid.at(layout[game.bag_side], *game.bag_cell)


def fits(game, kind):
    return bag_grid.room_for(game, kind)


def corners(l, t, r, b, colour):
    """The chosen cell: four square corner marks, not a rounded highlight or a side stripe."""
    for (cx, cy, sx, sy) in ((l, t, 1, 1), (r, t, -1, 1), (l, b, 1, -1), (r, b, -1, -1)):
        px.rect(min(cx, cx + 5 * sx), cy, max(cx, cx + 5 * sx), cy, colour)
        px.rect(cx, min(cy, cy + 5 * sy), cx, max(cy, cy + 5 * sy), colour)


def draw_things(game, side, placed, pick):
    gx, gy = grid_origin(side)
    fill, fill_chosen, edge = ((FOOT_BAG, FOOT_BAG_CHOSEN, FOOT_BAG_EDGE) if side == "bag"
                               else (FOOT_NEAR, FOOT_NEAR_CHOSEN, FOOT_NEAR_EDGE))
    for p in placed:
        kind, ref, c, r, w, h = p
        if game.bag_drag is not None and game.bag_drag[1] == p:
            continue                                                  # it is in the hand
        l, t = gx + c * CELL, gy + r * CELL
        rr, bb = l + w * CELL, t + h * CELL
        px.rect(l + 2, t + 2, rr - 2, bb - 2, fill_chosen if p == pick else fill)
        px.frame(l + 2, t + 2, rr - 2, bb - 2, edge)
        draw_item(kind, l, t, w, h, turned=side == "bag" and ref[3])
        count = ref[4] if side == "bag" else 1
        if count > 1:                                                   # a stack: how many
            px.text(rr - 4, bb - 15, f"{count}", LIGHT, bold=True, anchor="r")
        if p == pick:
            heavy = side == "near" and not fits(game, kind)          # it would not fit: red corners
            corners(l, t, rr, bb, BLOOD if heavy else ROAD)
    if pick is None and game.bag_side == side:                         # an empty cell is chosen
        c, r = game.bag_cell
        corners(gx + c * CELL, gy + r * CELL, gx + (c + 1) * CELL, gy + (r + 1) * CELL, GREY_C)


def item_picture(kind, turned=False):
    """The picture of a bag item: a weapon's sprite (turned upright when it lies turned), or the
    supply's big icon."""
    wkey = weapons.key_of(kind)
    if wkey:
        sprite = weapons.WEAPONS[wkey]["sprite"]
        return f"../weapons/{sprite}{'_r' if turned else ''}.png", 2
    return f"bag/big_{kind}.png", 1


def draw_item(kind, l, t, w, h, turned=False):
    """A bag item's picture in the middle of its w x h cells at (l, t)."""
    name, scale = item_picture(kind, turned)
    img = px.image(name)
    px.blit(name, l + (w * CELL - img.w * scale) // 2, t + (h * CELL - img.h * scale) // 2, scale)


# The hand slot in the body column (a weapon dropped here is taken in hand) and the "정리" button.
HAND_RECT = (14, 180, 150, 214)
TIDY_RECT = (0, 0, 0, 0)                 # set where the bag is drawn (draw_inventory)


def draw_ghost(game):
    """While a thing is carried over the bag's sheet: where it would land - its cells green when it
    fits there, red when it does not (2026-11-18 "커서로 정리할 수 있게")."""
    target = game.bag_target
    if game.bag_drag is None or target is None:
        return
    kind = game.bag_drag[1][0]
    c, r, turned, ok, into = target
    w, h = bag_grid.shape(kind, turned)
    gx, gy = SHEET_GRID
    l, t = gx + c * CELL, gy + r * CELL
    colour = (96, 168, 92) if ok else BLOOD
    for i in range(w):
        for j in range(h):
            cl, ct = l + i * CELL, t + j * CELL
            if c + i < bag_grid.BAG_GRID[0] and r + j < bag_grid.BAG_GRID[1]:
                px.frame(cl + 3, ct + 3, cl + CELL - 3, ct + CELL - 3, colour)
    corners(l, t, l + w * CELL, t + h * CELL, colour)


def draw_body_column(game):
    l, t = 22, 42
    hp = max(0, round(100 * game.hero.hp / HERO_HP))
    px.text(l, t, "몸", LIGHT, bold=True)
    px.text(l + 112, t, f"{hp}%", BLOOD if hp < 60 else LIGHT, bold=True, anchor="r")
    bx, by = l + 10, t + 26
    px.blit("bag/body.png", bx, by)
    cond = game.condition
    for sx, sy in WOUND_SPOTS[:cond.blows]:
        colour = BLOOD if cond.bleeding else (92, 40, 40)
        px.rect(bx + sx - 2, by + sy - 2, bx + sx + 2, by + sy + 2, colour)
    if cond.bleeding:
        px.text(l + 62, t + 40, "출혈", LIGHT)
        px.text(l + 62, t + 54, "피가 난다", BLOOD)
    elif cond.dressed:
        px.text(l + 62, t + 40, "붕대", LIGHT)
        px.text(l + 62, t + 54, "감았다", GREY_C)
    else:
        px.text(l + 62, t + 40, "다친 곳 없음", GREY_C)
    # the hand slot: a weapon dragged here from the bag is taken in hand (2026-11-18 bag step 2)
    hl, ht, hr, hb = HAND_RECT
    carrying = game.bag_drag is not None and game.bag_drag[0] == "bag" and weapons.key_of(game.bag_drag[1][0])
    over = carrying and hl <= game.bag_mouse[0] <= hr and ht <= game.bag_mouse[1] <= hb
    px.frame(hl, ht, hr, hb, (96, 168, 92) if over else ROAD if carrying else (70, 72, 76))
    px.text(l, t + 146, "손", GREY_C)
    held = game.hero.weapon                                   # the weapon in hand (Q: the next one)
    img = px.image(f"../weapons/{held['sprite']}.png")
    px.blit(f"../weapons/{held['sprite']}.png", l + 18, t + 150 - img.h)
    px.text(l + 40, t + 146, held["name"], LIGHT)
    px.text(l + 40, t + 160, "끌어다 놓기 · Q", GREY_C)


def draw_room_bar(x, y, used, total):
    """One segment a cell: how much of the sheet is taken (orange when nearly full)."""
    colour = ORANGE if used > total - 3 else ROAD
    for i in range(total):
        sx = x + i * 9
        px.rect(sx, y, sx + 7, y + 5, INK_C)
        px.rect(sx + 1, y + 1, sx + 6, y + 4, colour if i < used else (40, 40, 38))


def draw_inventory(game):
    """The bag laid out on a ground sheet, the ground beside it, the body, the keys."""
    layout = bag_layout(game)
    pick = bag_grid.at(layout[game.bag_side], *game.bag_cell)
    px.blit("bag/dither.png", 0, 0)
    draw_body_column(game)
    gx, gy = SHEET_GRID
    sl, st = gx - SHEET_MARGIN, gy - SHEET_MARGIN
    sr = gx + bag_grid.BAG_GRID[0] * CELL + SHEET_MARGIN
    sb = gy + bag_grid.BAG_GRID[1] * CELL + SHEET_MARGIN
    used, total = bag_grid.used_cells(game), bag_grid.BAG_GRID[0] * bag_grid.BAG_GRID[1]
    px.blit("bag/icon_backpack.png", sl, st - 30)
    px.text(sl + 20, st - 27, "배낭", LIGHT, bold=True)
    px.text(sr, st - 27, f"{used} / {total}칸", LIGHT, anchor="r")
    global TIDY_RECT                                                    # the "정리" button
    bw = px.width("정리") + 12
    TIDY_RECT = (sr - px.width(f"{used} / {total}칸") - bw - 10, st - 30, sr - px.width(f"{used} / {total}칸") - 10, st - 13)
    tl, tt, tr, tb = TIDY_RECT
    hover = tl <= game.bag_mouse[0] <= tr and tt <= game.bag_mouse[1] <= tb
    px.rect(tl, tt, tr, tb, (64, 66, 58) if hover else (44, 46, 42))
    px.frame(tl, tt, tr, tb, ROAD if hover else GREY_C)
    px.text((tl + tr) // 2, tt + 2, "정리", LIGHT, anchor="m")
    px.blit("bag/sheet.png", sl, st)
    draw_things(game, "bag", layout["bag"], pick if game.bag_side == "bag" else None)
    draw_ghost(game)
    draw_room_bar(sl + 8, sb + 6, used, total)
    nx, ny = NEAR_ORIGIN
    px.text(nx, ny - 39, "근처", LIGHT, bold=True)
    px.text(nx, ny - 23, "< 바닥 >", GREY_C)
    px.blit("bag/ground.png", nx - 4, ny - 4)
    draw_things(game, "near", layout["near"], pick if game.bag_side == "near" else None)
    if not layout["near"]:
        px.text(nx + bag_grid.NEAR_GRID[0] * CELL // 2, ny + CELL - 6, "주울 것 없음", GREY_C, anchor="m")
    if layout["near_left"]:
        px.text(nx, ny + bag_grid.NEAR_GRID[1] * CELL + 8, f"그 밖에 {layout['near_left']}개", GREY_C)
    # what just happened in the bag, the chosen thing and the keys
    y = px.CH - 56
    if game.message and game.message != game.bag_note_from:
        px.text(150, y - 20, game.message, (236, 214, 150))
    if pick is not None:
        kind = pick[0]
        name = item_name(kind)
        px.text(150, y, name, ROAD, bold=True)
        px.text(150 + px.width(name, True) + 8, y, item_text(kind), LIGHT)
        px.text(px.CW - 22, y, f"{pick[4]}×{pick[5]}칸", GREY_C, anchor="r")
    else:
        px.text(150, y, "빈 칸", GREY_C)
    use_word = "줍기" if game.bag_side == "near" else "들기" if pick and weapons.key_of(pick[0]) else "쓰기"
    rows = ((("Enter", use_word), ("X", "내려놓기"),
             ("F", "같은 것 줍기"), ("Shift+F", "모두 줍기")),
            (("끌어 놓기", "옮기기·합치기"), ("두 번 클릭", "쓰기"), ("R", "돌리기"), ("T", "정리"), ("Tab", "닫기")))
    for row, keys in enumerate(rows):
        kx = 150
        for key, label in keys:
            kx = px.key_cap(kx, y + 16 + row * 16, key, label, LIGHT, INK_C, LIGHT)
    if game.bag_drag is not None:                                      # carried by the mouse
        kind = game.bag_drag[1][0]
        turned = game.bag_turned
        w, h = bag_grid.shape(kind, turned)
        gc, gr = game.bag_grab
        mx, my = game.bag_mouse
        draw_item(kind, round(mx) - gc * CELL - CELL // 2, round(my) - gr * CELL - CELL // 2, w, h, turned)
    else:
        draw_tooltip(game, layout)


def draw_tooltip(game, layout):
    """The thing under the mouse: its name, what it does, and how many (2026-11-18 bag step 2)."""
    spot = cell_at(*game.bag_mouse)
    if spot is None:
        return
    thing = bag_grid.at(layout[spot[0]], *spot[1:])
    if thing is None:
        return
    kind = thing[0]
    count = thing[1][4] if spot[0] == "bag" else 1
    name = item_name(kind) + (f" ×{count}" if count > 1 else "")
    line = item_text(kind)
    w = max(px.width(name, True), px.width(line)) + 14
    mx, my = round(game.bag_mouse[0]) + 12, round(game.bag_mouse[1]) + 14
    mx, my = min(mx, px.CW - w - 4), min(my, px.CH - 40)
    px.rect(mx, my, mx + w, my + 34, (24, 24, 26))
    px.frame(mx, my, mx + w, my + 34, ROAD)
    px.text(mx + 7, my + 3, name, ROAD, bold=True)
    px.text(mx + 7, my + 18, line, LIGHT)


def draw_death(game):
    """Zomboid's "this is how you died", short (the area still restarts at once, DESIGN_LOCK)."""
    w, hgt = size(360), size(120)
    l, b = WIDTH / 2 - w / 2, HEIGHT / 2 - hgt / 2
    panel(l, b, l + w, b + hgt, 235)
    secs = int(game.death_time)
    lines = [("이렇게 쓰러졌다", (220, 90, 80), 17),
             (game.death_cause or "피폭체에게 당했다", TEXT, 14),
             (f"버틴 시간 {secs // 60}분 {secs % 60:02d}초 · 쓰러뜨린 피폭체 {game.kills}", DIM, 12)]
    for i, (line, colour, px) in enumerate(lines):
        ui.text_center(WIDTH / 2, b + hgt - size(28) - i * size(32), line, colour, size(px))


def draw_summary(game):
    w, h = size(400), size(170)
    l, b = WIDTH / 2 - w / 2, HEIGHT / 2 - h / 2
    panel(l, b, l + w, b + h, 235)
    carried = " · ".join(f"{KINDS[k][0]} {n}" for k, n in bag_items(game)) or "없음"
    people = sum(1 for s in game.people if s.alive)
    lines = [(f"기차를 탔다 · 함께 탄 사람 {people}/{len(game.people)}", (236, 214, 150), 17),
             (f"챙긴 물자: {carried}", TEXT, 14),
             (f"쓰러뜨린 피폭체 {game.kills}" + (f" · 피폭 {game.exposure:.0f}%" if EXPOSURE_ON else ""), TEXT, 14),
             ("다음 구역은 아직 · R 다시", DIM, 13)]
    for i, (line, colour, px) in enumerate(lines):
        ui.text_center(WIDTH / 2, b + h - size(34) - i * size(36), line, colour, size(px))
    if CREDIT:                                      # a real-map area: the map data's licence asks for it
        ui.text_center(WIDTH / 2, b - size(16), CREDIT, DIM, size(11))
