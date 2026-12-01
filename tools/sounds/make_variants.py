"""같은 소리의 버전 2~3개 (2026-12-01 소리 다이나믹): 원래 wav를 음높이만 살짝 바꿔 다시 뽑는다.

    .venv\\Scripts\\python.exe tools/sounds/make_variants.py

`이름__1.wav`, `이름__2.wav`가 생기고, sound.py가 원래 것과 함께 무작위(바로 전과 다르게)로 고른다.
내려받기 없음. 원본은 그대로 둔다.
"""
import struct
import wave
from pathlib import Path

SOUNDS = Path(__file__).resolve().parents[2] / "assets" / "sounds"
# 이름 -> 버전들의 음높이 배수
TARGETS = {"slash_hit": (0.92, 1.09), "head": (0.9, 1.12), "infected_down": (0.88, 1.08),
           "reload": (0.95, 1.05), "dry": (0.9, 1.1), "hurt": (0.93, 1.07), "ugh": (0.94, 1.06),
           "pickup": (0.94, 1.07), "step": (0.9, 1.1), "infected_step": (0.88, 1.12),
           "slash": (0.93, 1.08), "roll": (0.92, 1.06), "grab": (0.95, 1.05), "alert": (0.92, 1.07),
           "warn": (0.95, 1.05)}


def read(path):
    with wave.open(str(path)) as f:
        ch, rate, n = f.getnchannels(), f.getframerate(), f.getnframes()
        raw = struct.unpack(f"<{n * ch}h", f.readframes(n))
    return rate, [raw[i] for i in range(0, len(raw), ch)]


def write(path, rate, samples):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate)
        f.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, int(v)))) for v in samples))


def pitched(samples, k):
    """k>1: higher and shorter (linear resample)."""
    out, pos = [], 0.0
    while pos < len(samples) - 1:
        i = int(pos); a = pos - i
        out.append(samples[i] * (1 - a) + samples[i + 1] * a)
        pos += k
    return out


if __name__ == "__main__":
    for name, ks in TARGETS.items():
        src = SOUNDS / f"{name}.wav"
        if not src.exists():
            continue
        rate, s = read(src)
        for j, k in enumerate(ks, 1):
            write(SOUNDS / f"{name}__{j}.wav", rate, pitched(s, k))
        print("variants", name, ks)
