"""벌판 모드의 레벨업 화면: 큰 카드 세 장, 희귀도 색, 아이콘, 지금 단계 → 다음 단계, 진화 안내.
(2026-12-10 사용자 "업글하는 걸 UI를 더 좋게". growth.Growth 의 card_rects·draw_cards 를 갈아 끼운다.)"""
import zombie_attacks
import random
from math import cos, pi, sin

import growth
import hud
import pixel_ui as px
import ui

W, H, GAP, TOP = 150, 176, 14, 96

# (이름, 테두리 색, 카드 바탕)
GRADES = {"common": ("일반", (190, 156, 112), ui.UNI_FILL),
          "rare":   ("희귀", (84, 170, 245), (30, 34, 40)),
          "epic":   ("영웅", (190, 112, 240), (42, 27, 38)),
          "evo":    ("진화", (255, 200, 60), (58, 40, 16))}
EPIC = {"split", "grenade", "turret", "flash", "crit", "headboom", "drone", "mine", "bolt"}
RARE = {"power", "frost", "regen", "burst", "ap", "hollow", "deadeye", "giant", "blast", "armor"}
PAPER, DIM, GOLD = (238, 232, 218), (170, 160, 146), (255, 208, 70)
WEIGHT = {"common": 1.0, "rare": 0.8, "epic": 0.65, "evo": 1.0}    # 뽑힐 무게
AUX = ("drone", "mine", "bolt", "turret")     # 보조 무기: 초반에 하나는 보이게
REROLLS = 2                                   # 한 판에 다시 뽑기 횟수
SKIP_HEAL = 16.7                              # 건너뛰면 차는 체력 (하트 1칸)
BUTTONS = {"reroll": (146, 300, 306, 318), "skip": (334, 300, 494, 318)}


def deal(grow, avoid=()):
    """카드 세 장: 완성된 진화는 반드시, 나머지는 무게를 두고 뽑되 방금 본 카드는 덜 나온다."""
    open_ = grow.open_cards()
    hand = [k for k in open_ if "needs" in growth.CARDS[k]][:1]
    last = set(getattr(grow, "last_hand", ()))

    def weight(k):
        w = WEIGHT[grade(k)]
        if k == "medkit":
            w *= 0.35
        if k in last:
            w *= 0.3
        if k in avoid:
            w *= 0.05
        if grow.taken.get(k, 0):
            w *= 1.25                          # 키우던 것은 조금 더 자주
        return w

    rest = sorted((k for k in open_ if k not in hand), key=lambda k: random.random() ** (1 / weight(k)), reverse=True)
    hand += rest[:3 - len(hand)]
    if grow.level <= 3 and hand and not any(grow.taken.get(k) for k in AUX) and not set(hand) & set(AUX):
        spare = [k for k in AUX if k in rest]
        if spare:
            hand[-1] = random.choice(spare)
    grow.last_hand = tuple(hand)
    return hand


def rerolls(grow):
    return getattr(grow, "rerolls", REROLLS)


def reroll(grow, game):
    if not grow.choice or grow.freeze > 0 or rerolls(grow) <= 0:
        return False
    grow.rerolls = rerolls(grow) - 1
    grow.choice = deal(grow, avoid=tuple(grow.choice))
    grow.cards_at, grow.placed = grow.clock, 0
    game.sounds.play("grab", 0.8)
    return True


def skip(grow, game):
    if not grow.choice or grow.freeze > 0:
        return False
    got = game.heal(SKIP_HEAL)
    grow.choice = None
    game.message = f"건너뜀: {got}"
    game.sounds.play("pickup", 0.8)
    return True


def button_at(sx, sy):
    cx, cy = px.to_canvas(sx, sy)
    return next((k for k, (l, t, r, b) in BUTTONS.items() if l <= cx <= r and t <= cy <= b), None)


