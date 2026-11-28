"""Sound effects (assets/sounds/, made by tools/sounds/make_sfx.py).

`play(name, volume, at)` plays one effect; with `at` (a position on the ground) it gets quieter
with distance from the listener (the hero), so an infected growling behind a wreck is still
heard - the sound is the clue for what the facing vision hides. Missing audio never stops the
game: if the device or a file is unavailable the call does nothing.
"""

from math import hypot

import pico2d
from sdl2 import sdlmixer

from settings import ROOT

SOUNDS = ROOT / "assets" / "sounds"
HEAR_RANGE = 420           # px: beyond this an effect at a position is silent
MASTER = 0.8


class Sounds:
    _loaded = None                         # name -> wav, loaded on the first Sounds()

    def __init__(self):
        self.wavs = {}
        self.listener = (0.0, 0.0)
        self.played = []            # the names played lately (checks read it; kept short)
        self.ambience = None        # (channel, volume) of the area's loop, for the hush after a fight
        try:
            sdlmixer.Mix_AllocateChannels(32)  # many short effects at once + the ambience loop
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

    def play(self, name, volume=1.0, at=None):
        self.played.append(name)
        if len(self.played) > 64:
            del self.played[:32]
        wav = self.wavs.get(name)
        if wav is None:
            return
        if at is not None:
            dist = hypot(at[0] - self.listener[0], at[1] - self.listener[1])
            volume *= max(0.0, 1 - dist / HEAR_RANGE) ** 1.5
        level = round(128 * MASTER * min(1.0, volume))
        if level <= 0:
            return
        channel = sdlmixer.Mix_PlayChannel(-1, wav.wav, 0)
        if channel >= 0:
            sdlmixer.Mix_Volume(channel, level)

    def has(self, name):
        return name in self.wavs

    def loop(self, name, volume=1.0):
        """Play a background sound over and over (the area's ambience)."""
        wav = self.wavs.get(name)
        if wav is None:
            return
        channel = sdlmixer.Mix_PlayChannel(-1, wav.wav, -1)
        if channel >= 0:
            sdlmixer.Mix_Volume(channel, round(128 * MASTER * min(1.0, volume)))
            self.ambience = (channel, volume)

    def hush(self, share):
        """The ambience at `share` of its own level (1 = as set; the quiet after a big fight)."""
        if self.ambience is None:
            return
        channel, volume = self.ambience
        sdlmixer.Mix_Volume(channel, round(128 * MASTER * min(1.0, volume * share)))
