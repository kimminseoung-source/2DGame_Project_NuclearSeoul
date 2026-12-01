"""라이플 좌우 그림(2026-12-01 사용자 승인, `hero_rifle_lr_v1`)을 기본 주인공에 쓰는 Look.

`PistolLook`의 동작 규칙(걷기 위상·반동 시간·조준 올림)을 그대로 쓰고 그림과 총구만 바꾼다.
- 정지: 조준 1장. 쏜 직후(kick/recoil 동안): 반동 1장(fire/01) 뒤 조준으로 복귀.
- 이동: 걷기 8키를 거리 비례로 계속 재생(이동 사격 때도 다리를 멈추지 않는다).
- 왼쪽은 오른쪽 그림의 좌우 반전(사용자가 게임적 허용으로 승인).
- 총구: 각 96칸 그림의 총열 끝(위쪽 20~39줄에서 가장 오른쪽 불투명 칸)을 읽어 둔다.
  고정 원점(48, 82), 배율 (37/K)/67 - 몸 크기 37px 기준. 참고 실행판 `tools/run_rifle_lr_game.py`와 같은 값.
- 피격/쓰러짐은 아직 라이플 그림이 없어 권총 그림으로 대신한다.
"""
import pico2d
from PIL import Image

from settings import ROOT

ART = ROOT / "assets/characters/previews/hero_rifle_lr_v1"
STATES = (("aim", 1), ("walk", 8), ("fire", 3))
ORIGIN = (48, 82)                  # 그림 칸에서 발 아래 고정점
FALLBACK = ("fall", "down", "hurt")


def make_rifle_look(PistolLook, K):
    """PistolLook을 이어받은 라이플 Look 클래스를 만든다(pistol_hero를 거꾸로 import하지 않으려고)."""

    class RifleLook(PistolLook):
        WALK_KEYS = 8

        def __init__(self, base):
            super().__init__(base)
            self.scale = (37 / K) / 67
            self.STRIDES = {"walk": 24 / K, "aim_walk": 24 / K}     # 시험 보정값(완전 발 고정은 아님)
            self.rifle, self.points = {}, {}
            for side in ("right", "left"):
                for state, count in STATES:
                    for i in range(count):
                        path = ART / side / state / f"{i:02d}.png"
                        self.rifle[(side, state, i)] = pico2d.load_image(str(path))
                        if side == "right":
                            self.points[(state, i)] = _barrel_tip(path)
            self.display_key = ("right", "aim", 0)

        def visual(self, side=1):
            facing = "right" if side > 0 else "left"
            if self.was_moving:
                return facing, "walk", int(self.phase * 8) % 8
            if self.kick > 0 or self.recoil > .035:
                return facing, "fire", 1
            return facing, "aim", 0

        def gun_shift(self):
            return 0

        def _at(self, hero, state, i):
            px, py = self.points[(state, i)]
            return (hero.x + (px - ORIGIN[0]) * self.scale * hero.facing,
                    hero.y + (ORIGIN[1] - py) * self.scale)

        def muzzle(self, hero, key=None):
            _, state, i = self.visual(hero.facing)
            return self._at(hero, state, i)

        def firing_muzzle(self, hero):
            # 이동 사격은 지금 보이는 걸음 그림의 총구, 정지 사격은 반동 그림의 총구.
            if hero.moving:
                return self._at(hero, "walk", int(self.phase * 8) % 8)
            return self._at(hero, "fire", 1)

        def draw(self, pose, time, x, feet_y, facing, contact=None, distance=None, alpha=1., held=None,
                 tint=None, angle=None, **kwargs):
            if self.sprite in FALLBACK:
                return super().draw(pose, time, x, feet_y, facing, contact, distance, alpha, held,
                                    tint, angle, **kwargs)
            self.display_key = self.visual(facing)
            im = self.rifle[self.display_key]
            size = 96 * self.scale
            im.opacify(alpha)
            try:
                im.draw(x, feet_y + (ORIGIN[1] - 48) * self.scale, size, size)
            finally:
                im.opacify(1.)
            return None

    return RifleLook


def _barrel_tip(path):
    with Image.open(path) as im:
        im = im.convert("RGBA")
        pixels = [(x, y) for y in range(20, 40) for x in range(96) if im.getpixel((x, y))[3]]
    mx = max(x for x, _ in pixels)
    ys = [y for x, y in pixels if x == mx]
    return mx + 1., sum(ys) / len(ys) + .5
