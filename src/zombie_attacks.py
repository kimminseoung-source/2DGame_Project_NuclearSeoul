"""벌판 모드의 좀비 공격과 하트 체력 (2026-12-12 사용자 "좀비랑 가까이 붙어도 안 때림, 더 빠르게 공격해야",
"체력을 100이 아니라 하트 같은 걸로", "좀비들의 공격 방식 개선").

몸이 닿아 있으면 깎이던 것(contact)을 보이는 공격으로 바꿨다: 닿는 거리에 오면 바로 예고(팔 들기·붉은 몸·"!")
-> 타격 -> 잠깐 쉬고 다시. 예고 중에 벗어나거나 구르면 빗나간다.
    할퀴기  보통 좀비
    물기    감염견: 짧게 뛰어올라 문다
    내려찍기 덩치·보스: 바닥의 붉은 원이 다 차면 찍는다
돌진·자폭은 specials.py, 침은 spitter.py 가 하고 피해만 여기(hurt_hero)로 모인다.

체력은 hero.hp(0~100) 그대로 두고 반 칸 = HALF 단위로만 움직인다 (다른 코드의 비율 계산이 그대로 맞는다).
ON = False (horde.HEARTS) 면 같은 공격에 예전 숫자 체력."""
from math import cos, hypot, pi, sin

import pico2d

import fast_rects
from settings import DOT

U = 1 / DOT

ON = True                 # 하트 체력 (horde.activate 가 horde.HEARTS 로 맞춘다)
HEARTS_MAX = 6
HALF = 100.0 / (HEARTS_MAX * 2)      # 반 칸의 체력
LOW = 2 * HALF + 0.1      # 이하면(1칸) 붉은 테두리·심장 소리
SAFE = 0.9                # s: 맞은 뒤 무적 + 깜빡임

# style, wind(예고 s), cool(타격 뒤 다음 예고까지 s), halves(반 칸 수), near(예고를 시작하는 거리), r(내려찍기 원)
CLAW = {"style": "claw", "wind": 0.35, "cool": 0.7, "halves": 2}
SMALL = {**CLAW, "halves": 1}
ATTACKS = {
    "walker": CLAW, "runner": {**CLAW, "wind": 0.3, "halves": 1}, "splitter": CLAW, "armored": CLAW,
    "charger": CLAW, "crawler": SMALL, "imp": SMALL, "spawnling": SMALL,
    "dog": {"style": "leap", "wind": 0.3, "cool": 0.7, "halves": 1, "near": 78},
    "brute": {"style": "slam", "wind": 0.7, "cool": 1.8, "halves": 4, "near": 52, "r": 42},
    "boss": {"style": "slam", "wind": 0.7, "cool": 1.3, "halves": 4, "near": 100, "r": 80},
}                          # bomber 는 할퀴지 않는다: 터지는 것이 공격
CAUSE = {"claw": "좀비에게 할퀴였다", "leap": "감염견에게 물렸다", "slam": "내려찍기에 깔렸다"}
CREEP = 0.15              # 할퀴기를 예고하면서 다가오는 속도 (걸음의 몫)
SWIPE_REACH = 7           # world px: 예고를 시작한 거리보다 이만큼 멀어도 맞는다
AFTER = 0.22              # s: 휘두른 뒤 멈춰 있는 시간
LEAP_TIME, LEAP_HIT, LEAP_MORE = 0.16, 22, 26     # 뛰는 시간, 무는 거리, 노린 곳보다 더 가는 거리
SWIPE_LIFE = 0.2
LATE_FROM, LATE_FULL, LATE_QUICK = 420.0, 600.0, 0.18    # 7분~10분: 공격 사이 쉬는 시간이 최대 18% 줄어든다
WARN_GAP = 0.16          # s: 여럿이 한꺼번에 예고해도 경고음은 이 간격으로


def text(halves):
    """반 칸 수 -> "하트 1칸", "하트 반 칸"."""
    if halves == 1:
        return "하트 반 칸"
    return f"하트 {halves // 2}칸" + (" 반" if halves % 2 else "")


def halves_of(hp):
    return max(0, int(round(hp / HALF)))


def reset(game):
    game.blink = 0.0            # 맞은 뒤 깜빡이는 남은 시간
    game.armor_bank = 0.0       # 방탄: 막아 낸 몫이 반 칸이 되면 반 칸을 막는다
    game.regen_bank = 0.0
    game.swipes = []            # 할퀸 자국 [x, y, age, 맞았나, 방향]
    game.heart_pops = []        # 방금 잃은 하트 [몇 번째 반 칸, 때]
    game.warn_at = -9.0
    game.hits_taken = []        # 점검용 (때, 반 칸, 까닭)


