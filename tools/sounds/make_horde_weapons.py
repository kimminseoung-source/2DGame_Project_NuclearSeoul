"""벌판의 진화한 총 소리 (코드 합성, 2026-12-12 "무기 개성이 없음"): 산탄총·관통 소총·폭발 소총.
    .venv\\Scripts\\python.exe tools/sounds/make_horde_weapons.py  -> assets/sounds/{shotgun,rail,launch}__0..2.wav
권총은 gun__*, 쌍권총은 hshot__* 를 그대로 쓴다.
"""
import math
import random
import struct
import wave
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "assets" / "sounds"
RATE = 44100


def save(name, samples, level):
    peak = max(abs(s) for s in samples) or 1.0
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(s / peak * level * 32767)) for s in samples))


def noise(rng, smooth):
    """smooth 0..1: 클수록 둔한 잡음 (한 번 거른 것)."""
    low = 0.0
    while True:
        low += (rng.uniform(-1, 1) - low) * (1 - smooth)
        yield low


def tone(freq):
    """freq(t) Hz 를 따라가는 사인파."""
    phase = 0.0
    t = 0
    while True:
        phase += 2 * math.pi * freq(t / RATE) / RATE
        t += 1
        yield math.sin(phase)


def shotgun(rng, tune):
    """쾅: 넓은 잡음 + 낮은 울림, 뒤에 철컥."""
    wide, body = noise(rng, 0.55), noise(rng, 0.93)
    low = tone(lambda t: (96 - 150 * min(t, 0.3)) * tune)
    out = []
    for i in range(int(RATE * 0.42)):
        t = i / RATE
        s = next(wide) * math.exp(-t * 26) * 1.2 + next(body) * math.exp(-t * 11) * 3.0 + next(low) * math.exp(-t * 10)
        for at in (0.24, 0.32):                       # 펌프 철컥
            if at <= t < at + 0.025:
                s += rng.uniform(-1, 1) * 0.22 * (1 - (t - at) / 0.025)
        out.append(math.tanh(s * 1.7))
    return out


def rail(rng, tune):
    """찌잉-: 높은 데서 떨어지는 전기음 + 짧은 파열."""
    high = tone(lambda t: (2300 * math.exp(-t * 11) + 180) * tune)
    beside = tone(lambda t: (3450 * math.exp(-t * 13) + 270) * tune)
    low = tone(lambda t: 70 * tune)
    crack = noise(rng, 0.2)
    out = []
    for i in range(int(RATE * 0.3)):
        t = i / RATE
        s = (next(high) * 0.8 + next(beside) * 0.35) * math.exp(-t * 12)
        s += next(crack) * math.exp(-t * 90) * 1.3 + next(low) * math.exp(-t * 16) * 0.7
        out.append(math.tanh(s * 1.4))
    return out


def launch(rng, tune):
    """퉁: 속이 빈 낮은 발사음."""
    low = tone(lambda t: (210 * math.exp(-t * 17) + 52) * tune)
    air = noise(rng, 0.88)
    out = []
    for i in range(int(RATE * 0.34)):
        t = i / RATE
        s = next(low) * math.exp(-t * 9) * 1.4 + next(air) * math.exp(-t * 20) * 2.4
        out.append(math.tanh(s * 1.3) * min(1.0, t / 0.004))
    return out


for name, make, level in (("shotgun", shotgun, 0.95), ("rail", rail, 0.7), ("launch", launch, 0.9)):
    for i, tune in enumerate((1.0, 0.94, 1.07)):
        save(f"{name}__{i}", make(random.Random(1212 + i), tune), level)
    print(name, "ok")