def draw_buttons(grow, game):
    over = button_at(*game.aim) if game.aim[0] is not None else None
    for key, label in (("reroll", f"R  다시 뽑기 ({rerolls(grow)})"), ("skip", "X  건너뛰기 (" + ("하트 1칸" if zombie_attacks.ON else f"체력 +{SKIP_HEAL:.0f}") + ")")):
        l, t, r, b = BUTTONS[key]
        off = key == "reroll" and rerolls(grow) <= 0
        hot = over == key and not off
        k = 2 if hot else 0                         # 올리면 살짝 커진다
        ui.panel(l - k, t - k, r + k, b + k, hot=hot)
        px.text((l + r) // 2, t + 3, label, DIM if off else ui.HOT if hot else PAPER, bold=hot, anchor="m")
    if over != getattr(grow, "over_button", None):
        grow.over_button = over
        if over:
            game.sounds.play("grab", 0.25)


def grade(key):
    card = growth.CARDS[key]
    if "needs" in card:
        return "evo"
    if key in EPIC or "ammo" in card:
        return "epic"
    return "rare" if key in RARE else "common"


def card_rects(grow):
    n = len(grow.choice or ())
    left = 320 - (n * W + (n - 1) * GAP) // 2
    return [(left + i * (W + GAP), TOP, left + i * (W + GAP) + W - 1, TOP + H - 1) for i in range(n)]


def part_at(grow, i):
    l, t, r, b = card_rects(grow)[i]
    return (l + r) // 2 - 24, t + 22


def level_line(grow, key):
    """(지금 단계, 가장 높은 단계). 단계가 없는 카드는 None."""
    card = growth.CARDS[key]
    if "ammo" in card or "needs" in card or card.get("max", 99) > 9:
        return None
    if card.get("stat"):
        return grow.taken.get(key, 0), card["max"]
    has = grow.taken.get(key, 0) if grow.slots.get(card.get("slot")) == key else 0
    return has, growth.TUNE_MAX + 1


def hint(grow, key):
    """이 카드가 어떤 진화의 재료인지."""
    for evo, card in list(growth.CARDS.items()):
        need = card.get("needs", {})
        if key in need and not grow.taken.get(evo, 0):
            other, n = next((k, v) for k, v in need.items() if k != key)
            return f"진화 재료: {card['name']}", f"+ {growth.CARDS[other]['name']} {min(n, grow.taken.get(other, 0))}/{n}"
    return None


def draw(grow, game):
    age = grow.clock - grow.cards_at if grow.cards_at is not None else 9.0
    px.rect(0, 0, 639, 359, (8, 10, 18, min(185, round(900 * age))))
    if not grow.choice:
        px.text(320, 140, "다 골랐다: 하트 1칸 회복 (클릭)", PAPER, anchor="m")
        return
    # 뒤에서 도는 빛줄기
    for i in range(14):
        a = i / 14 * 2 * pi + grow.clock * 0.35
        for k in range(3, 22):
            d = k * 11
            x, y = round(320 + cos(a) * d), round(60 + sin(a) * d * 0.6)
            if 0 <= x <= 636 and 0 <= y <= 356:
                px.rect(x, y, x + 2, y + 2, (120, 220, 255, max(0, 70 - k * 3)))
    pop = 3 if age < 0.12 else 2
    px.text(320, 42 - (pop - 2) * 6, f"레벨 {grow.level + 1}!", GOLD, bold=True, anchor="m", scale=pop)
    px.text(320, 72, "하나 고르세요", PAPER, anchor="m")
    if game.aim[0] is not None:
        grow.hover = grow.card_at(*game.aim)
    if grow.hover != getattr(grow, "heard_hover", None):     # 카드에 올리면 작은 소리
        grow.heard_hover = grow.hover
        if grow.hover is not None and age >= growth.BENCH_INTRO:
            game.sounds.play("grab", 0.25)
    grow.drawn_text = []
    rects = card_rects(grow)
    grow.bench_rect = None
    for i, ((l, t, r, b), key) in enumerate(zip(rects, grow.choice)):
        p = grow.card_turn(i)
        if p <= 0:
            continue
        hot = i == grow.hover and age >= growth.BENCH_INTRO
        name, edge, fill = GRADES[grade(key)]
        dy = round((1 - p) * 70) - (7 if hot else 0)
        t, b = t + dy, b + dy
        mid = (l + r) // 2
        glow = hot or grade(key) == "evo"
        if glow:                                   # 둘레의 빛
            pulse = 0.7 + 0.3 * sin(grow.clock * 7)
            for k in range(1, 5):
                px.frame(l - k, t - k, r + k, b + k, (*edge, round(150 * pulse / k)))
        px.rect(l - 1, t - 1, r + 1, b + 1, ui.UNI_OUT)
        px.rect(l, t, r, b, fill)
        px.rect(l, t, r, t + 15, edge)
        px.text(mid, t + 2, name, (20, 16, 14), bold=True, anchor="m", outline=False)
        px.frame(l, t, r, b, edge)
        px.frame(l + 1, t + 1, r - 1, b - 1, edge if hot else (*edge, 110))
        ix, iy = mid - 24, t + 22 - (2 if hot else 0)
        px.rect(ix - 3, iy - 3, ix + 50, iy + 50, (12, 12, 16))
        px.frame(ix - 3, iy - 3, ix + 50, iy + 50, (*edge, 150))
        if not growth.icon(key, 24, ix, iy, 2):
            px.text(mid, iy + 12, growth.CARDS[key]["name"][:2], edge, bold=True, anchor="m", scale=2)
        if age < growth.BENCH_INTRO + 0.35 and p >= 1:      # 놓일 때 반짝
            x = l + round((age * 520 + i * 20) % W)
            px.rect(x, t + 16, min(r - 1, x + 5), b - 1, (255, 255, 255, 38))
        y = t + 78
        for line in growth.wrap(growth.CARDS[key]["name"], W - 14, True):
            px.text(mid, y, line, edge if hot else PAPER, bold=True, anchor="m")
            y += 14
        steps = level_line(grow, key)
        if steps is not None:                      # 단계 칸: 가진 것은 채우고 이번 것은 깜빡
            have, most = steps
            x0 = mid - (most * 12 - 3) // 2
            for k in range(most):
                on = k < have
                new = k == have and int(grow.clock * 4) % 2 == 0
                px.rect(x0 + k * 12, y + 2, x0 + k * 12 + 8, y + 7,
                        edge if on else GOLD if new else (70, 68, 66))
            y += 13
        y += 3
        effect, down = (growth.CARDS[key]["text"][0].split(" / ") + [""])[:2]
        if steps is not None and not growth.CARDS[key].get("stat") and steps[0]:
            effect, down = "효과 절반만큼 더", ""
        for text, colour in ((effect, PAPER), (down, growth.DOWN_C)):
            for line in growth.wrap(text, W - 14) if text else ():
                px.text(mid, y, line, colour, anchor="m")
                grow.drawn_text.append(((mid - px.width(line) // 2, y, mid + px.width(line) // 2, y + 12,
                                         (l, t, r, b), line)))
                y += 13
        tip = hint(grow, key)
        if tip is not None:
            px.rect(l + 4, b - 32, r - 4, b - 4, (14, 12, 10, 200))
            px.text(mid, b - 30, tip[0], GOLD, anchor="m")
            px.text(mid, b - 17, tip[1], DIM, anchor="m")
        px.text(mid, b + 6, f"[{i + 1}]", GOLD if hot else DIM, bold=hot, anchor="m")
    draw_buttons(grow, game)


_plain_bar = growth.Growth.draw_bar


def _draw_bar(grow, game):
    """벌판 모드의 경험치 줄·레벨은 HUD(hud.draw_xp)가 그린다."""
    if getattr(game, "horde", False):
        hud.draw_xp(game, grow)
    else:
        _plain_bar(grow, game)


growth.Growth.draw_bar = _draw_bar