def update(game, dt):
    game.blink = max(0.0, game.blink - dt)
    for s in game.swipes:
        s[2] += dt
    game.swipes = [s for s in game.swipes if s[2] < SWIPE_LIFE]


def hurt_hero(game, halves, source, cause, lethal=True):
    """주인공이 맞는 모든 길. source 는 x, y 가 있는 것. 맞았으면 True."""
    hero = game.hero
    if hero.dead or hero.invulnerable or game.dev.god or game.won_in is not None:
        return False
    share = min(0.8, game.arsenal.armor_share(game))
    hero.hurt = game.blink = SAFE
    before = hero.hp
    if ON:
        game.armor_bank += halves * share
        blocked = min(halves, int(game.armor_bank))
        game.armor_bank -= blocked
        halves -= blocked
        if halves <= 0:                              # 방탄이 다 막았다
            game.juice.rings.append([hero.x, hero.y + 20, 0.0, 40, (150, 200, 255), 0.25])
            game.sounds.play("slash_hit", 0.5)
            return False
        had = halves_of(hero.hp)
        left = max(0 if lethal else 1, had - halves)
        hero.hp = left * HALF
        game.heart_pops = [p for p in game.heart_pops if game.clock - p[1] < 0.6]
        game.heart_pops += [[i, game.clock] for i in range(left, had)]
    else:
        hero.hp = max(0.0 if lethal else 1.0, hero.hp - halves * HALF * (1 - share))
    game.hits_taken.append((game.clock, halves, cause))
    if hero.hp >= before:
        return False
    game.hurt_flash = 0.25
    game.sounds.play("hurt", 1.0 if halves >= 3 else 0.85)
    game.hero_struck(source.x, source.y)
    game.hero_hit_fx(source)                         # 아주 약한 흔들림 (V 로 끈다)
    if hero.hp <= 0.01:
        hero.hp = 0.0
        hero.dead = 0.001
        game.deaths += 1
        game.death_cause, game.death_time = cause, game.clock
    return True


def reach_of(z, spec):
    """예고를 시작하는 거리 (큰 놈은 몸만큼 멀리서)."""
    bulk = getattr(z, "bulk", 1.0)
    if spec["style"] == "claw":
        return 22 + 9 * bulk
    return spec["near"] * (max(1.0, bulk) if z.kind != "boss" else 1.0)


