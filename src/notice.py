"""알림 쪽지 (설계도 UI_DESIGN_SPEC 5-6, 2026-12-02): a small note at the top centre.

- Only two: a big horde coming (the director enters "peak") -> "무리가 다가온다",
  the sun going down (the clock enters "저녁") -> "해가 진다".
- It slides down from above, stays, and is gone SHOW s after it came. One at a time: a new one
  replaces the old. The same one is not shown again within AGAIN s.
- A short radio "치직" (assets/sounds/radio_chirp.wav, tools/sounds/make_sfx.py) at VOLUME.
"""

SHOW = 2.5          # s the note is up (slide in included)
SLIDE = 0.25        # s to slide down from above (and back up at the end)
AGAIN = 30.0        # s before the same note may come again
VOLUME = 0.5        # the chirp, effect scale
TEXTS = {"horde": "무리가 다가온다", "dusk": "해가 진다"}
W, H, TOP = 140, 22, 6   # canvas px (640 x 360): the note's size and where it rests


class Notices:
    def __init__(self):
        self.t = 0.0                 # own clock (world time)
        self.current = None          # [kind, started_at]
        self.last = {}               # kind -> t it was last shown
        self.shown = []              # (t, kind) every note that came (checks read it)
        self._state = None
        self._day = None

    def show(self, kind, game=None):
        """Put up `kind` unless the same one came within AGAIN s. True when shown."""
        if kind in self.last and self.t - self.last[kind] < AGAIN:
            return False
        self.current = [kind, self.t]          # one at a time: the old one goes
        self.last[kind] = self.t
        self.shown.append((self.t, kind))
        snd = getattr(game, "sounds", None)
        if snd is not None and snd.has("radio_chirp"):
            snd.play("radio_chirp", VOLUME)
        return True

    def update(self, dt, game):
        self.t += dt
        state = getattr(game.director, "state", None)
        if state == "peak" and self._state not in (None, "peak"):
            self.show("horde", game)
        self._state = state
        day = game.daylight.name
        if day == "저녁" and self._day not in (None, "저녁"):
            self.show("dusk", game)
        self._day = day
        if self.current and self.t - self.current[1] >= SHOW:
            self.current = None

    def offset(self):
        """How far above its resting place the note is now (canvas px), None when none."""
        if not self.current:
            return None
        age = self.t - self.current[1]
        k = min(1.0, age / SLIDE, (SHOW - age) / SLIDE)
        k = max(0.0, k)
        k = 1 - (1 - k) ** 2                    # ease out
        return round((1 - k) * (TOP + H + 2))

    def draw(self):
        off = self.offset()
        if off is None:
            return
        import pixel_ui as px
        import ui
        l, t = 320 - W // 2, TOP - off
        ui.frame9(l, t, l + W - 1, t + H - 1, "note")
        px.text(320, t + 5, TEXTS[self.current[0]], (40, 30, 24), anchor="m", outline=False)


def update(game, dt):
    n = getattr(game, "notices", None)
    if n is None:
        n = game.notices = Notices()
    n.update(dt, game)


def draw(game):
    n = getattr(game, "notices", None)
    if n is not None:
        n.draw()
