"""좀비 공격 + 하트 체력 점검 (2026-12-12 "붙어도 안 때림", "하트 같은 걸로").
    .venv\Scripts\python.exe tools/checks/run_hidden.py tools/checks/check_zombie_attacks.py
"""
from pathlib import Path

# check_horde 의 준비 부분(창·게임·frames)을 그대로 쓴다
_here = Path(__file__).resolve().parent
_setup = (_here / "check_horde.py").read_text(encoding="utf-8").split('frames(5)\nsave("title")')[0]
exec(compile(_setup, str(_here / "check_horde.py"), "exec"))
import zombie_attacks as za

app.state = "play"
g.growth.need = lambda: 10 ** 9
g.spawner.update = lambda *a: None
g.specials.schedule = lambda game: None
g.field.push_out = lambda *a, **k: None
g.field.in_puddle = lambda *a: False
g.auto_fire = lambda: None                      # 총은 안 쏜다
g.events.update = lambda *a: None
g.missions.update = lambda *a: None


def shot(name):
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    from pico2d import pico2d as p2
    pico2d.clear_canvas()
    app.draw()
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, s.contents.pixels, s.contents.pitch)
    sdlimage.IMG_SavePNG(s, str(SHOTS / f"atk_{name}.png").encode("utf-8"))
    sdl2.SDL_FreeSurface(s)


def step(n=1):
    for _ in range(n):
        app.update(1 / 60, keys)
        pico2d.clear_canvas()
        app.draw()


def fresh():
    g.zombies = []
    g.projectiles.clear()
    g.hero.hp, g.hero.hurt, g.hero.dead = 100.0, 0.0, 0
    g.hitstop = 0.0
    step(30)
    za.reset(g)


def put(kind, dx, dy=0):
    z = g.spawner.make(g, g.hero.x + dx, g.hero.y + dy, kind=kind)
    z.health = z.full_health = 10 ** 9
    return z


def first_hit(kind, dx, limit=240):
    """붙여 놓고 처음 맞을 때까지의 시간 (게임 시계)."""
    fresh()
    put(kind, dx)
    start = g.clock
    for _ in range(limit):
        step()
        if g.hits_taken:
            t, halves, _ = g.hits_taken[0]
            return t - start, halves
    return None, 0


for kind, dx, most, halves in (("walker", 24, 0.5, 2), ("runner", 24, 0.5, 1), ("crawler", 22, 0.5, 1),
                               ("dog", 60, 0.65, 1), ("brute", 40, 0.9, 4), ("boss", 70, 0.9, 4),
                               ("charger", 150, 2.3, 4), ("bomber", 40, 1.1, 3), ("spitter", 150, 2.5, 1)):
    t, got = first_hit(kind, dx)
    print(f"{kind:8s} first hit {t if t is None else round(t, 2)} s, {got} half hearts")
    assert t is not None and t <= most and got == halves, (kind, t, got)

# 다시 때리기까지: 무적 0.9초
fresh(); put("walker", 24); step(200)
times = [t for t, *_ in g.hits_taken]
gaps = [round(b - a, 2) for a, b in zip(times, times[1:])]
print("walker hit gaps", gaps)
assert gaps and min(gaps) >= za.SAFE - 0.02

# 예고 중에 벗어나면 빗나간다 / 구르면 빗나간다
for kind, dx, away in (("walker", 24, -90), ("brute", 40, -110), ("dog", 60, 0)):
    fresh(); z = put(kind, dx); step(4)
    assert z.atk is not None and z.atk["phase"] == "wind", kind
    if away:
        g.hero.x += away
    else:
        g.hero.y += 60
    step(int(60 * (z.atk["spec"]["wind"] + 0.2)))
    assert not g.hits_taken, (kind, g.hits_taken)
    print(f"{kind}: stepped out during the tell -> miss")
fresh(); z = put("walker", 24); step(14); g.hero.roll = 0.35; step(12)
assert not g.hits_taken
print("walker: rolled during the tell -> miss")

# 하트: 6칸, 12번 반 칸이면 죽는다. 회복은 하트 단위
fresh()
assert za.halves_of(g.hero.hp) == 12
for i in range(10):
    g.hero.hurt = 0
    za.hurt_hero(g, 1, g.hero, "test")
assert za.halves_of(g.hero.hp) == 2 and g.hero.hp <= za.LOW
step(30)
assert g.music is not None
shot("low")
label = g.heal(horde.HEAL_AMOUNT)
print("heal ->", label, "| halves", za.halves_of(g.hero.hp))
assert label == "하트 1칸 회복" and za.halves_of(g.hero.hp) == 4
g.hero.hurt = 0
za.hurt_hero(g, 4, g.hero, "test")
assert g.hero.dead

# 화면: 여러 마리가 한꺼번에 예고
fresh(); g.dev.god = True
for kind, dx, dy in (("walker", 28, 4), ("walker", -28, -6), ("runner", 8, 28), ("imp", -10, -27)):
    put(kind, dx, dy)
step(13); shot("claws")
step(10); g.dev.god = False
fresh(); put("walker", 26); put("walker", -26)
for _ in range(60):
    step()
    if g.hits_taken:
        break
for _ in range(40):                           # 맞는 멈칫(hitstop)이 풀리고 자국이 다 그어진 때
    step()
    if g.swipes and g.swipes[0][2] > 0.07:
        break
shot("hit")
fresh(); g.dev.god = True
put("brute", 48, 6); put("dog", -70, 20); step(14); shot("slam_leap")
fresh(); put("boss", 90, 0); step(26); shot("boss")
fresh(); put("charger", 190, 40); put("spitter", -180, 60); put("bomber", -45, -20); step(84)
shot("ranged")
# 침: 뱉기 전에 조준선
g.hero.facing = g.face_shown = 1
fresh(); z = put("spitter", 200, 70)
for _ in range(240):
    step()
    if z.state == "windup" and z.timer < 0.45:
        break
assert z.state == "windup", z.state
shot("spit")
# 시체는 산 놈과 같은 새 그림, 걷는 놈은 옷 색 세 가지
fresh()
kinds = {id(put("walker", 80 + i * 4, 40).look.base) for i in range(40)}
assert kinds == {id(s) for s in g.walker_sheets} and len(kinds) == 3, kinds
for z in g.zombies[:6]:
    base = z.look.base
    z.kill(1, 0)
    assert z.look.base is base
boss = put("boss", -120)
boss.kill(1, 0)
assert boss.look.base is g.boss_sheet
step(20); shot("corpses")
print("check_zombie_attacks: OK")
