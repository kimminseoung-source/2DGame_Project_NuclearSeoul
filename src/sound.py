"""Sound effects (assets/sounds/, made by tools/sounds/make_sfx.py) and the music channels.

`play(name, volume, at)` plays one effect; with `at` (a position on the ground) it gets quieter
with distance from the listener (the hero) and leans left/right, so an infected growling behind a
wreck is still heard - the sound is the clue for what the facing vision hides. Missing audio never
stops the game: if the device or a file is unavailable the call does nothing.

2026-11-29 소리 정리 (docs/plans/2026-11-29_상황별_배경음.md, 사용자 "좀비 소리가 마구 겹쳐"):
- 같은 무리(GROUP)의 소리는 동시에 LIMIT개까지, 같은 이름이 MERGE초 안에 또 오면 하나로 합침.
- 거리로 작아지고 RANGE(무리별) 밖은 안 들림, 좌우 팬(PAN_RANGE).
- 중요한 소리(DUCK_BY)가 나면 DUCK_TIME초 동안 다른 효과음·음악을 DUCK_LEVEL로 줄임(덕킹).
- 음악 층은 앞쪽 MUSIC_CHANNELS개 채널을 따로 잡아(Mix_ReserveChannels) 효과음이 뺏지 않음.
`log`에 실제로 낸 소리(시각, 이름, 볼륨), `dropped`에 막은 소리(이름, 이유)를 남긴다 (점검용).
"""

import random
import re
from math import hypot

import pico2d
from sdl2 import sdlmixer

from settings import ROOT

SOUNDS = ROOT / "assets" / "sounds"
HEAR_RANGE = 420           # px: beyond this an effect at a position is silent
MASTER = 0.8
VOL = {"all": 0.9, "sfx": 1.0, "music": 1.0}   # 일시정지 > 설정 소리 크기 3줄 (2026-12-01, 0..1). 전체 0.9: 사용자 2026-12-02 "내 목소리가 묻힘 … 90으로"


def gain(kind):
    """MASTER x the player's settings for "sfx" or "music" (the music layers and the ambience loop)."""
    return MASTER * VOL["all"] * VOL[kind]
TIDY = True                # 2026-11-29 정리 켬 (False = 예전처럼 다 냄: 전후 비교용)

# 좀비 쪽 소리 무리: 이름 -> 무리
GROUP = {"ai_infected_groan_1": "groan", "ai_infected_groan_2": "groan", "alert": "growl",
         "ai_infected_scream": "scream", "warn": "warn", "infected_step": "zstep",
         "infected_down": "down", "slash_hit": "hit", "head": "hit", "hit_flesh": "hit", "pop": "pop", "hurt": "hurt",
         "shot": "gun", "shot_sil": "gun"}
LIMIT = {"pop": 3, "groan": 2, "growl": 2, "scream": 1, "warn": 3, "zstep": 2, "down": 3, "hit": 3, "hurt": 2, "gun": 3}
MERGE = 0.07               # s: 같은 이름이 이 안에 또 오면 하나로
RANGE = {"groan": 300, "growl": 380, "zstep": 160, "warn": 380}   # 무리별 들리는 거리(나머지 HEAR_RANGE)
PAN_RANGE = 360            # px: 이만큼 옆이면 한쪽으로 끝까지(반대쪽 PAN_MIN 남김)
PAN_MIN = 70               # 0..255
DUCK_BY = {"hurt": 1.0, "ugh": 1.0, "reload": 0.6, "ai_infected_scream": 0.8, "head": 0.5}  # 이름 -> 길이 배수
DUCK_TIME, DUCK_LEVEL = 0.45, 0.55
MUSIC_CHANNELS = 7         # 0..6: music.py 층
# 2026-12-01 소리 다이나믹: 같은 이름이면 버전(이름__1, shot_0..) 중 바로 전과 다른 것을 고르고
# 크기를 JITTER만큼 무작위로 흔든다(docs/research/SOUND_DYNAMICS_2026-12-01.md).
JITTER = {"gun": 0.08, None: 0.10}
VARIANT = re.compile(r"^(.+?)(?:__\d+|_(\d+))$")
WAV_BYTES_PER_S = 44100 * 2 * 2   # mixer: 16-bit stereo 44.1 kHz (pico2d open_canvas)


