"""실제로 한 판을 하면서 화면을 찍는다 (시간 건너뛰기·좀비 강제 배치 없음).
    .venv\\Scripts\\python.exe tools/checks/run_hidden.py tools/checks/shot_realplay.py
check_horde.py --play 의 봇이 조종한다. 끝까지 보려고 받는 피해만 30%로 줄인다(사망 장면은 줄이지 않고
가만히 서 있어서 찍는다). 결과: tools/checks/shots/real_*.png"""
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "tools" / "checks" / "check_horde.py"
# check_horde.py 의 준비 부분(게임 만들기, 봇, 카드 고르기)만 가져다 쓴다
source = HELPER.read_text(encoding="utf-8").split("\nframes(5)\n")[0]
bot = {"__file__": str(HELPER), "__name__": "bot"}
os.environ.setdefault("SEED", "7")
RECORD = Path(os.environ.get("TEMP", ".")) / "busan_check_record.json"      # check_horde 가 쓰는 시험용 기록
RECORD.unlink(missing_ok=True)
exec(compile(source, str(HELPER), "exec"), bot)

import pico2d  # noqa: E402
import sdl2  # noqa: E402
from sdl2 import sdlimage  # noqa: E402
from pico2d import pico2d as p2  # noqa: E402
from settings import HEIGHT, WIDTH  # noqa: E402

g, app, keys = bot["g"], bot["app"], bot["keys"]
walk, choose, click = bot["walk"], bot["choose"], bot["click"]
SHOTS = bot["SHOTS"]
HURT_SHARE = 0.3


def draw():
    pico2d.clear_canvas()
    app.draw()


def save(name):
    draw()
    s = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888, s.contents.pixels, s.contents.pitch)
    sdlimage.IMG_SavePNG(s, str(SHOTS / f"real_{name}.png").encode("utf-8"))
    sdl2.SDL_FreeSurface(s)
    boss = g.spawner.boss
    print(f"real_{name}: t={g.clock:.0f} level={g.growth.level + 1} might={g.juice.might} kills={g.kills} "
          f"hp={g.hero.hp:.0f} alive={sum(z.alive for z in g.zombies)}"
          + ("" if boss is None else f" boss={max(0, boss.health / boss.full_health):.0%}"), flush=True)


class Run:
    frame = 0
    seen = []                                   # 1초마다 화면 안의 산 좀비 수 (빈 곳 확인)

    def step(self, moving=True, soft=True, pick=True):
        if pick and g.growth.paused:
            g.growth.skip_intro()
            if g.growth.choice is not None and g.growth.freeze <= 0:
                g.growth.pick(g, choose())
        self.frame += 1
        if moving and self.frame % 6 == 0:
            walk()
        hero, hp = g.hero, g.hero.hp
        app.update(1 / 60, keys)
        if soft and g.hero is hero and hero.hp < hp:          # 맞는 것은 그대로, 깎이는 양만 줄인다
            hero.hp = max(8.0, hp - (hp - hero.hp) * HURT_SHARE)
            hero.dead = 0
        if self.frame % 20 == 0:
            draw()
        if self.frame % 60 == 0 and 10 < g.clock < 600 and not g.growth.paused:
            self.seen.append(sum(z.alive and abs(z.x - g.hero.x) < g.view_w / 2 and abs(z.y - g.hero.y) < g.view_h / 2
                                 for z in g.zombies))

    def play(self, seconds, **kw):
        for _ in range(int(seconds * 60)):
            self.step(**kw)


for old in SHOTS.glob("real_*.png"):
    old.unlink()
random.seed(int(os.environ["SEED"]))
run = Run()
app.update(1 / 60, keys)
for _ in range(60):
    app.update(1 / 60, keys)
    draw()
save("title")
click("시작", app.title_boards())
run.play(3.5, moving=False)

marks = [(5, "005s"), (60, "060s"), (150, "150s"), (300, "300s"), (450, "450s"), (540, "540s")]
cards_shot = pause_shot = False
might, evolve_wait, boss_wait = 0, None, None
while not (g.left or g.hero.dead) and g.clock < 900:
    if not cards_shot and g.growth.choice is not None and g.growth.level >= 2:
        for _ in range(60):                                 # 카드가 다 펼쳐진 뒤
            run.step(pick=False, moving=False)
        save("cards")
        cards_shot = True
    run.step()
    if g.growth.paused:
        continue
    if marks and g.clock >= marks[0][0]:
        save(marks.pop(0)[1])
    if g.juice.might > might:
        might, evolve_wait = g.juice.might, 24              # 진화 0.4초 뒤: 알림과 충격파
    if evolve_wait is not None:
        evolve_wait -= 1
        if evolve_wait == 0:
            save(f"evolve{might}")
            evolve_wait = None
    if not pause_shot and g.clock >= 200:
        app.key(sdl2.SDLK_ESCAPE, keys)
        for _ in range(30):
            app.update(1 / 60, keys)
            draw()
        save("pause")
        app.key(sdl2.SDLK_ESCAPE, keys)
        pause_shot = True
    boss = g.spawner.boss
    if boss is not None and boss.alive:
        boss_wait = 0 if boss_wait is None else boss_wait + 1
        if boss_wait == 60 * 1:
            save("boss_arrive")
        if boss_wait == 60 * 9:
            save("boss_fight")
    if g.won_in is not None and 1.2 < g.won_in < 1.22:
        save("escape")
for _ in range(60 * 6):
    run.step(moving=False)
    draw() if run.frame % 3 == 0 else None
save("win" if app.won else "end")
seen = sorted(run.seen)
print(f"on screen: min {seen[0]} / 5% {seen[len(seen) // 20]} / median {seen[len(seen) // 2]}", flush=True)

# 사망: 새 판을 시작해 40초 하다가 가만히 선다 (피해를 줄이지 않는다)
click("다시", app.result_boards())
for _ in range(120):
    app.update(1 / 60, keys)
    draw()
run.play(40)
for code in range(len(keys)):
    keys[code] = 0
while not g.hero.dead and g.clock < 600:
    run.step(moving=False, soft=False)
for _ in range(60 * 5):
    app.update(1 / 60, keys)
    draw()
save("death")
sys.exit(0)
