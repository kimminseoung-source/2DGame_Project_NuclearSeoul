"""환경음·좀비 목소리를 코드로 합성 (2026-12-11, 비상업 라이선스 AI 음원을 대신한다).

    .venv\\Scripts\\python.exe tools/sounds/make_ambient_synth.py
    -> assets/sounds/ai_{wind_ruins,subway_tunnel,siren_far,infected_groan_1,infected_groan_2,infected_scream}.wav

파일 이름의 ai_는 게임 코드가 그 이름을 쓰기 때문에 그대로 두었다(내용은 AI 생성물이 아니다).
바람·터널은 주파수 쪽에서 만들어 끝과 처음이 저절로 이어진다.
"""
import wave
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[2] / "assets" / "sounds"
RATE = 16000


def band(signal, shape):
    """signal의 주파수에 shape(f)를 곱한다."""
    f = np.fft.rfftfreq(len(signal), 1 / RATE)
    return np.fft.irfft(np.fft.rfft(signal) * shape(f), len(signal))


def bump(centre, width):
    return lambda f: np.exp(-((f - centre) / width) ** 2)


def save(name, x, rms):
    x = x * (rms / (np.sqrt(np.mean(x ** 2)) + 1e-9))
    top = np.max(np.abs(x))
    if top > 0.95:
        x = np.tanh(x / 0.95 * 1.2) * 0.95      # 튀는 곳만 눌러 준다
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    print(name, f"{len(x) / RATE:.1f}s")


def wind(seconds=9.5):
    rng = np.random.default_rng(11)
    n = int(RATE * seconds)
    t = np.arange(n) / n                        # 0..1 한 바퀴: 정수 번 흔들면 이음매가 없다
    low = band(rng.standard_normal(n), lambda f: 1 / (1 + (f / 220) ** 3) * (f > 25))
    mid = band(rng.standard_normal(n), bump(480, 130))
    high = band(rng.standard_normal(n), bump(900, 90))
    for part in (low, mid, high):
        part /= np.std(part)
    gust = 0.75 + 0.25 * np.sin(2 * np.pi * 2 * t) + 0.12 * np.sin(2 * np.pi * 5 * t + 1.3)
    whistle = np.clip(np.sin(2 * np.pi * 3 * t + 2.0), 0, 1) ** 3
    return low * gust + mid * 0.45 * gust ** 2 + high * 0.22 * whistle


def tunnel(seconds=9.5):
    rng = np.random.default_rng(23)
    n = int(RATE * seconds)
    t = np.arange(n) / RATE
    rumble = band(rng.standard_normal(n), lambda f: 1 / (1 + (f / 90) ** 4) * (f > 20))
    air = band(rng.standard_normal(n), bump(300, 160))
    x = rumble / np.std(rumble) + air / np.std(air) * 0.18
    for at, pitch in ((1.4, 1250), (4.1, 980), (6.8, 1480)):      # 물방울 + 메아리
        for echo in range(4):
            s = int((at + echo * 0.21) * RATE)
            u = t[:int(0.12 * RATE)]
            drip = np.sin(2 * np.pi * pitch * u * (1 + u * 2)) * np.exp(-u * 45) * 3.2 * 0.45 ** echo
            x[s:s + len(u)] += drip
    return x


def siren(seconds=10.0):
    rng = np.random.default_rng(31)
    n = int(RATE * seconds)
    t = np.arange(n) / RATE
    pitch = 520 + 190 * np.sin(2 * np.pi * t / 4.2 - 1.4)
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    tone = np.sin(phase) + 0.35 * np.sin(2 * phase) + 0.12 * np.sin(3 * phase)
    x = tone.copy()
    for delay, gain in ((0.17, 0.5), (0.39, 0.33), (0.71, 0.2)):   # 건물에 부딪혀 돌아오는 소리
        d = int(delay * RATE)
        x[d:] += tone[:-d] * gain
    x = band(x, lambda f: 1 / (1 + (f / 900) ** 4))                # 멀어서 높은 소리가 깎인다
    hiss = band(rng.standard_normal(n), bump(250, 200))
    x = x + hiss / np.std(hiss) * 0.08
    return x * np.minimum(1, t / 2.0) * np.minimum(1, (seconds - t) / 3.0)


def voice(seconds, pitch_points, formants, seed, rough, breath):
    """목청(들쭉날쭉한 톱니 떨림) → 입 모양(울림 봉우리 몇 개) → 숨소리."""
    rng = np.random.default_rng(seed)
    n = int(RATE * seconds)
    t = np.arange(n) / RATE
    at, hz = zip(*pitch_points)
    pitch = np.interp(t / seconds, at, hz)
    wobble = band(rng.standard_normal(n), lambda f: (f < 18).astype(float))
    pitch = pitch * (1 + rough * wobble / (np.std(wobble) + 1e-9))
    phase = np.cumsum(pitch) / RATE
    saw = 2 * (phase % 1) - 1
    crackle = 1 - 0.45 * (np.floor(phase) % 2) * min(1.0, rough * 8)     # 한 번 걸러 약해지면 쉰 목소리
    air = rng.standard_normal(n)
    source = saw * crackle + air * breath
    x = sum(band(source, bump(f, w)) * g for f, w, g in formants)
    env = np.interp(t / seconds, (0, 0.12, 0.35, 0.65, 0.9, 1), (0, 1, 0.75, 0.9, 0.2, 0))
    return np.tanh(x / (np.std(x) + 1e-9) * 0.8) * env


def main():
    levels = {}
    for name in ("wind_ruins", "subway_tunnel", "siren_far", "infected_groan_1", "infected_groan_2", "infected_scream"):
        with wave.open(str(OUT / f"ai_{name}.wav"), "rb") as w:     # 크기는 있던 것에 맞춘다
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
        levels[name] = float(np.sqrt(np.mean(x ** 2)))
    sounds = {
        "wind_ruins": wind(),
        "subway_tunnel": tunnel(),
        "siren_far": siren(),
        "infected_groan_1": voice(3.0, ((0, 78), (0.3, 96), (0.7, 72), (1, 55)),
                                  ((520, 90, 1.0), (980, 140, 0.55), (2400, 300, 0.12)), 41, 0.07, 0.25),
        "infected_groan_2": voice(3.0, ((0, 105), (0.25, 84), (0.6, 98), (1, 62)),
                                  ((390, 80, 1.0), (760, 120, 0.7), (2200, 300, 0.1)), 47, 0.10, 0.4),
        "infected_scream": voice(2.0, ((0, 230), (0.2, 470), (0.55, 410), (1, 190)),
                                 ((850, 160, 1.0), (1500, 220, 0.9), (2900, 400, 0.45)), 53, 0.09, 0.7),
    }
    for name, x in sounds.items():
        save(f"ai_{name}", x, levels[name])


if __name__ == "__main__":
    main()