def step(z, dt, hero, game):
    """좀비 한 마리의 공격. 공격 중이라 이번 프레임에 걷지 않으면 True."""
    z.atk_cool = max(0.0, getattr(z, "atk_cool", 0.0) - dt)
    atk = getattr(z, "atk", None)
    if atk is not None and (not z.alive or z.state == "stagger"):      # 크게 밀려나면 끊긴다
        z.atk = atk = None
    if atk is None:
        spec = ATTACKS.get(getattr(z, "kind", ""))
        if (spec is None or z.state != "chase" or z.atk_cool > 0 or hero.dead or hero is not game.hero
                or getattr(z, "phase", None) is not None or game.won_in is not None):
            return False
        dx, dy = hero.x - z.x, hero.y - z.y
        d = hypot(dx, dy)
        near = reach_of(z, spec)
        if d > near:
            return False
        ux, uy = (dx / d, dy / d) if d > 0.1 else (1.0, 0.0)
        atk = z.atk = {"spec": spec, "phase": "wind", "t": spec["wind"], "near": near, "to": (hero.x, hero.y),
                       "u": (ux, uy)}
        z.state, z.timer, z.windup = "windup", spec["wind"], spec["wind"]
        z.facing = 1 if dx > 0 else -1
        z.heading = 0.0 if dx > 0 else pi
        if spec["style"] == "slam":                  # 찍을 자리는 지금 정해진다: 원 밖으로 나가면 산다
            far = min(d, near * 0.7)
            atk["to"] = (z.x + ux * far, z.y + uy * far)
            atk["r"] = spec["r"] * (1.15 if getattr(z, "elite", False) else 1.0)
        elif spec["style"] == "leap":
            atk["to"] = (hero.x + ux * LEAP_MORE, hero.y + uy * LEAP_MORE)
        if game.clock - game.warn_at >= WARN_GAP or spec["style"] == "slam":
            game.warn_at = game.clock
            game.sounds.play("warn", 0.8 if spec["style"] == "slam" else 0.45, at=(z.x, z.y))
        return True

    z.time += dt
    z.flash = max(0.0, getattr(z, "flash", 0.0) - dt)
    spec, style = atk["spec"], atk["spec"]["style"]
    atk["t"] -= dt
    z.timer = max(0.0, atk["t"])
    if atk["phase"] == "wind":
        z.state = "windup"
        if style == "claw" and hypot(hero.x - z.x, hero.y - z.y) > 20:
            z.walk_to(hero.x, hero.y, dt * CREEP)
            z.state = "windup"
        if atk["t"] > 0:
            return True
        if style == "leap":
            atk["phase"], atk["t"] = "leap", LEAP_TIME
            atk["from"], atk["bit"] = (z.x, z.y), False
            z.state, z.timer = "strike", LEAP_TIME
            return True
        z.state = "strike"
        if style == "claw":
            dx, dy = hero.x - z.x, hero.y - z.y
            d = hypot(dx, dy)
            hit = d <= atk["near"] + SWIPE_REACH and hurt_hero(game, spec["halves"], z, CAUSE[style])
            at = (hero.x, hero.y) if hit else (z.x + atk["u"][0] * 24, z.y + atk["u"][1] * 18)
            game.swipes.append([at[0], at[1] + 24, 0.0, hit, z.facing])
            game.sounds.play("slash_hit", 0.7 if hit else 0.25, at=(z.x, z.y))
        else:
            slam(game, z, atk, spec)
        atk["phase"], atk["t"] = "after", AFTER
        return True
    if atk["phase"] == "leap":
        f = 1 - max(0.0, atk["t"]) / LEAP_TIME
        (x0, y0), (x1, y1) = atk["from"], atk["to"]
        z.x, z.y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        z.state = "strike"
        if not atk["bit"] and hypot(hero.x - z.x, hero.y - z.y) <= LEAP_HIT:
            atk["bit"] = True
            if hurt_hero(game, spec["halves"], z, CAUSE[style]):
                game.swipes.append([hero.x, hero.y + 22, 0.0, True, z.facing])
                game.sounds.play("slash_hit", 0.7, at=(z.x, z.y))
        if atk["t"] <= 0:
            atk["phase"], atk["t"] = "after", AFTER
        return True
    z.state = "recover"
    if atk["t"] <= 0:
        z.atk, z.state = None, "chase"
        late = max(0.0, min(1.0, (game.clock - LATE_FROM) / (LATE_FULL - LATE_FROM)))      # 7분 뒤부터 조금씩 더 자주
        z.atk_cool = max(0.0, spec["cool"] * (1 - LATE_QUICK * late) - AFTER)
    return True


def slam(game, z, atk, spec):
    hero = game.hero
    x, y = atk["to"]
    r = atk["r"]
    if hypot(hero.x - x, (hero.y - y) / 0.6) <= r:      # 원(납작한 타원) 안
        hurt_hero(game, spec["halves"], z, CAUSE["slam"])
    game.juice.rings.append([x, y, 0.0, r, (255, 190, 120), 0.3])
    game.juice.burst(x, y + 4, 18, ((150, 128, 100), (200, 176, 140), (255, 120, 70)), 190, 1.4)
    game.sounds.play("boom", 0.3, at=(x, y))


# ---- 그리기 ----
def oval(x, y, r, colour, alpha, squash=0.6):
    """바닥의 납작한 원 (가로줄로 채운다)."""
    if r < 2:
        return
    ry = r * squash
    n = max(6, int(ry / 2.5))
    h = ry * 2 / n
    boxes = []
    for i in range(n):
        t = -ry + (i + 0.5) * h
        w = r * max(0.0, 1 - (t / ry) ** 2) ** 0.5
        boxes.append((x - w, y + t - h / 2, x + w, y + t + h / 2 - 0.01))
    fast_rects.fill(boxes, *colour, alpha)


def edge(x, y, r, colour, size, squash=0.6):
    n = max(20, int(r * 0.9))
    d = size * U
    points = [(x + cos(i / n * 2 * pi) * r, y + sin(i / n * 2 * pi) * r * squash) for i in range(n)]
    fast_rects.fill([(a - d, b - d, a + d, b + d) for a, b in points], *colour, 240)


def dots(x0, y0, x1, y1, colour, alpha):
    length = hypot(x1 - x0, y1 - y0)
    n = int(length / 9)
    boxes = []
    for i in range(1, n):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        boxes.append((x - 2, y - 1.3, x + 2, y + 1.3))
    if boxes:
        fast_rects.fill(boxes, *colour, alpha)


