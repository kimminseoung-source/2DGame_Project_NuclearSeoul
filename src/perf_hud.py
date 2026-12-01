"""F8 개발용 성능 표시 (2026-11-28 사용자 "지금은 개발모드니까 볼수있게하면 좋을꺼같아").
FPS, 프레임 시간(최근 1초 평균·최악), 업데이트·그리기 ms, 산 좀비 수 / 지금 상한. 기본 꺼짐.
main.py가 step()으로 한 프레임을 돌리며 시간을 잰다. 측정 근거: docs/plans/2026-11-28_좀비_성능측정.md"""
import time

import pico2d

import pixel_ui as px

WINDOW = 1.0          # s: averages / worst over this long
REFRESH = 0.25        # s between text updates (new text = new texture: not every frame)
BG = (14, 16, 20)
LIGHT = (226, 222, 200)
GREY = (150, 150, 140)
WARN = (230, 120, 90)
BUDGET = 1000 / 60    # ms: one frame at 60 FPS


class Meter:
    def __init__(self):
        self.samples = []      # (time, frame ms, update ms, draw ms)
        self.update_ms = self.draw_ms = 0.0
        self.lines = []
        self.refresh_in = 0.0

    def record(self, now, frame_ms):
        """Keep the last frames whose frame times add up to WINDOW (the game's own second)."""
        self.samples.append((now, frame_ms, self.update_ms, self.draw_ms))
        self.span = getattr(self, "span", 0.0) + frame_ms
        while len(self.samples) > 1 and self.span - self.samples[0][1] >= WINDOW * 1000:
            self.span -= self.samples.pop(0)[1]

    def stats(self):
        """{fps, frame_avg, frame_max, update_avg, draw_avg} over the last WINDOW s."""
        s = self.samples
        if not s:
            return {"fps": 0.0, "frame_avg": 0.0, "frame_max": 0.0, "update_avg": 0.0, "draw_avg": 0.0}
        n = len(s)
        frame_avg = sum(x[1] for x in s) / n
        return {"fps": 1000 / frame_avg if frame_avg > 0 else 0.0, "frame_avg": frame_avg,
                "frame_max": max(x[1] for x in s), "update_avg": sum(x[2] for x in s) / n,
                "draw_avg": sum(x[3] for x in s) / n}


def meter(game):
    m = getattr(game, "perf_meter", None)
    if m is None:
        m = game.perf_meter = Meter()
    return m


def step(game, dt, keys):
    """One frame of the main loop (update, clear, draw, show), timed. The meter is fed even when
    the display is off, so turning it on shows the last second at once."""
    m = meter(game)
    t0 = time.perf_counter()
    game.update(dt, keys)
    t1 = time.perf_counter()
    pico2d.clear_canvas()
    game.draw()
    t2 = time.perf_counter()
    m.update_ms, m.draw_ms = (t1 - t0) * 1000, (t2 - t1) * 1000
    m.record(t2, dt * 1000)
    pico2d.update_canvas()


def cap_now(game):
    sp = getattr(game, "spawner", None)
    if sp is None or not getattr(game, "trickle", False):
        return None
    import zombie_spawn                  # 2026-11-29: no ramp; CAP is the extras' cap
    return zombie_spawn.CAP + len(sp.placed)


def text_lines(game):
    st = meter(game).stats()
    alive = sum(z.alive for z in game.zombies)
    cap = cap_now(game)
    return [(f"FPS {st['fps']:.0f}", LIGHT),
            (f"프레임 {st['frame_avg']:.1f} / 최악 {st['frame_max']:.1f} ms",
             WARN if st["frame_max"] > BUDGET + 0.5 else LIGHT),
            (f"업데이트 {st['update_avg']:.2f} · 그리기 {st['draw_avg']:.2f} ms", GREY),
            (f"좀비 {alive}" + (f" / 상한 {cap}" if cap is not None else ""), GREY)]


def draw(game):
    """The box, top right under the goal note, when F8 turned it on."""
    if not getattr(game.dev, "perf", False):
        return
    m = meter(game)
    now = time.perf_counter()
    if not m.lines or now >= m.refresh_in:
        m.lines = text_lines(game)
        m.refresh_in = now + REFRESH
    w = max(px.width(s) for s, _ in m.lines) + 8
    l, t = 636 - w, 66                    # 2026-12-01: top right under the goal note (the body plate is top left)
    px.rect(l, t, l + w, t + 4 + 12 * len(m.lines), BG)
    for i, (s, colour) in enumerate(m.lines):
        px.text(l + 4, t + 2 + 12 * i, s, colour)
