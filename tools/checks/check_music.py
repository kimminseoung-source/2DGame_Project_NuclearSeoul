"""상황별 배경음 + 좀비 소리 정리 (2026-11-29, docs/plans/2026-11-29_상황별_배경음.md).

숨긴 창, 소리 끔(run_hidden: SDL_AUDIODRIVER=dummy). 재생 요청은 sounds.log / dropped, 층 볼륨은
music.level()로 숫자 확인:
A 단계: 조용함 → 긴장 → 전투 → 끝 → 조용함, 전환 시각, 왔다 갔다 막기(유지 시간)
B 층: 가까운 좀비 수에 따라 북·저음·높은 음, 볼륨이 서서히 바뀜, 체력 낮으면 먹먹
C 마지막 처치 뒤 빠르게 꺼짐
D 좀비 생길 때 소리 0, 같은 소리 동시 상한, 20마리 쫓아올 때 1초 안 좀비 소리 수(정리 전/후)
"""
import random
import sys
from math import cos, pi, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2
from pico2d import pico2d as p2

ZOMBIE_NAMES = ("ai_infected_groan_1", "ai_infected_groan_2", "alert", "ai_infected_scream", "warn",
                "infected_step", "infected_down")


def main():
    create = p2.SDL_CreateWindow
    p2.SDL_CreateWindow = lambda t, x, y, w, h, f: create(t, x, y, w, h, (f | sdl2.SDL_WINDOW_HIDDEN) & ~sdl2.SDL_WINDOW_SHOWN)
    from settings import HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import growth
    growth.ON = True
    import infected
    import music
    import sound
    import zombie_spawn
    from pistol_hero import RedJacketGame
    bad = []

    def ok(cond, what):
        print(("  ok  " if cond else "  BAD ") + what)
        if not cond:
            bad.append(what)

    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()

    def fresh(freeze=True):
        g = RedJacketGame()
        g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True
        g.dev.freeze = freeze                       # 단계 시험: 좀비 상태를 손으로 정함
        g.used.update(a for a, _ in g.TEACH)
        return g

    def tick(g, seconds):
        for _ in range(round(seconds * 60)):
            g.update(1 / 60, keys)

    def zombie(g, dist, state, ang=0.0):
        h = g.hero
        z = infected.Zombie(g.zombie_look, h.x + dist * cos(ang), h.y + dist * sin(ang))
        z.prone = False; z.state = state; z.seen_time = 9.
        g.zombies.append(z)
        return z

    def until(g, cond, limit=10.0):
        t0 = g.clock
        while g.clock - t0 < limit:
            tick(g, 1 / 60)
            if cond():
                return g.clock - t0
        return None

    # ---- A 단계 ----
    print("A 단계")
    g = fresh(); m = g.music
    tick(g, 1.0)
    ok(m.stage == "quiet" and m.level("wind") > 0.3 and m.level("drum") == 0,
       f"좀비 없음: 조용함, 바람 {m.level('wind'):.2f}, 북 {m.level('drum'):.2f}")
    z = zombie(g, 520, "search")
    t = until(g, lambda: m.stage == "tense")
    tick(g, 1.2)
    ok(t is not None and abs(t - music.RAISE_HOLD) < 0.05 and m.level("heart") > 0.3,
       f"멀리서 발견(520px search): {t}초에 긴장, 심장 {m.level('heart'):.2f}, 북 {m.level('drum'):.2f}")
    z.x, z.state = g.hero.x + 300, "chase"
    t = until(g, lambda: m.stage == "combat")
    ok(t is not None and t <= music.RAISE_HOLD + 0.05, f"300px에서 쫓아옴: {t}초에 전투")
    t_up = until(g, lambda: m.vol["drum"] >= 0.99)
    ok(t_up is not None and 0.6 <= t_up <= 1.0, f"북 0→끝까지 {t_up}초 (서서히, FADE_UP {music.FADE_UP})")
    # 왔다 갔다: 1초 놓쳤다가 다시
    z.state = "idle"
    tick(g, 1.0)
    st1 = m.stage
    z.state = "chase"
    tick(g, 0.5)
    ok(st1 == "combat" and m.stage == "combat", f"1초 놓쳐도 전투 유지({st1}) → 다시 쫓으면 {m.stage}")
    flips = len(m.log)
    for k in range(20):                             # 0.3초마다 쫓음/놓침 반복 6초
        z.state = "chase" if k % 2 else "idle"
        tick(g, 0.3)
    ok(len(m.log) == flips, f"0.3초마다 쫓음↔놓침 20번: 단계 바뀜 {len(m.log) - flips}번")
    # 놓침 → 끝 → 조용함
    z.state = "idle"
    t0 = g.clock
    t_end = until(g, lambda: m.stage == "end")
    d_half = until(g, lambda: m.vol["drum"] <= 0.5)
    t_q = until(g, lambda: m.stage == "quiet", 12)
    total = g.clock - t0
    ok(t_end is not None and abs(t_end - music.COMBAT_HOLD) < 0.1,
       f"놓치고 {t_end}초 뒤 끝 (COMBAT_HOLD {music.COMBAT_HOLD})")
    ok(d_half is not None and 1.4 <= d_half <= 2.1, f"끝: 북 절반까지 {d_half}초 (END_FADE {music.END_FADE}에 걸쳐)")
    ok(t_q is not None and abs(total - (music.COMBAT_HOLD + music.END_FADE + music.END_SILENCE)) < 0.15,
       f"놓치고 {total:.2f}초 뒤 조용함 (2.0+3.5 꺼짐+1.5 정적), 단계 기록 {m.log[-3:]}")

    # ---- B 층 ----
    print("B 층")
    g = fresh(); m = g.music
    lv = {}
    for n in (1, 2, 4):
        while sum(1 for q in g.zombies) < n:
            zombie(g, 150 + 15 * len(g.zombies), "chase", ang=len(g.zombies))
        tick(g, 2.0)
        lv[n] = (round(m.level("drum"), 2), round(m.level("bass"), 2), round(m.level("high"), 2))
    ok(lv[1][0] > 0 and lv[1][1] == 0 and lv[2][1] > 0 and lv[2][2] == 0 and lv[4][2] > 0,
       f"가까운 1/2/4마리 (북,저음,높은음): {lv}")
    del g.zombies[1:]
    vols = []
    for _ in range(6):
        tick(g, 0.25); vols.append(round(m.vol["high"], 2))
    ok(vols[0] > vols[-1] and all(a >= b for a, b in zip(vols, vols[1:])) and vols[0] < 1,
       f"4→1마리: 높은 음 0.25초마다 {vols} (뚝 아니고 서서히)")
    g.hero.hp = 20
    tick(g, 2.0)
    ok(m.level("muffled") > 0 and m.vol["drum"] == 0 and m.level("heart") > lv[1][0] * 0 + 0.4,
       f"체력 20%: 먹먹 {m.level('muffled'):.2f}, 북 {m.level('drum'):.2f}, 심장 {m.level('heart'):.2f}")

    # ---- C 마지막 처치 ----
    print("C 마지막 처치")
    g = fresh(); m = g.music
    z = zombie(g, 200, "chase")
    tick(g, 2.0)
    z.state = "dead"; g.kill_times.append(g.clock)
    t_end = until(g, lambda: m.stage == "end")
    t_off = until(g, lambda: m.vol["drum"] == 0)
    ok(t_end is not None and t_end < 0.1 and t_off is not None and t_off <= music.KILL_FADE + 0.05,
       f"마지막 좀비 처치: {t_end}초에 끝, 북 꺼짐 {t_off}초 (놓쳤을 땐 {music.COMBAT_HOLD}+{music.END_FADE}초)")
    # 손맛 ⑦ 정적과 합침: hush_share가 바람에 곱해짐
    g = fresh(); m = g.music
    tick(g, 1.0); w0 = m.level("wind")
    g.kill_times[:] = [g.clock - 2 + k * .3 for k in range(5)]
    tick(g, 1.0)
    ok(m.level("wind") < w0 * 0.4, f"큰 싸움 뒤 정적(손맛 ⑦): 바람 {w0:.2f} → {m.level('wind'):.2f} (같은 볼륨 계산)")

    # ---- D 좀비 소리 ----
    print("D 좀비 소리")
    g = fresh(freeze=False)
    n0 = len(g.sounds.log)
    sp = zombie_spawn.Spawner()
    for k in range(6):
        zz = g.new_arrival(g.hero.x + 600, g.hero.y + 40 * k)
        sp.add(g, zz, "trickle")
    spawn_sounds = [e for e in g.sounds.log[n0:] if e[1] in ZOMBIE_NAMES]
    ok(not spawn_sounds, f"좀비 6마리 생김: 좀비 소리 {len(spawn_sounds)}개")

    def swarm(tidy, seconds=4.0):
        sound.TIDY = tidy
        random.seed(5)
        g = fresh(freeze=False)
        for k in range(20):
            zombie(g, 140 + 9 * k, "chase", ang=2 * pi * k / 20)
        tick(g, seconds)
        log = [e for e in g.sounds.log if e[1] in ZOMBIE_NAMES]
        last = [e for e in log if e[0] >= g.clock - 1.0]
        # 같은 무리 동시 재생 최대
        most = {}
        for i, (t, name, _) in enumerate(log):
            grp = sound.GROUP[name]
            on = sum(1 for (t2, n2, _) in log[:i + 1] if sound.GROUP[n2] == grp and t2 + g.sounds.length(n2) > t)
            most[grp] = max(most.get(grp, 0), on)
        sound.TIDY = True
        return len(log), len(last), most, g

    before_all, before_1s, before_most, _ = swarm(False)
    after_all, after_1s, after_most, g = swarm(True)
    print(f"  20마리 4초: 정리 전 {before_all}개(마지막 1초 {before_1s}), 정리 후 {after_all}개(마지막 1초 {after_1s})")
    print(f"  무리별 동시 최대 전 {before_most} / 후 {after_most}")
    ok(after_1s <= 6 and after_1s < before_1s, f"20마리 쫓아올 때 1초 안 좀비 소리 {before_1s} → {after_1s}")
    ok(all(v <= sound.LIMIT[k] for k, v in after_most.items()), f"동시 상한 지킴 {after_most} ≤ {sound.LIMIT}")
    merged = sum(1 for e in g.sounds.dropped if e[2] in ("merge", "limit"))
    ok(merged > 0, f"막은 소리(합침·상한) {merged}개, 멀어서 안 냄 {sum(1 for e in g.sounds.dropped if e[2] == 'far')}개")
    # 팬: 오른쪽 좀비 소리 -> 왼쪽 작게 (sound.play 계산 그대로)
    s = g.sounds; s.now += 5
    s.play("warn", 1.0, at=(s.listener[0] + 300, s.listener[1]))
    ok(s.log[-1][1] == "warn", "오른쪽 300px warn 재생됨(팬은 Mix_SetPanning)")
    s.now += 1
    s.play("ai_infected_groan_1", 1.0, at=(s.listener[0] + 900, s.listener[1]))
    ok(s.dropped[-1][2] == "far", "900px 밖 신음: 안 들림")
    # 덕킹
    s.now += 2
    s.play("hurt", 1.0)
    s.play("warn", 1.0, at=s.listener); lv_duck = s.log[-1][2]
    s.now += 1
    s.play("warn", 1.0, at=s.listener); lv_free = s.log[-1][2]
    ok(abs(lv_duck / lv_free - sound.DUCK_LEVEL) < 0.12,   # 2026-12-01: 크기 무작위 ±10% 허용
        f"주인공 맞음 뒤 다른 소리 {lv_duck:.2f} (평소 {lv_free:.2f})")

    print("BAD:" if bad else "모두 통과", *bad, sep="\n  " if bad else "")
    pico2d.close_canvas()
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
