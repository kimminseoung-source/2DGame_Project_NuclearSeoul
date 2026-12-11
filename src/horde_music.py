"""벌판 모드의 배경음: 시간이 갈수록, 몰릴수록, 보스가 나오면 층이 쌓인다 (2026-12-10 "사운드 업그레이드").

골목 모드의 music.py 는 "좀비가 나를 봤나"로 단계를 바꾸는데, 벌판은 늘 쫓기므로 그러면 내내 같다.
여기서는 같은 층 wav 를 쓰고 켜는 규칙만 다르다:
  처음: 바람 + 작은 북 -> 1분: 북이 커짐 -> 2분 반 또는 몰림: 저음 -> 7분 또는 크게 몰림: 높은 떨림
  보스: 전용 층(mus_boss) 추가 · 체력이 낮으면 심장 · 죽거나 이기면 서서히 꺼짐."""
import zombie_attacks
from math import hypot

import music
from settings import HERO_HP

BOSS_CHANNEL, BOSS_FILE, BOSS_TOP = 6, "mus_boss", 0.55
CLOSE = 140               # px: 이 안의 좀비 수가 "몰림"
CROWD_BASS, CROWD_HIGH = 6, 14


class HordeMusic(music.Music):
    def __init__(self, sounds):
        super().__init__(sounds)
        self.boss_vol = 0.0
        self.boss_on = music.ON and sounds.loop_on(BOSS_CHANNEL, BOSS_FILE)

    def update(self, dt, game):
        h = game.hero
        self.near = sum(z.alive and hypot(z.x - h.x, z.y - h.y) < CLOSE for z in game.zombies)
        self.stage = "end" if (h.dead or game.left or getattr(game, "won_in", None) is not None) else "combat"
        self.fade = 2.5
        self.step(dt, game)

    def targets(self, game):
        t = {k: 0.0 for k in music.LAYERS}
        if self.stage == "end":
            return t
        clock, boss = game.clock, game.spawner.boss
        boss = boss is not None and boss.alive
        t["wind"] = 0.35
        t["drum"] = 0.45 if clock < 60 else min(1.0, 0.7 + clock / 900)
        if clock >= 150 or self.near >= CROWD_BASS or boss:
            t["bass"] = 1.0
        if clock >= 420 or self.near >= CROWD_HIGH:
            t["high"] = 1.0
        low = (game.hero.hp <= zombie_attacks.LOW if zombie_attacks.ON         # 하트 1칸 남으면 심장 소리
               else game.hero.hp / HERO_HP < music.LOW_HP)
        if low:
            t["heart"] = 1.0
            t["drum"] *= 0.6
        return t

    def step(self, dt, game):
        super().step(dt, game)
        boss = game.spawner.boss
        want = 1.0 if self.stage == "combat" and boss is not None and boss.alive else 0.0
        self.boss_vol += max(-dt / 1.5, min(dt / 0.8, want - self.boss_vol))
        if self.boss_on:
            self.sounds.set_channel(BOSS_CHANNEL, self.boss_vol * BOSS_TOP * self.share)
