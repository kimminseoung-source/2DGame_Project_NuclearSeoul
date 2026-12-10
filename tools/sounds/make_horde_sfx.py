"""벌판 모드의 효과음 (코드 합성, 2026-12-10 "손맛이 더 필요").

    .venv\\Scripts\\python.exe tools/sounds/make_horde_sfx.py  -> assets/sounds/{boom,levelup,pop,evolve}.wav
"""
import math
import random
import struct
import wave
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "assets" / "sounds"
RATE = 44100


def save(name, samples):
    peak = max(abs(s) for s in samples) or 1.0
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(s / peak * 29000)) for s in samples))


def boom():
    """낮게 떨어지는 쿵 + 부서지는 잡음."""
    rng, out, phase, low = random.Random(3), [], 0.0, 0.0
    for i in range(int(RATE * 0.55)):
        t = i / RATE
        phase += 2 * math.pi * (38 + 90 * math.exp(-t * 14)) / RATE
        low += (rng.uniform(-1, 1) - low) * 0.18
        out.append(math.sin(phase) * math.exp(-t * 6) + low * 1.6 * math.exp(-t * 9))
    return out


def tone(freqs, step, tail):
    out = [0.0] * int(RATE * (step * len(freqs) + tail))
    for n, f in enumerate(freqs):
        start = int(RATE * step * n)
        for i in range(start, len(out)):
            t = (i - start) / RATE
            square = 1.0 if math.sin(2 * math.pi * f * t) > 0 else -1.0
            out[i] += (0.35 * square + math.sin(2 * math.pi * f * 2 * t) * 0.3) * math.exp(-t * 9) * min(1.0, t * 400)
    return out


def pop():
    """좀비가 터지는 짧은 퍽."""
    rng, out, phase, low = random.Random(8), [], 0.0, 0.0
    for i in range(int(RATE * 0.13)):
        t = i / RATE
        phase += 2 * math.pi * (70 + 260 * math.exp(-t * 40)) / RATE
        low += (rng.uniform(-1, 1) - low) * 0.4
        out.append(math.sin(phase) * math.exp(-t * 28) + low * math.exp(-t * 45))
    return out


def combo(step):
    """연속 처치: 한 계단씩 높아지는 짧은 '팅'."""
    f = 440 * 2 ** (step * 2 / 12)
    out = []
    for i in range(int(RATE * 0.11)):
        t = i / RATE
        out.append((math.sin(2 * math.pi * f * t) + 0.35 * math.sin(2 * math.pi * f * 3 * t))
                   * math.exp(-t * 34) * min(1.0, t * 900))
    return out


def boss_in():
    """낮은 뿔피리 두 번 + 땅울림."""
    rng, out, low = random.Random(21), [], 0.0
    for i in range(int(RATE * 1.5)):
        t = i / RATE
        low += (rng.uniform(-1, 1) - low) * 0.02
        s = low * 4.0 * math.exp(-t * 2.2)
        for start, f in ((0.0, 98.0), (0.55, 82.4)):
            u = t - start
            if u >= 0:
                env = min(1.0, u * 18) * math.exp(-u * 2.6)
                s += sum(math.sin(2 * math.pi * f * h * u) / h for h in (1, 2, 3, 5)) * 0.55 * env
        out.append(s)
    return out


def boss_die():
    """길게 무너지는 소리 뒤에 밝은 마침음."""
    rng, out, phase, low = random.Random(22), [], 0.0, 0.0
    bright = tone((523, 784, 1047), 0.12, 0.7)
    for i in range(int(RATE * 1.9)):
        t = i / RATE
        phase += 2 * math.pi * (30 + 120 * math.exp(-t * 3)) / RATE
        low += (rng.uniform(-1, 1) - low) * 0.1
        s = math.sin(phase) * math.exp(-t * 2.4) + low * 2.2 * math.exp(-t * 3.5)
        j = i - int(RATE * 0.75)
        if 0 <= j < len(bright):
            s += bright[j] * 0.8
        out.append(s)
    return out


def hit_flesh(seed, f):
    """총알이 몸에 박히는 둔한 '퍽'."""
    rng, out, low, phase = random.Random(seed), [], 0.0, 0.0
    for i in range(int(RATE * 0.07)):
        t = i / RATE
        phase += 2 * math.pi * (f * (0.5 + math.exp(-t * 60))) / RATE
        low += (rng.uniform(-1, 1) - low) * 0.22
        out.append((math.sin(phase) * 0.7 + low * 1.8) * math.exp(-t * 70) * min(1.0, t * 1500))
    return out


