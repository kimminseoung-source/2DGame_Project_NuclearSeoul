"""소리 다이나믹 (2026-12-01, docs/research/SOUND_DYNAMICS_2026-12-01.md). 숨긴 창·소리 끔.

A 파일: 새 소리(총 3층·소음기·버전·신호) 길이·피크·클리핑 0
B 버전: 같은 소리 연속 20번 - 바로 전과 같은 버전 0, 버전 2개 이상 사용
C 크기 변화 폭: 같은 요청의 실제 볼륨 최소~최대
D 동시 상한: 총소리 연속 10발 -> gun 무리 동시 3 이하
E 덕킹 / 거리 감쇠
F 배경음 신호: 긴장·전투 진입 때 신호 1번씩, 전투 길어지면 저음 층
"""
import struct
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import pico2d
import sdl2
from pico2d import pico2d as p2


def main():
    create = p2.SDL_CreateWindow
    p2.SDL_CreateWindow = lambda t, x, y, w, h, f: create(t, x, y, w, h, (f | sdl2.SDL_WINDOW_HIDDEN) & ~sdl2.SDL_WINDOW_SHOWN)
    from settings import HEIGHT, WIDTH
    pico2d.open_canvas(WIDTH, HEIGHT, sync=False)
    import infected
    import sound
    from pistol_hero import RedJacketGame
    bad = []

    def ok(cond, what):
        print(("  ok  " if cond else "  BAD ") + what)
        if not cond:
            bad.append(what)

    print("A 파일")
    names = [p for p in sound.SOUNDS.glob("*.wav") if p.stem.startswith(("shot_", "sting_")) or "__" in p.stem]
    worst = 0
    for p in names:
        with wave.open(str(p)) as f:
            n, ch = f.getnframes(), f.getnchannels()
            s = struct.unpack(f"<{n * ch}h", f.readframes(n))
            secs = n / f.getframerate()
        peak = max(abs(v) for v in s)
        clip = sum(1 for v in s if abs(v) >= 32767)
        worst = max(worst, clip)
        if clip or peak < 3000 or not 0.03 <= secs <= 3.0:
            ok(False, f"{p.stem}: {secs:.2f}s 피크 {peak} 클리핑 {clip}")
    ok(len(names) >= 40 and worst == 0, f"새 파일 {len(names)}개, 클리핑 최대 {worst}")

    g = RedJacketGame()
    g.zombies = []; g.to_spawn = 0; g.dev.no_spawn = True; g.dev.god = True; g.dev.freeze = True
    s = g.sounds
    s.listener = (0.0, 0.0)

    print("B 버전 / C 크기")
    for name in ("shot", "shot_sil", "slash_hit", "head", "infected_down", "reload"):
        q = "shot" if name == "shot_sil" else name
        n0 = len(s.log)
        for i in range(20):
            s.now += 1.0
            s.play(q, 0.3 if name == "shot_sil" else 0.6)
        got = [e for e in s.log[n0:] if e[1] == q]
        real = s.real[n0:]
        repeats = sum(1 for a, b in zip(real, real[1:]) if a == b)
        lv = [e[2] for e in got]
        spread = (max(lv) - min(lv)) / (0.6 if name != "shot_sil" else 0.6)
        if name == "shot_sil":
            ok(all(r.startswith("shot_sil") for r in real), "소음기(shot 0.3) -> shot_sil 버전만")
        ok(len(set(real)) >= 2 and repeats == 0 and 0.08 <= spread <= 0.25,
           f"{name}: 버전 {len(set(real))}개, 연속 같음 {repeats}, 크기 폭 {spread:.0%}")

    print("D 동시 상한")
    s.now += 5
    n0 = len(s.log)
    for i in range(10):
        s.now += 0.08
        s.play("shot", 1.0)
    shots = [e for e in s.log[n0:] if e[1] == "shot"]
    ok(3 <= len(shots) <= 6, f"0.8초 10발 요청 -> 소리 {len(shots)} (gun 동시 3, 꼬리 겹침 상한)")

    print("E 덕킹 / 거리")
    s.now += 5
    s.play("hurt", 1.0)
    s.now += 0.1
    s.play("pickup", 1.0)
    ducked = s.log[-1][2]
    s.now += 2
    s.play("pickup", 1.0)
    ok(ducked < 0.7 < s.log[-1][2], f"맞을 때 다른 소리 {ducked:.2f} (평소 {s.log[-1][2]:.2f})")
    lv = []
    for d in (0, 150, 300):
        s.now += 2
        s.play("slash_hit", 1.0, at=(d, 0))
        lv.append(s.log[-1][2])
    ok(lv[0] > lv[1] > lv[2], "거리 0/150/300 -> " + "/".join(f"{v:.2f}" for v in lv))

    print("F 배경음 신호")
    m = g.music
    keys = (sdl2.Uint8 * sdl2.SDL_NUM_SCANCODES)()

    def tick(sec):
        for _ in range(round(sec * 60)):
            g.update(1 / 60, keys)

    h = g.hero
    z = infected.Zombie(g.zombie_look, h.x + 500, h.y)
    z.prone = False; z.state = "search"; z.seen_time = 9.
    g.zombies.append(z)
    tick(1.0)
    z.state = "chase"; z.x = h.x + 300
    tick(1.0)
    bass_early = m.level("bass")
    tick(3.0)
    stings = [n for _, n in m.stings]
    ok(stings[:2] == ["sting_tense", "sting_combat"], f"신호 {stings}, 단계 {m.log}")
    ok(bass_early < 0.05 < m.level("bass"), f"전투 1초 저음 {bass_early:.2f} -> 4초 {m.level('bass'):.2f}")

    print("BAD", len(bad))
    if bad:
        sys.exit(1)


main()