def draw_ground(game, cx, cy):
    """바닥의 예고: 내려찍기 원, 뛰어들 길, 침이 날아올 길 (좀비보다 먼저)."""
    for z in game.zombies:
        if not z.alive:
            continue
        atk = getattr(z, "atk", None)
        if atk is not None and atk["phase"] == "wind":
            done = 1 - max(0.0, atk["t"]) / atk["spec"]["wind"]
            style = atk["spec"]["style"]
            if style == "slam":
                x, y = atk["to"][0] - cx, atk["to"][1] - cy
                r = atk["r"]
                oval(x, y, r, (255, 40, 24), 55)
                oval(x, y, r * done, (255, 60, 30), 100)          # 다 차면 찍는다
                edge(x, y, r, (30, 6, 4), 2.2)
                edge(x, y, r, (255, 90, 60) if int(done * 10) % 2 else (255, 190, 120), 1.2)
            elif style == "leap":
                tx, ty = atk["to"][0] - cx, atk["to"][1] - cy
                dots(z.x - cx, z.y - cy, tx, ty, (255, 80, 50), 210)
                oval(tx, ty, 10, (255, 60, 30), 120)
            else:
                oval(z.x - cx, z.y - cy, 10 + 12 * done, (255, 40, 24), 100)
        elif getattr(z, "ranged", False) and z.state == "windup":
            tx, ty = z.aim[0] - cx, z.aim[1] - cy
            dots(z.x - cx, z.y - cy, tx, ty, (150, 255, 80), 200)
            oval(tx, ty, 18, (150, 255, 80), 70)
            edge(tx, ty, 18, (180, 255, 100), 1.0)


def mark(x, y, hot, big, a=255):
    """머리 위의 "!": 검은 테두리 + 노랑, 곧 때릴 때는 빨강."""
    k = (1.5 if big else 1.0) * U
    colour = (255, 64, 40) if hot else (255, 222, 60)
    parts = ((-1.5, 5.0, 1.5, 14.0), (-1.5, 0.0, 1.5, 3.0))
    for l, b, r, t in parts:
        pico2d.draw_rectangle(x + (l - 1.2) * k, y + (b - 1.2) * k, x + (r + 1.2) * k, y + (t + 1.2) * k,
                              24, 6, 4, a, filled=True)
    for l, b, r, t in parts:
        pico2d.draw_rectangle(x + l * k, y + b * k, x + r * k, y + t * k, *colour, a, filled=True)


def draw(game, cx, cy):
    """머리 위 "!"와 할퀸 자국 (좀비보다 나중에)."""
    for z in game.zombies:
        atk = getattr(z, "atk", None)
        if atk is None or not z.alive or atk["phase"] != "wind":
            continue
        x, y = z.x - cx, z.y - cy
        if not (-30 < x < game.view_w + 30 and -80 < y < game.view_h + 30):
            continue
        wind = atk["spec"]["wind"]
        done = 1 - max(0.0, atk["t"]) / wind
        top = (36 if z.kind in ("crawler", "spawnling", "dog") else 56) * getattr(z, "scale", 1.0)
        pop = 3 * max(0.0, 1 - done * 5)                 # 튀어나왔다가 제자리
        near = hypot(z.x - game.hero.x, z.y - game.hero.y) < 90
        mark(x, y + top + pop, done > 0.6, atk["spec"]["style"] == "slam", 130 if near else 255)
    for sx, sy, age, hit, facing in game.swipes:
        f = age / SWIPE_LIFE
        x, y = sx - cx, sy - cy
        alpha = round((255 if hit else 130) * (1 - f * f))
        grow = min(1.0, f * 2.5)                          # 위에서 아래로 긋는다
        dark, light = [], []
        for lane in (-1, 0, 1):
            for i in range(int(18 * grow)):
                t = i / 17 - 0.5
                px_ = x + facing * (t * 28) + lane * 12
                py_ = y - t * 36 + sin((t + 0.5) * pi) * 4
                w = 0.4 + 1.5 * sin((t + 0.5) * pi)
                dark.append((px_ - w - U, py_ - w - U, px_ + w + U, py_ + w + U))
                light.append((px_ - w, py_ - w, px_ + w, py_ + w))
        if dark:
            fast_rects.fill(dark, 170, 10, 6, alpha)
            fast_rects.fill(light, 255, 246 if hit else 200, 236 if hit else 190, alpha)