def whoosh(length, f0, f1, thump):
    """휘익 (+ 끝에 쿵)."""
    rng, out, low, phase = random.Random(31), [], 0.0, 0.0
    for i in range(int(RATE * length)):
        t = i / RATE
        k = t / length
        low += (rng.uniform(-1, 1) - low) * (f0 + (f1 - f0) * k)
        s = low * 2.4 * math.sin(math.pi * min(1.0, k)) ** 1.5
        if thump:
            phase += 2 * math.pi * (45 + 100 * math.exp(-t * 18)) / RATE
            s += math.sin(phase) * math.exp(-t * 11) * 0.9
        out.append(s)
    return out


def perfect():
    """딱 맞춘 장전: 금속 '착' 뒤에 맑은 두 음."""
    rng = random.Random(41)
    out = tone((1047, 1568), 0.06, 0.22)
    for i in range(int(RATE * 0.03)):
        out[i] += rng.uniform(-1, 1) * 1.2 * math.exp(-i / RATE * 140)
    return out


def miss():
    """빗나간 장전: 낮게 걸리는 '드득'."""
    out = []
    for i in range(int(RATE * 0.22)):
        t = i / RATE
        square = 1.0 if math.sin(2 * math.pi * (130 - t * 160) * t) > 0 else -1.0
        gate = 1.0 if int(t * 28) % 2 == 0 else 0.25
        out.append(square * gate * math.exp(-t * 9))
    return out


def mus_boss():
    """보스전 층: 다른 음악 층과 같은 10초·96bpm. 반음으로 오르내리는 낮은 맥박 + 먼 경보."""
    n = int(RATE * 10)
    step = 60 / 96 / 2                       # 8분음표
    out = []
    for i in range(n):
        t = i / RATE
        k = int(t / step)
        u = t - k * step
        f = 55.0 * 2 ** ((0, 0, 1, 0, 0, 0, 3, 1)[k % 8] / 12)
        saw = sum(math.sin(2 * math.pi * f * h * u) / h for h in (1, 2, 3, 4, 5))
        s = saw * math.exp(-u * 7) * min(1.0, u * 300)
        swell = max(0.0, math.sin(2 * math.pi * t / 5.0)) ** 3
        s += math.sin(2 * math.pi * 440 * t + 14 * math.sin(2 * math.pi * 0.8 * t)) * 0.16 * swell
        out.append(s)
    return out


def repitch(source, rate):
    """있는 총소리를 조금 빠르게/느리게 읽어 높낮이만 다른 것을 만든다."""
    with wave.open(str(OUT / f"{source}.wav"), "rb") as f:
        channels = f.getnchannels()
        raw = f.readframes(f.getnframes())
    data = struct.unpack(f"<{len(raw) // 2}h", raw)[::channels]
    out, pos = [], 0.0
    while pos < len(data) - 1:
        i = int(pos)
        out.append(data[i] + (data[i + 1] - data[i]) * (pos - i))
        pos += rate
    peak = max(abs(v) for v in data)
    return [v for v in out], peak


def save_as_loud(name, samples, peak):
    """원본과 같은 크기로 저장 (save 는 가장 크게 맞춰 버린다)."""
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, int(s)))) for s in samples))


if __name__ == "__main__":
    for i, (source, rate) in enumerate((("shot_0", 0.92), ("shot_1", 1.07), ("shot_2", 0.95), ("shot_3", 1.1))):
        save_as_loud(f"hshot__{i + 1}", *repitch(source, rate))
    save("hit_flesh", hit_flesh(51, 150))
    save("hit_flesh__1", hit_flesh(52, 122))
    save("hit_flesh__2", hit_flesh(53, 180))
    save("push", whoosh(0.4, 0.04, 0.3, True))
    save("throw", whoosh(0.22, 0.05, 0.22, False))
    save("reload_perfect", perfect())
    save("reload_miss", miss())
    save("mus_boss", mus_boss())
    for n in range(8):
        save(f"combo_{n}", combo(n))
    save("combo_big", tone((784, 988, 1175, 1568), 0.045, 0.2))
    save("boss_in", boss_in())
    save("boss_die", boss_die())
    save("boom", boom())
    save("pop", pop())
    save("levelup", tone((523, 659, 784, 1047), 0.07, 0.35))
    save("evolve", tone((392, 523, 659, 784, 1047, 1319), 0.08, 0.6))
    print("saved boom, pop, levelup, evolve ->", OUT)
