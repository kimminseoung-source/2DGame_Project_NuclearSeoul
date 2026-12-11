"""묵직한 총소리와 마지막 한 발의 '퍽' (코드 합성, 2026-12-11 "전투가 맛있지가 않음").

    .venv\\Scripts\\python.exe tools/sounds/make_gun_sfx.py  -> assets/sounds/gun__1..4, gunbig__1..3, kill_thud(__1,__2)

한 발 = 딱(짧고 높은 잡음) + 쿵(낮게 떨어지는 몸통) + 짧은 꼬리. gunbig는 강화를 많이 모았을 때.
"""
import wave
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[2] / "assets" / "sounds"
RATE = 44100


def band(x, low, high):
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    return np.fft.irfft(np.fft.rfft(x) * ((f > low) & (f < high)), len(x))


def save(name, x, peak=0.9):
    x = np.tanh(x / np.max(np.abs(x)) * 2.2)           # 눌러서 두껍게
    x = x / np.max(np.abs(x)) * peak
    n = int(RATE * 0.006)
    x[-n:] *= np.linspace(1, 0, n)
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def sweep(t, start, end, fall):
    pitch = end + (start - end) * np.exp(-t * fall)
    return np.sin(2 * np.pi * np.cumsum(pitch) / RATE)


def gun(seed, tune, body, length):
    rng = np.random.default_rng(seed)
    t = np.arange(int(RATE * length)) / RATE
    crack = band(rng.standard_normal(len(t)), 1500, 9000) * np.exp(-t * 130)
    blast = band(rng.standard_normal(len(t)), 150, 1800) * np.exp(-t * 38)
    thump = sweep(t, 210 * tune, 52 * tune, 45) * np.exp(-t * (24 / body))
    tail = band(rng.standard_normal(len(t)), 80, 700) * np.exp(-t * 16) * 0.35
    return crack / 0.35 * 0.9 + blast / 0.25 * 0.55 + thump * 1.2 * body + tail


def thud(seed, tune):
    rng = np.random.default_rng(seed)
    t = np.arange(int(RATE * 0.16)) / RATE
    punch = sweep(t, 190 * tune, 48 * tune, 38) * np.exp(-t * 22)
    wet = band(rng.standard_normal(len(t)), 300, 2200) * np.exp(-t * 55)
    snap = np.sin(2 * np.pi * 1850 * tune * t) * np.exp(-t * 160)
    return punch * 1.4 + wet / 0.3 * 0.5 + snap * 0.5


def main():
    for i, tune in enumerate((1.0, 0.95, 1.06, 0.9), 1):
        save(f"gun__{i}", gun(100 + i, tune, 1.0, 0.17))
    for i, tune in enumerate((0.78, 0.72, 0.84), 1):
        save(f"gunbig__{i}", gun(200 + i, tune, 1.5, 0.24))
    for suffix, tune in (("", 1.0), ("__1", 1.12), ("__2", 0.9)):
        save(f"kill_thud{suffix}", thud(300 + int(tune * 10), tune))
    print("ok")


if __name__ == "__main__":
    main()
