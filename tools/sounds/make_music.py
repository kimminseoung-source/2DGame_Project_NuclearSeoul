"""상황별 배경음의 임시 층 음악을 숫자로 만든다 (2026-11-29, docs/plans/2026-11-29_상황별_배경음.md).

    .venv\\Scripts\\python.exe tools/sounds/make_music.py

내려받기 없음. make_sfx.py의 layer()로 음을 하나씩 만들어 정해진 박자 자리에 놓는다.
모든 층이 **같은 길이(LOOP_S)·같은 박자(BPM)** 라서 동시에 반복해도 어긋나지 않는다.
나중에 무료 음악으로 바꿀 때는 같은 이름·같은 길이(또는 같은 박자 정수배)로 넣으면 된다.

| 파일 | 층 | 언제 |
| mus_wind.wav    | 바람(박자 없음)            | 조용함 (긴장·전투에선 작게) |
| mus_heart.wav   | 심장 박동                  | 긴장, 체력 낮을 때 크게 |
| mus_drum.wav    | 낮은 북                    | 전투, 가까운 좀비 1+ |
| mus_bass.wav    | 저음 반복                  | 전투, 가까운 좀비 2+ |
| mus_high.wav    | 높은 떨림음                | 전투, 가까운 좀비 4+ |
| mus_muffled.wav | 북+저음 고음 깎음(먹먹)     | 체력 낮을 때 북·저음 대신 |
"""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_sfx import RATE, layer, save  # noqa: E402

BPM = 96
BEATS = 16                         # 4마디 x 4박
BEAT_S = 60 / BPM                  # 0.625 s
LOOP_S = BEATS * BEAT_S            # 10.0 s
N = int(round(LOOP_S * RATE))


def place(buf, sound, at_s, gain=1.0):
    """sound를 at_s초 자리에 더한다; 끝을 넘으면 앞으로 감아 이어진다(반복 이음새 없음)."""
    start = int(at_s * RATE)
    for i, v in enumerate(sound):
        buf[(start + i) % N] += v * gain


def lowpass(buf, k):
    """한 극 저역 통과를 두 바퀴(두 번째 바퀴 값을 씀: 반복 시작에서도 이어짐)."""
    low = 0.0
    out = [0.0] * N
    for _ in range(2):
        for i in range(N):
            low += k * (buf[i] - low)
            out[i] = low
    return out


def wind():
    rng = random.Random(31)
    buf = [0.0] * N
    low, slow = 0.0, 0.0
    for _ in range(2):                                  # 두 바퀴: 이음새에서 필터 상태가 이어짐
        for i in range(N):
            low += 0.02 * (rng.uniform(-1, 1) - low)
            buf[i] = low
    # 느린 세기 흔들림(반복 길이에 맞는 주기라 이음새 없음)
    import math
    return [v * (0.6 + 0.25 * math.sin(2 * math.pi * 2 * i / N) + 0.15 * math.sin(2 * math.pi * 5 * i / N + 1))
            for i, v in enumerate(buf)]


def heart():
    buf = [0.0] * N
    lub = layer(0.12, "sine", 62, 40, attack=0.004, gain=1.0)
    dub = layer(0.10, "sine", 55, 38, attack=0.004, gain=0.7)
    beat = BEAT_S * 1.5                                  # 심장은 64 bpm (북 3박에 2번, 같은 길이로 맞음)
    t = 0.0
    while t < LOOP_S - 1e-6:
        place(buf, lub, t)
        place(buf, dub, t + 0.18)
        t += beat
    return buf


def drum():
    buf = [0.0] * N
    kick = layer(0.22, "sine", 90, 38, attack=0.002, gain=1.0)
    tom = layer(0.18, "sine", 140, 70, attack=0.002, gain=0.6)
    snare = layer(0.12, "noise", 3000, 1200, attack=0.001, lowpass=0.4, gain=0.35, seed=41)
    for b in range(BEATS):
        t = b * BEAT_S
        place(buf, kick, t)
        if b % 2 == 1:
            place(buf, snare, t)
        if b % 4 == 3:
            place(buf, tom, t + BEAT_S / 2)
    return buf


RIFF = (55.0, 55.0, 65.4, 55.0, 49.0, 49.0, 58.3, 49.0)     # A1 A1 C2 A1 G1 G1 A#1 G1 (8분음)


def bass():
    buf = [0.0] * N
    for k in range(BEATS * 2):
        f = RIFF[k % len(RIFF)]
        place(buf, layer(BEAT_S / 2 * 0.9, "saw", f, f, attack=0.005, lowpass=0.06, gain=0.9), k * BEAT_S / 2)
    return buf


HIGH = (659.3, 622.3, 659.3, 698.5)                           # E5 D#5 E5 F5, 마디마다 한 음


def high():
    buf = [0.0] * N
    for k in range(BEATS * 4):                                # 16분 떨림
        f = HIGH[(k // 16) % len(HIGH)]
        place(buf, layer(BEAT_S / 4 * 0.8, "square", f, f, attack=0.003, lowpass=0.15, gain=0.35), k * BEAT_S / 4)
    return buf


def muffled(d, b):
    return lowpass([x + 0.8 * y for x, y in zip(d, b)], 0.03)


if __name__ == "__main__":
    d, b = drum(), bass()
    for name, samples in (("mus_wind", wind()), ("mus_heart", heart()), ("mus_drum", d),
                          ("mus_bass", b), ("mus_high", high()), ("mus_muffled", muffled(d, b))):
        assert len(samples) == N
        save(name, samples)
    print(f"모든 층 {LOOP_S:.2f}s, {BPM} bpm, {N} 샘플")
