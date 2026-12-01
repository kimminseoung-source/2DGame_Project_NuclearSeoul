"""상황별 배경음 (2026-11-29, docs/plans/2026-11-29_상황별_배경음.md).

단계: 조용함 → 긴장(좀비가 발견, 아직 멂) → 전투(쫓아와 가까움, 또는 가까운 좀비 COMBAT_CROWD+)
→ 끝(쫓던 좀비가 다 죽거나 놓침: END_FADE초 서서히 꺼짐 + END_SILENCE초 정적) → 조용함.
마지막 좀비를 잡으면 KILL_FADE초로 빠르게 꺼진다. 올라갈 때는 RAISE_HOLD초, 내려갈 때는
COMBAT_HOLD / TENSE_HOLD초 조건이 이어져야 바뀐다(왔다 갔다 하지 않게).

층: 같은 길이·같은 박자의 반복 wav(tools/sounds/make_music.py)를 각자 채널에서 동시에 틀고
(어긋나지 않게 한 번에 시작) 채널 볼륨만 바꿔 섞는다(SDL_mixer Mix_Volume). 층마다 볼륨은
FADE_UP / FADE_DOWN초에 걸쳐 목표로 움직인다(뚝 끊김 없음).
체력이 LOW_HP 아래면 북·저음 대신 고음을 깎은 mus_muffled로 바꾸고 전체를 LOW_HP_LEVEL로,
심장을 크게. 손맛 ⑦(큰 싸움 뒤 정적)은 sounds.hush_share로 들어와 같은 볼륨 계산에서 곱해진다.
"""

import random
from math import hypot

from settings import HERO_HP

ON = True
# 층: 이름 -> (채널, 파일, 최대 볼륨)
LAYERS = {"wind": (0, "mus_wind", .40), "heart": (1, "mus_heart", .55), "drum": (2, "mus_drum", .50),
          "bass": (3, "mus_bass", .40), "high": (4, "mus_high", .22), "muffled": (5, "mus_muffled", .45)}
WIND_FILE = "ai_wind_ruins"         # 있으면 바람은 이것(전과 같은 소리)
HUNT = ("chase", "poised", "windup", "strike", "recover")
WATCH = ("alert", "search", "rise")
NEAR = 230               # px: "가까운" 좀비
COMBAT_DIST = 360        # px: 쫓는 좀비가 이 안이면 전투
COMBAT_CROWD = 3         # 가까운 좀비가 이만큼이면 쫓지 않아도 전투
LAYER_AT = {"drum": 1, "bass": 2, "high": 4}    # 가까운 좀비 수 -> 층 더함
RAISE_HOLD = 0.25        # s: 위 단계 조건이 이만큼 이어지면 올라감
COMBAT_HOLD = 2.0        # s: 전투 조건이 이만큼 없으면 끝
TENSE_HOLD = 3.0         # s: 긴장 조건이 이만큼 없으면 조용함
END_FADE, END_SILENCE = 3.5, 1.5
KILL_FADE = 1.0          # s: 마지막 좀비를 잡았을 때
KILL_RECENT = 0.6        # s: 이 안의 처치가 "마지막 처치"
FADE_UP, FADE_DOWN = 0.8, 1.6     # s: 층 볼륨 0 -> 1, 1 -> 0
LOW_HP, LOW_HP_LEVEL = 0.35, 0.65
TARGET = {   # 단계 -> 층 목표(전투 층은 LAYER_AT으로 따로)
    "quiet": {"wind": 1.0},
    "tense": {"wind": .6, "heart": .8},
    "combat": {"wind": .3, "heart": .5},
    "end": {},
}
# 2026-12-01 소리 다이나믹: 단계 진입 신호(효과음 채널, 한 번), 전투가 길어지면 층이 쌓임
STING = {"tense": ("sting_tense", .5), "combat": ("sting_combat", .7), "end": ("sting_end", .45)}
STING_GAP = 4.0          # s: 같은 신호끼리 최소 간격(왔다 갔다 할 때 겹치지 않게)
BUILD_AT = {"bass": 2.5}  # 높은 음은 가까운 좀비 수로만   # s: 전투가 이만큼 이어지면 그 층을 더함
SIREN_EVERY = (30, 50)   # s: 조용할 때만 먼 사이렌
SCREAM_EVERY = (55, 90)  # s: 조용할 때만 먼 비명(아주 작게)


