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


if __name__ == "__main__":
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