class Sounds:
    _loaded = None                         # name -> wav, loaded on the first Sounds()

    def __init__(self):
        self.wavs = {}
        self.listener = (0.0, 0.0)
        self.now = 0.0              # game clock (play.py sets it each frame)
        self.played = []            # the names asked for lately (checks read it; kept short)
        self.log = []               # (now, name, level 0..1) actually started
        self.real = []              # 고른 버전 이름 (log와 짝)
        self.dropped = []           # (now, name, why) held back by the tidy rules
        self.active = []            # (group, ends_at)
        self.last = {}              # name -> now it last started
        self.duck_until = -1.0
        self.trim = {}              # 이름 -> 크기 배수 (모드별 소리 균형: horde.py MIX)
        self.hush_share = 1.0       # 손맛 ⑦ 큰 싸움 뒤 정적: music.py reads it
        self.ambience = None
        try:
            sdlmixer.Mix_AllocateChannels(32 + MUSIC_CHANNELS)
            sdlmixer.Mix_ReserveChannels(MUSIC_CHANNELS)
        except Exception:
            pass
        if Sounds._loaded is None:         # once per run: a new game (R, checks) reuses them
            Sounds._loaded = {}
            for path in sorted(SOUNDS.glob("*.wav")):
                try:
                    Sounds._loaded[path.stem] = pico2d.load_wav(str(path))
                except Exception:          # no audio device: play silently
                    pass
        self.wavs = dict(Sounds._loaded)
        self.rng = random.Random(1201)     # 자기 운: 게임 쪽 random 순서를 바꾸지 않게
        self.family = {}                   # base -> [버전 이름]
        self.picked = {}                   # base -> 마지막에 고른 버전
        for n in sorted(self.wavs):
            m = VARIANT.match(n)
            if m and (n.startswith("shot") or "__" in n):
                self.family.setdefault(m.group(1), []).append(n)
        for base, names in self.family.items():
            if base in self.wavs and base != "shot":   # 예전 shot.wav는 새 3층 총소리와 섞지 않음
                names.insert(0, base)

    def pick(self, name):
        """A version of `name`, never the same one twice in a row (name itself if it has none)."""
        names = self.family.get(name)
        if not names:
            return name
        choice = self.rng.choice([n for n in names if n != self.picked.get(name)] or names)
        self.picked[name] = choice
        return choice

    def length(self, name):
        try:
            return self.wavs[name].wav.contents.alen / WAV_BYTES_PER_S
        except Exception:
            return 0.3

    def duck(self):
        """1, or DUCK_LEVEL while an important sound is on."""
        return DUCK_LEVEL if self.now < self.duck_until else 1.0

    def _drop(self, name, why):
        self.dropped.append((self.now, name, why))
        if len(self.dropped) > 400:
            del self.dropped[:200]

    def play(self, name, volume=1.0, at=None):
        self.played.append(name)
        if len(self.played) > 64:
            del self.played[:32]
        group = GROUP.get(name)
        pan = None
        if TIDY:
            j = JITTER.get(group, JITTER[None])
            volume *= 1 + self.rng.uniform(-j, j)
        if at is not None:
            dx, dy = at[0] - self.listener[0], at[1] - self.listener[1]
            reach = RANGE.get(group, HEAR_RANGE) if TIDY else HEAR_RANGE
            volume *= max(0.0, 1 - hypot(dx, dy) / reach) ** 1.5
            if TIDY:
                side = max(-1.0, min(1.0, dx / PAN_RANGE))
                pan = (round(255 - (255 - PAN_MIN) * max(0.0, side)), round(255 - (255 - PAN_MIN) * max(0.0, -side)))
        if volume <= 0.004:
            return self._drop(name, "far")
        if TIDY:
            if self.now - self.last.get(name, -9.0) < MERGE:
                return self._drop(name, "merge")
            if group is not None:
                self.active = [a for a in self.active if a[1] > self.now]
                if sum(1 for g, _ in self.active if g == group) >= LIMIT.get(group, 99):
                    return self._drop(name, "limit")
            if name in DUCK_BY and volume >= 0.3:
                self.duck_until = max(self.duck_until, self.now + DUCK_TIME * DUCK_BY[name])
            else:
                volume *= self.duck()
        level = min(1.0, volume) * self.trim.get(name, 1.0)
        self.last[name] = self.now
        real = name
        if TIDY:                           # 소음기 총(pistol_hero: "shot" 0.35)은 따로 만든 "퍽" 버전
            real = self.pick("shot_sil" if name == "shot" and volume < 0.5 and "shot_sil" in self.family else name)
            if real.startswith("shot_sil"):
                level = min(1.0, level * 2)
        wav = self.wavs.get(real)
        if group is not None:
            self.active.append((group, self.now + self.length(name)))
        self.log.append((self.now, name, level))
        self.real.append(real)              # 실제로 고른 버전 (log와 같은 순서)
        if len(self.real) > 2000:
            del self.real[:1000]
        if len(self.log) > 2000:
            del self.log[:1000]
            del self.real[:max(0, len(self.real) - len(self.log))]
        if wav is None or round(128 * gain("sfx") * level) <= 0:
            return
        channel = sdlmixer.Mix_PlayChannel(-1, wav.wav, 0)
        if channel >= 0:
            sdlmixer.Mix_Volume(channel, round(128 * gain("sfx") * level))
            if pan is not None:
                sdlmixer.Mix_SetPanning(channel, *pan)
            else:
                sdlmixer.Mix_SetPanning(channel, 255, 255)      # the channel may still lean from before

    def has(self, name):
        return name in self.wavs

    def loop_on(self, channel, name):
        """music.py: `name` over and over on its own reserved channel, silent until set."""
        wav = self.wavs.get(name)
        if wav is None:
            return False
        try:
            sdlmixer.Mix_PlayChannel(channel, wav.wav, -1)
            sdlmixer.Mix_Volume(channel, 0)
        except Exception:
            return False
        return True

    def set_channel(self, channel, share):
        try:
            sdlmixer.Mix_Volume(channel, round(128 * gain("music") * max(0.0, min(1.0, share))))
        except Exception:
            pass

    def loop(self, name, volume=1.0):
        """Play a background sound over and over (older games; the alley uses music.py)."""
        wav = self.wavs.get(name)
        if wav is None:
            return
        channel = sdlmixer.Mix_PlayChannel(-1, wav.wav, -1)
        if channel >= 0:
            sdlmixer.Mix_Volume(channel, round(128 * gain("music") * min(1.0, volume)))
            self.ambience = (channel, volume)

    def hush(self, share):
        """The quiet after a big fight: music.py turns the wind (and the rest) down by `share`."""
        self.hush_share = share
        if self.ambience is not None:
            channel, volume = self.ambience
            sdlmixer.Mix_Volume(channel, round(128 * gain("music") * min(1.0, volume * share)))