class Music:
    def __init__(self, sounds):
        self.sounds = sounds
        self.rng = random.Random(29)   # 자기 운: 게임 쪽 random 순서를 바꾸지 않게
        self.stage, self.since = "quiet", 0.0
        self.vol = {k: 0.0 for k in LAYERS}
        self.vol["wind"] = 1.0
        self.raw_for = {"combat": 0.0, "tense": 0.0}    # s the raw condition has held
        self.off_for = {"combat": 0.0, "tense": 0.0}    # s it has been missing
        self.fade = END_FADE
        self.near = 0
        self.log = []            # (clock, stage) at each change
        self.siren_in = self.rng.uniform(*SIREN_EVERY)
        self.scream_in = self.rng.uniform(*SCREAM_EVERY)
        self.sting_at = {}
        self.combat_for = 0.0
        self.stings = []         # (clock, name) 실제 낸 신호 (점검용)
        self.on = {}
        if ON:
            for k, (ch, name, _) in LAYERS.items():
                if k == "wind" and sounds.has(WIND_FILE):
                    name = WIND_FILE
                self.on[k] = sounds.loop_on(ch, name)
        self.apply(1.0)

    # --- 단계 -------------------------------------------------------------------------------
    def sense(self, game):
        h = game.hero
        near = hunt_close = 0
        watching = False
        for z in game.zombies:
            if not z.alive:
                continue
            d = hypot(z.x - h.x, z.y - h.y)
            if z.state in HUNT:
                watching = True
                if d <= COMBAT_DIST:
                    hunt_close += 1
                if d <= NEAR:
                    near += 1
            elif z.state in WATCH:
                watching = True
                if d <= NEAR:
                    near += 1
        self.near = near
        combat = hunt_close > 0 or near >= COMBAT_CROWD
        return combat, watching or combat

    def go(self, stage, clock, fade=END_FADE):
        if stage != self.stage:
            self.stage, self.since, self.fade = stage, clock, fade
            self.log.append((round(clock, 3), stage))
            name, vol = STING.get(stage, (None, 0))
            if name and self.sounds.has(name) and clock - self.sting_at.get(name, -9.0) >= STING_GAP:
                self.sounds.play(name, vol)
                self.sting_at[name] = clock
                self.stings.append((round(clock, 3), name))

    def update(self, dt, game):
        clock = game.clock
        combat, tense = self.sense(game)
        for key, now in (("combat", combat), ("tense", tense)):
            self.raw_for[key] = self.raw_for[key] + dt if now else 0.0
            self.off_for[key] = 0.0 if now else self.off_for[key] + dt
        hero_dead = bool(getattr(game.hero, "dead", 0))
        st = self.stage
        if combat and self.raw_for["combat"] >= RAISE_HOLD and not hero_dead:
            self.go("combat", clock)
        elif st == "combat":
            kills = getattr(game, "kill_times", None)
            last_kill = kills and clock - kills[-1] <= KILL_RECENT
            if not tense and last_kill:
                self.go("end", clock, KILL_FADE)                  # 마지막 좀비를 잡음: 빠르게
            elif self.off_for["combat"] >= COMBAT_HOLD or hero_dead:
                self.go("end", clock, END_FADE)
        elif st == "end":
            if clock - self.since >= self.fade + END_SILENCE:
                self.go("tense" if tense else "quiet", clock)
        elif st == "tense":
            if self.off_for["tense"] >= TENSE_HOLD:
                self.go("quiet", clock)
        elif st == "quiet" and tense and self.raw_for["tense"] >= RAISE_HOLD:
            self.go("tense", clock)
        self.step(dt, game)
        self.extras(dt)

    # --- 층 --------------------------------------------------------------------------------
    def targets(self, game):
        t = {k: 0.0 for k in LAYERS}
        t.update(TARGET[self.stage])
        if self.stage == "combat":
            for k, n in LAYER_AT.items():
                built = k in BUILD_AT and self.combat_for >= BUILD_AT[k]
                if self.near >= n or (k == "drum") or built:
                    t[k] = 1.0
        hp = max(0.0, game.hero.hp / HERO_HP)
        if hp < LOW_HP and self.stage in ("tense", "combat"):
            m = 1.0
            t["muffled"] = max(t["drum"], t["bass"])
            t["drum"] = t["bass"] = 0.0
            t["high"] *= 0.3
            t["heart"] = 1.0 / LOW_HP_LEVEL                     # 먹먹한 가운데 심장만 크게
            for k in t:
                t[k] *= LOW_HP_LEVEL * m
        return t

    def step(self, dt, game):
        self.combat_for = self.combat_for + dt if self.stage == "combat" else 0.0
        t = self.targets(game)
        down = self.fade if self.stage == "end" else FADE_DOWN
        for k in LAYERS:
            v = self.vol[k]
            if t[k] > v:
                v = min(t[k], v + dt / FADE_UP)
            else:
                v = max(t[k], v - dt / down)
            self.vol[k] = v
        self.apply(self.sounds.duck() * getattr(self.sounds, "hush_share", 1.0))

    def apply(self, share):
        self.share = share
        for k, (ch, _, top) in LAYERS.items():
            if self.on.get(k):
                self.sounds.set_channel(ch, self.vol[k] * top * share)

    def level(self, k):
        """The layer's channel level now, 0..1 of full (checks)."""
        return self.vol[k] * LAYERS[k][2] * self.share

    def extras(self, dt):
        if self.stage != "quiet":
            return
        self.siren_in -= dt
        if self.siren_in <= 0:
            self.sounds.play("ai_siren_far", 0.25)
            self.siren_in = self.rng.uniform(*SIREN_EVERY)
        self.scream_in -= dt
        if self.scream_in <= 0:
            self.sounds.play("ai_infected_scream_far" if self.sounds.has("ai_infected_scream_far")
                             else "ai_infected_scream", 0.12)
            self.scream_in = self.rng.uniform(*SCREAM_EVERY)
