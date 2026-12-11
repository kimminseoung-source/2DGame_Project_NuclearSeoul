"""시작·일시정지·결과 화면, 상호작용 꼬리표, 처음 키 안내 (2026-12-01, UI_DESIGN_SPEC 5-3·5-4·5-5·5-7·5-8).

The game itself (play.Game / pistol_hero.RedJacketGame) knows nothing of these screens: the App
holds the game and decides each frame whether the world runs (playing), waits (paused, the result
paper is down, the title) and what is laid over it. Everything is drawn on the 640 x 360 pixel
canvas (pixel_ui) through ui.frame9, so GPT's drawn frames replace the stand-ins without code changes.

- 시작 화면: dark screen + 「부산까지」 + 시작 / 설정 / 나가기. 시작 -> "치직… 부산까지" -> the game.
  BUSAN_SKIP_TITLE=1 (or App(skip_title=True)) starts straight in the game (checks, trials).
- 일시정지 (Esc): the world stops; 이어하기 / 설정 / 처음으로. 설정: 소리 3줄 + 화면 흔들림.
- 결과 (죽음): the screen goes red-dark over RESULT_FADE s, a sheet of paper is laid down, its lines
  are written RESULT_LINE_GAP s apart; 다시 (R too) / 처음으로.
- 꼬리표: over the nearest thing F works on, "F 줍기" and so on; fades out over TAG_FADE s.
- 처음 키 안내: the first run's first GUIDE_TIME s, bottom left; a line goes once its key is used.
"""

import os
from math import hypot, sin

import pico2d
import sdl2
from pico2d import pico2d as canvas

import hud
import perf_hud
import pixel_ui as px
import play
import sound
import supplies as supply_rules
import ui
import user_data
from settings import DOT, HEIGHT, WIDTH

DEATH_SLOW = 0.3          # 2026-12-02 죽을 때 슬로모션: game speed
DEATH_SLOW_TIME = 0.5     # s (real) of slow motion after the death
TITLE_BG = os.path.join(os.path.dirname(__file__), "..", "assets", "ui", "title_bg.png")
_title_bg = []
RESULT_FADE = 1.4          # s: the screen goes red-dark after the death
HORDE_FADE, HORDE_FREEZE = 0.8, 0.12     # 벌판: 이 초 동안 거의 멈췄다가 결과표 (세상이 도는 빠르기)
RESULT_LINE_GAP = 0.2      # s between the paper's lines
FADE_HALF = 0.25           # s: scene change darkens this long, then brightens as long (2026-12-02)
INTRO_TIME = 1.8           # s of "치직… 부산까지" before the game starts
TAG_FADE = 0.15            # s: the tag fades once nothing is near
GUIDE_TIME = 30.0          # s: the first-run key guide
VOL_STEP = 0.1

INK = (34, 32, 30)                     # spec 3: 종이 위 잉크 #22201E
PAPER = (230, 224, 210)
DIM = (150, 150, 140)
HOT = ui.HOT
BLOOD = (184, 57, 44)

GUIDE = (("move", "WASD 이동"), ("attack", "클릭 쏘기"), ("aim", "우클릭 정밀 조준"), ("reload", "R 장전"),
         ("swap", "Q 무기 바꾸기"), ("rounds", "E 탄"), ("use", "F 상호작용"), ("roll", "Space 구르기"))
GUIDE_KEYS = {sdl2.SDLK_w: "move", sdl2.SDLK_a: "move", sdl2.SDLK_s: "move", sdl2.SDLK_d: "move",
              sdl2.SDLK_r: "reload", sdl2.SDLK_q: "swap", sdl2.SDLK_e: "rounds", sdl2.SDLK_f: "use",
              sdl2.SDLK_SPACE: "roll"}

BOARD_W, BOARD_H = 120, 22             # a menu board (canvas px)

GOAL = "지하철 입구까지 살아서 가서, 부산행 기차에 타라"
HELP_GOAL = ("1. 왼쪽 위 화살표를 따라 지하철 입구로 간다",
             "2. 입구에서 F, 기차가 올 때까지 60초를 버틴다",
             "3. 좀비의 초록 결정을 모으면 레벨업, 숫자 1·2·3으로 카드를 고른다")
HELP_KEYS = (("WASD", "이동"), ("마우스 왼쪽", "쏘기 · 공격"), ("마우스 오른쪽", "정밀 조준"),
             ("R", "장전"), ("Space", "구르기 (잠깐 무적)"), ("Q", "총 / 칼 바꾸기"),
             ("F", "줍기 · 기차 기다리기"), ("E", "탄 종류 바꾸기"), ("1", "붕대 감기"),
             ("Tab", "배낭"), ("Esc", "멈춤"))
# 뱀서 모드 (horde.py, 2026-12-10)
HORDE_GOAL = "부산행 헬기가 올 때까지 10분을 버텨라"
HORDE_HELP_BIG = (("WASD", "이동"),
                  ("마우스", "총은 알아서 쏜다 · 누르면 직접 조준"),
                  ("Space", "구르기 (잠깐 무적)"))
HORDE_HELP_GOAL = ("직접 조준 중엔 세고 빠르게 쏘지만 걸음이 느려진다",
                   "파란 결정을 모아 강해지고, 10분 뒤 거대한 놈을 잡으면 헬기 탈출")
HORDE_HELP_KEYS = (("R", "장전"), ("E", "탄 종류 바꾸기"), ("휠 또는 + / -", "화면 확대·축소"),
                   ("카드 화면 T / X", "다시 뽑기 / 건너뛰기"), ("V / F11", "흔들림 / 전체 화면"), ("Esc", "멈춤"))
# 멈춤 화면 오른쪽의 조작 정리 (실제로 되는 키만)
PAUSE_KEYS = (("WASD", "이동"), ("자동", "가까운 적에게 사격"), ("왼쪽 누르기", "조준 (조준 중엔 느리게)"),
              ("Space", "구르기"), ("R", "장전"), ("E", "탄 종류 바꾸기"), ("휠 · + -", "확대·축소"),
              ("1 2 3", "레벨업 카드 고르기"), ("T / X", "카드 다시뽑기·건너뛰기"),
              ("V", "화면 흔들림"), ("F11", "전체 화면"), ("Esc", "이어하기"))
HORDE_CREDITS = ("효과음·음악: 직접 합성 · 글꼴 Galmuri (SIL OFL)",
                 "대학 과제 게임 · 전체 출처: docs/references/ASSETS.md")
CREDITS = ("지도 © OpenStreetMap contributors (ODbL) · 글꼴 Galmuri (SIL OFL)",
           "대학 과제 게임 · 전체 출처: docs/references/ASSETS.md")
# 첫 판 안내 (벌판 모드): (시작 뒤 몇 초에, 글자). 시작하고 10초 동안 한 번만.
HORDE_TIPS = ((0.5, "WASD 이동 · Space 구르기 · Esc 조작법\n총은 알아서 쏜다 (누르면 직접 조준)"),)
TIP_TIME = 10.0


def set_fullscreen(on):
    """창 ↔ 전체 화면. 그림은 1280x720 비율을 지켜 늘리고, 마우스 좌표도 따라온다."""
    user_data.fullscreen = on
    sdl2.SDL_RenderSetLogicalSize(canvas.renderer, WIDTH, HEIGHT)
    sdl2.SDL_SetWindowFullscreen(canvas.window, sdl2.SDL_WINDOW_FULLSCREEN_DESKTOP if on else 0)


def boards(labels, top, x=320):
    """[(label, (l, t, r, b))] for a column of menu boards centred on x."""
    out = []
    for i, label in enumerate(labels):
        t = top + i * (BOARD_H + 6)
        out.append((label, (x - BOARD_W // 2, t, x + BOARD_W // 2, t + BOARD_H)))
    return out


def inside(rect, cx, cy):
    l, t, r, b = rect
    return l <= cx <= r and t <= cy <= b


def draw_boards(items, hover, pressed=None, clock=0.0):
    """Wooden boards: the hovered one shakes a little with the accent edge, a pressed one sits 1 px down."""
    for label, (l, t, r, b) in items:
        hot = label == hover
        dx = round(sin(clock * 30)) if hot else 0       # 올리면 판이 살짝 흔들림
        dy = 1 if label == pressed else 0               # 누르면 "탁"
        k = 2 if hot and label != pressed else 0        # 올리면 살짝 커진다
        ui.frame9(l + dx - k, t + dy - min(k, 1), r + dx + k, b + dy + min(k, 1), "board", hot=hot)
        px.text((l + r) // 2 + dx, t + 5 + dy, label, HOT if hot else PAPER, bold=True, anchor="m")


def head_rate(game):
    shots = getattr(game, "shots_fired", 0)
    return (getattr(game, "head_hits", 0) / shots) if shots else 0.0


def fitted_parts(game):
    """The names of the parts in the gun slots (growth.py 총 카드), in slot order."""
    grow = getattr(game, "growth", None)
    if grow is None:
        return []
    import growth
    return [growth.GUN_CARDS[k]["name"] for _, k in sorted(grow.slots.items(), key=lambda kv: [s for s, _ in growth.SLOTS].index(kv[0])) if k]


def _gun_cards():
    import growth
    return growth.GUN_CARDS


def horde_mode(game):
    return getattr(game, "horde", False)


def result_lines(game):
    """The result paper's lines (label, value), from the run that just ended (death or the train)."""
    won = game.left and not game.hero.dead
    secs = int(game.clock if won else game.death_time)
    parts = fitted_parts(game)
    saved = [("함께 탄 사람", f"{sum(1 for s in game.people if s.alive)}/{len(game.people)}")] if won and game.people else []
    if horde_mode(game):
        grow = game.growth
        names = [f"{c['name']}" + (f" {grow.taken[k]}" if c.get("stat") and c["max"] > 1 else "")
                 for k, c in _gun_cards().items() if grow.taken.get(k) and k != "medkit"]
        cards = _gun_cards()
        best = sorted((k for k in cards if grow.taken.get(k) and k != "medkit"),
                      key=lambda k: ("needs" in cards[k], grow.taken[k]), reverse=True)[:2]
        import horde
        stage = game.might()
        out = [("버틴 시간", f"{secs // 60}분 {secs % 60:02d}초"), ("처치", f"{game.kills}"),
               ("무기", f"{horde.GUNS[stage][0]} {stage + 1}/5단계 · Lv{grow.level + 1}"),
               ("주요 강화", " · ".join(cards[k]["name"].replace(" ", "")[:5] for k in best) or "없음")]
        if game.missions.done:
            out.append(("완료한 임무", f"{game.missions.done}개"))
        out.append(("최고 기록", game.record()))
        return out
    return saved + [("버틴 시간", f"{secs // 60}분 {secs % 60:02d}초"),
            ("처치", f"{game.kills}"),
            ("머리 명중률", f"{round(head_rate(game) * 100)}% ({game.head_hits}/{game.shots_fired})"),
            ("끼운 부품", " · ".join(parts) if parts else "없음")]


class App:
    """The screens round one game. step(dt, keys) is one frame; event(e) takes one SDL event and
    returns False when the window should close."""

    def __init__(self, game, skip_title=None):
        play.RESULT_SCREEN = True              # the result paper takes the death (no auto restart)
        play.KEY_GUIDE = True                  # the key guide replaces the marks over the head
        self.game = game
        if skip_title is None:
            skip_title = os.environ.get("BUSAN_SKIP_TITLE") == "1"
        self.state = "play" if skip_title else "title"
        self.paused = False
        self.settings = False                  # the settings board (from the title or the pause)
        self.help = False                      # 조작법 (from the title or the pause)
        self.clock = 0.0
        self.intro = 0.0
        self.mouse = (0, 0)                    # canvas px
        self.pressed = None
        self.result_at = None                  # self.clock when the run ended (death or the train)
        self.won = False
        self.result_shown = None               # the lines, frozen when the paper is laid
        self.tag = None                        # [text, x, y, alpha]
        self.guide_on = not horde_mode(game)   # only the first run (뱀서 모드는 시작 알림이 대신한다)
        self.guide_t = 0.0
        self.guide_used = set()
        self.tips_on = horde_mode(game)        # 첫 판에만
        self.runs = 1 if skip_title else 0
        self.quit = False
        self.fade = None                       # [t, action to run at the dark middle]
        self.log = []                          # (clock, what) for the checks

    # ---- menus ----
    def title_boards(self):
        return boards(("시작", "조작법", "설정", "나가기"), 198)

    PAUSE_WIN = (56, 80, 584, 278)            # 벌판 모드: 정지 창 하나 (가운데). 위 줄 버튼, 아래 칸 조작법

    def pause_boards(self):
        labels = ("이어하기", "조작법", "설정", "처음으로", "게임 끄기")
        if not horde_mode(self.game):
            return boards(labels, 124)
        top = self.PAUSE_WIN[1] + 28
        return [(label, (320 + (i - 2) * 100 - 48, top, 320 + (i - 2) * 100 + 48, top + BOARD_H))
                for i, label in enumerate(labels)]

    def result_boards(self):
        return [(label, (x - 50, 288, x + 50, 288 + BOARD_H)) for label, x in (("다시", 256), ("처음으로", 384))]

    def settings_rows(self):
        """(key, label, (l, t, r, b)) of the settings board's rows."""
        rows = [("all", "전체 소리"), ("sfx", "효과음"), ("music", "배경음"), ("shake", "화면 흔들림"),
                ("full", "전체 화면"), ("back", "뒤로")]
        return [(k, label, (200, 116 + i * 23, 440, 116 + i * 23 + 20)) for i, (k, label) in enumerate(rows)]

    def value_text(self, key):
        if key == "shake":
            return "켜기" if play.SHAKE_ON else "끄기"
        if key == "full":
            return "켜기" if user_data.fullscreen else "끄기"
        if key == "back":
            return ""
        return f"{round(sound.VOL[key] * 100)}%"

    def change(self, key, step):
        if key == "shake":
            play.SHAKE_ON = not play.SHAKE_ON
        elif key == "full":
            set_fullscreen(not user_data.fullscreen)
        elif key in sound.VOL:
            sound.VOL[key] = round(max(0.0, min(1.0, sound.VOL[key] + step * VOL_STEP)), 2)
        elif key == "back":
            self.settings = False
        user_data.save()
        self.log.append((self.clock, f"setting {key}"))

    def hover(self):
        cx, cy = self.mouse
        if self.help:
            return None
        if self.settings:
            items = [(k, r) for k, _, r in self.settings_rows()]
        elif self.state == "title":
            items = self.title_boards()
        elif self.paused:
            items = self.pause_boards()
        elif self.result_shown is not None:
            items = self.result_boards()
        else:
            return None
        return next((label for label, r in items if inside(r, cx, cy)), None)

    def choose(self, label, step=1):
        """A board or row was clicked (or chosen with the keys)."""
        self.log.append((self.clock, f"choose {label}"))
        if label != "시작":                         # "시작"은 무전 소리가 있다
            self.game.sounds.play("pickup", 0.5)
        if self.settings:
            self.change(label, step)
            return
        if label == "시작":
            self.state, self.intro = "intro", 0.0
            snd = self.game.sounds
            snd.play("radio" if snd.has("radio") else "reload", 0.5)
        elif label == "설정":
            self.settings = True
        elif label == "조작법":
            self.help = True
        elif label in ("나가기", "게임 끄기"):
            self.quit = True
        elif label == "이어하기":
            self.paused = False
        elif label == "처음으로":
            self.paused = False
            self.start_fade(self.to_title)
        elif label == "다시":
            self.start_fade(self.new_run)

    def start_fade(self, action):
        """Darken FADE_HALF s, run `action` in the dark, brighten FADE_HALF s. One at a time."""
        if self.fade is None:
            self.fade = [0.0, action]
            self.log.append((self.clock, "fade"))

    def to_title(self):
        self.new_run()
        self.state = "title"

    def to_play(self):
        self.state = "play"
        self.new_run()

    def fade_alpha(self):
        if self.fade is None:
            return 0.0
        return max(0.0, 1 - abs(self.fade[0] - FADE_HALF) / FADE_HALF)

    def new_run(self):
        self.game.reset()
        self.result_at = self.result_shown = None
        self.tag = None
        if self.runs:                              # the key guide is the first run's only
            self.guide_on = False
            self.tips_on = False
        self.runs += 1

    # ---- input ----
    def key(self, key, keys=None):
        """One key press. Returns True when the screens took it (the game must not see it)."""
        g = self.game
        if key == sdl2.SDLK_F11:
            set_fullscreen(not user_data.fullscreen)
            user_data.save()
            return True
        if self.help:
            if key in (sdl2.SDLK_ESCAPE, sdl2.SDLK_RETURN, sdl2.SDLK_SPACE):
                self.help = False
            return True
        if self.settings:
            if key == sdl2.SDLK_ESCAPE:
                self.settings = False
            return True
        if self.state == "title":
            if key in (sdl2.SDLK_RETURN, sdl2.SDLK_SPACE):
                self.choose("시작")
            return True
        if self.state == "intro":
            return True
        if self.result_shown is not None or ((g.hero.dead or g.left) and self.result_at is not None):
            if key in (sdl2.SDLK_r, sdl2.SDLK_RETURN) and self.result_shown is not None:
                self.choose("다시")
            return True
        if key == sdl2.SDLK_ESCAPE:
            import dev_tools
            if dev_tools.cancel_typing(g):
                return True
            if g.bag_open:
                g.bag_open = False
                return True
            self.paused = not self.paused
            self.log.append((self.clock, "pause" if self.paused else "resume"))
            return True
        if self.paused:
            return True
        if self.guide_on and key in GUIDE_KEYS:
            self.guide_used.add(GUIDE_KEYS[key])
        return False

    def focus_lost(self):
        """다른 창으로 가면 저절로 멈춘다 (그동안 죽지 않게)."""
        g = self.game
        if self.world_runs() and self.result_at is None and not g.hero.dead:
            self.paused = True
            if getattr(g, "holding", False):
                g.set_aiming(False)
            self.log.append((self.clock, "pause (focus)"))

    def mouse_down(self, sx, sy, right=False):
        """A press on the screens' boards. True when taken."""
        self.mouse = px.to_canvas(sx, sy)
        if self.state == "intro":
            return True
        if self.help:
            self.help = False
            return True
        label = self.hover()
        blocking = self.settings or self.state == "title" or self.paused or self.result_shown is not None
        if label is not None:
            self.pressed = label
            self.choose(label, -1 if right else 1)
            return True
        if blocking:
            return True
        if self.guide_on:
            self.guide_used.add("aim" if right else "attack")
        return False

    def event(self, e, keys=None):
        """One SDL event for the screens. Returns (taken, keep_running)."""
        if e.type == sdl2.SDL_KEYDOWN:
            return self.key(e.key, keys), not self.quit
        if e.type == sdl2.SDL_MOUSEMOTION:
            before = self.hover()
            self.mouse = px.to_canvas(e.x, e.y)
            now = self.hover()
            if now is not None and now != before:      # 단추에 올리면 작은 소리
                self.game.sounds.play("grab", 0.25)
            return self.blocking(), True
        if e.type == sdl2.SDL_MOUSEBUTTONDOWN:
            return self.mouse_down(e.x, e.y, e.button == sdl2.SDL_BUTTON_RIGHT), not self.quit
        if e.type == sdl2.SDL_MOUSEBUTTONUP:
            self.pressed = None
            return self.blocking(), True
        if e.type == sdl2.SDL_MOUSEWHEEL:
            return self.blocking(), True
        return False, True

    def blocking(self):
        """The world takes no input (title, intro, pause, settings, the result paper)."""
        return (self.state != "play" or self.paused or self.settings or self.help
                or self.result_shown is not None)

    # ---- frame ----
    def world_runs(self):
        return (self.state == "play" and not self.paused and not self.settings and not self.help
                and self.result_shown is None)

    def update(self, dt, keys):
        g = self.game
        self.clock += dt
        if self.fade is not None:
            self.fade[0] += dt
            if self.fade[0] >= FADE_HALF and self.fade[1] is not None:
                action, self.fade[1] = self.fade[1], None
                action()
            if self.fade[0] >= 2 * FADE_HALF:
                self.fade = None
        if self.state == "intro":
            self.intro += dt
            if self.intro >= INTRO_TIME:
                self.start_fade(self.to_play)
            return
        if self.state != "play":
            return
        if (g.hero.dead or g.left) and self.result_at is None:
            self.result_at = self.clock
            self.won = not g.hero.dead
            if horde_mode(g):
                g.juice.combo_left = 0.0             # 결과 화면 뒤에 "연속 처치"가 남지 않게
            self.log.append((self.clock, "win" if self.won else "death"))
        if (self.result_at is not None and self.result_shown is None
                and self.clock - self.result_at >= (HORDE_FADE if horde_mode(g) else RESULT_FADE)):
            self.result_shown = result_lines(g)
            g.message = ""                           # 게임 중 안내 띠가 버튼과 겹치지 않게
            self.paper_at = self.clock
            self.log.append((self.clock, "result"))
        if self.world_runs():
            slow = self.result_at is not None and self.clock - self.result_at < DEATH_SLOW_TIME
            if horde_mode(g) and g.hero.dead and self.result_at is not None and self.clock - self.result_at < HORDE_FADE:
                g.update(dt * HORDE_FREEZE, keys)            # 쓰러진 순간을 잠깐 붙잡는다
            else:
                g.update(dt * DEATH_SLOW if slow else dt, keys)
            if self.guide_on and not g.hero.dead:
                self.guide_t += dt
                if g.used & {"pick"}:
                    self.guide_used.add("use")
                if self.guide_t >= GUIDE_TIME or all(k in self.guide_used for k, _ in GUIDE):
                    self.guide_on = False
            self.update_tag(dt)

    def step(self, dt, keys):
        """One frame: update, clear, draw, show - timed for F8 like perf_hud.step."""
        import time
        m = perf_hud.meter(self.game)
        t0 = time.perf_counter()
        self.update(dt, keys)
        t1 = time.perf_counter()
        pico2d.clear_canvas()
        self.draw()
        t2 = time.perf_counter()
        m.update_ms, m.draw_ms = (t1 - t0) * 1000, (t2 - t1) * 1000
        m.record(t2, dt * 1000)
        pico2d.update_canvas()

    # ---- the tag (5-7) ----
    def tag_target(self):
        """(text, world x, world y, share or None) of the nearest thing F works on now, or None."""
        g = self.game
        hero = g.hero
        if hero.dead or g.left or g.bag_open:
            return None
        if g.near_exit() and g.defense is None:
            import area
            l, b, r, t = area.EXIT
            return "F 기차 기다리기", (l + r) / 2, t + 10, None
        w = g.nearest_weapon()
        if w is not None:
            return "F 줍기", w[0], w[1] + 56, None
        item = supply_rules.nearest(g.supplies, hero.x, hero.y)
        if item is not None:
            if item.kind == "ammo":
                share = g.rummage[1] / supply_rules.RUMMAGE_TIME if g.rummage and g.rummage[0] is item else None
                return "F 뒤지기", item.x, item.y + 56, share
            return "F 줍기", item.x, item.y + 56, None
        return None

    def update_tag(self, dt):
        now = self.tag_target()
        if now is not None:
            self.tag = [*now, 1.0]
        elif self.tag is not None:
            self.tag[4] -= dt / TAG_FADE
            if self.tag[4] <= 0:
                self.tag = None

    def draw_tag(self):
        g = self.game
        if self.tag is None or not self.world_runs():
            return
        text, x, y, share, alpha = self.tag
        k = g.zoom * DOT
        cx = round((x - g.cam[0]) * k / px.K)
        cy = round((HEIGHT - (y - g.cam[1]) * k) / px.K)
        w = px.width(text, True) + 8
        l, t = cx - w // 2, cy - 18
        if alpha < 1:                                  # fading: only the outline is left for a moment
            px.frame(l, t, l + w, t + 14, (*PAPER, round(255 * alpha)))
            return
        ui.frame9(l, t, l + w, t + 14, "tag")
        px.text(cx, t + 1, text, INK, bold=True, anchor="m", outline=False)
        if share is not None:                          # rummaging: a small ring fills beside it
            hud.draw_ring(l + w + 9, t + 7, share, HOT)

    # ---- the key guide (5-8) ----
    def guide_lines(self):
        return [label for k, label in GUIDE if k not in self.guide_used]

    def draw_guide(self):
        if not self.guide_on or not self.world_runs():
            return
        lines = self.guide_lines()
        y = 300 - 12 * len(lines)
        for label in lines:
            px.text(8, y, label, (214, 208, 190))
            y += 12

    def tip(self):
        """지금 보일 첫 판 팁, 없으면 None."""
        g = self.game
        if not self.tips_on or not self.world_runs() or g.hero.dead or g.left:
            return None
        if g.growth is not None and g.growth.paused:        # 카드 고르는 중
            return None
        return next((text for at, text in HORDE_TIPS if at <= g.clock < at + TIP_TIME), None)

    def draw_tip(self):
        text = self.tip()
        if text is None or getattr(self.game, "ticker", None) is not None and self.game.ticker.now is not None:
            return                                  # 위쪽 띠는 한 번에 한 줄: 알림이 끝난 뒤에
        line = text.replace("\n", " · ")
        w = px.width(line) // 2 + 10
        ui.panel(320 - w, 43, 320 + w, 60)          # 위쪽 띠: 아래에서 오는 적을 안 가린다
        px.text(320, 46, line, PAPER, anchor="m")

    # ---- drawing ----
    def draw(self):
        g = self.game
        if self.state in ("title", "intro"):
            self.draw_title()
        else:
            self.draw_game()
        if self.help:
            self.draw_help()
        a = self.fade_alpha()
        if a > 0:
            px.rect(0, 0, 639, 359, (0, 0, 0, round(255 * a)))

    def draw_game(self):
        g = self.game
        g.menu_open = self.paused or self.settings     # 멈춘 화면에는 게임 알림을 안 겹친다
        g.draw()
        self.draw_tag()
        self.draw_guide()
        self.draw_tip()
        if self.result_at is not None:
            self.draw_result()
        if self.paused:
            self.draw_pause()
        if self.settings:
            self.draw_settings()

    def draw_title(self):
        px.rect(0, 0, 639, 359, (18, 20, 24))
        draw_title_bg()                                # assets/ui/title_bg.png when it exists
        for i in range(0, 360, 4):                     # a faint ash grain, drifting down
            y = (i + int(self.clock * 12)) % 360
            px.rect((i * 53) % 640, y, (i * 53) % 640, y, (60, 62, 66))
        if self.state == "intro":                      # 치직… 부산까지
            a = min(1.0, self.intro / 0.4)
            n = min(len("치직… 부산까지"), int(self.intro / (INTRO_TIME * 0.6) * 9) + 1)
            px.rect(0, 0, 639, 359, (6, 6, 8, round(200 * a)))
            jitter = 1 if int(self.clock * 20) % 3 == 0 else 0
            px.text(320 + jitter, 170, "치직… 부산까지"[:n], PAPER, bold=True, anchor="m")
            return
        px.text(320, 90, "부산까지", PAPER, bold=True, anchor="m", scale=4)
        px.rect(250, 150, 390, 150, (122, 96, 72))
        if not self.settings:
            goal = HORDE_GOAL if horde_mode(self.game) else GOAL
            w = px.width(goal, False) // 2 + 8
            ui.panel(320 - w, 161, 320 + w, 178)
            px.text(320, 164, goal, PAPER, anchor="m")
        if not self.settings:
            draw_boards(self.title_boards(), self.hover(), self.pressed, self.clock)
        else:
            self.draw_settings()

    def draw_pause(self):
        px.rect(0, 0, 639, 359, (8, 10, 12, 150))     # the game laid dark
        if self.settings:
            return
        horde = horde_mode(self.game)
        if horde:
            l, t, r, b = self.PAUSE_WIN
            ui.frame9(l, t, r, b, "cloth")
            px.text(320, t + 8, "멈춤", HOT, bold=True, anchor="m")
            draw_boards(self.pause_boards(), self.hover(), self.pressed, self.clock)
            self.draw_pause_keys()
            return
        ui.frame9(240, 94, 400, 268, "cloth")
        px.text(320, 102, "멈춤", HOT, bold=True, anchor="m")
        draw_boards(self.pause_boards(), self.hover(), self.pressed, self.clock)

    def draw_pause_keys(self):
        """같은 창 아래 칸: 조작법을 두 줄로."""
        l, t, r, _ = self.PAUSE_WIN
        y0 = t + 62
        px.rect(l + 14, y0, r - 14, y0, ui.UNI_EDGE)
        px.text(320, y0 + 6, "조작법", HOT, bold=True, anchor="m")
        half = (len(PAUSE_KEYS) + 1) // 2
        for i, (key, what) in enumerate(PAUSE_KEYS):
            col, row = divmod(i, half)
            x = l + 14 + col * 262
            y = y0 + 24 + row * 17
            px.text(x + 92, y, key, HOT, bold=True, anchor="r")
            px.text(x + 102, y, what, PAPER)

    def draw_settings(self):
        ui.frame9(184, 90, 456, 280, "cloth")
        px.text(320, 98, "설정", PAPER, bold=True, anchor="m")
        hover = self.hover()
        for key, label, (l, t, r, b) in self.settings_rows():
            hot = key == hover
            ui.frame9(l, t, r, b, "board", hot=hot)
            px.text(l + 8, t + 4, label, HOT if hot else PAPER)
            value = self.value_text(key)
            if key in sound.VOL:                        # a ticked bar for the level
                for i in range(10):
                    x = r - 104 + i * 6
                    px.rect(x, t + 7, x + 3, t + 12, HOT if i < round(sound.VOL[key] * 10) else (40, 44, 50))
                px.text(r - 8, t + 4, value, PAPER, anchor="r")
            elif value:
                px.text(r - 8, t + 4, value, PAPER, anchor="r")
        px.text(320, 262, "클릭 올리기 · 우클릭 내리기", DIM, anchor="m")

    def draw_help(self):
        px.rect(0, 0, 639, 359, (*ui.UNI_OUT, 255))
        ui.panel(20, 6, 619, 356)
        px.text(320, 14, "조작법", HOT, bold=True, anchor="m", scale=2)
        horde = horde_mode(self.game)
        if horde:
            for i, (key, what) in enumerate(HORDE_HELP_BIG):
                y = 52 + i * 34
                px.text(190, y, key, HOT, bold=True, anchor="r", scale=2)
                px.text(206, y, what, PAPER, bold=True, scale=2 if px.width(what, True) * 2 < 420 else 1)
            for i, line in enumerate(HORDE_HELP_GOAL):
                px.text(320, 154 + i * 15, line, PAPER, anchor="m")
        else:
            for i, line in enumerate(HELP_GOAL):
                px.text(320, 50 + i * 15, line, PAPER, anchor="m")
        for i, (key, what) in enumerate(HORDE_HELP_KEYS if horde else HELP_KEYS):
            y = (190 if horde else 108) + i * (18 if horde else 17)
            px.text(300, y, key, HOT, bold=True, anchor="r")
            px.text(318, y, what, PAPER)
        for i, line in enumerate(HORDE_CREDITS if horde else CREDITS):
            px.text(320, 306 + i * 13, line, DIM, anchor="m")
        px.text(320, 340, "클릭하거나 Esc를 누르면 닫힘", HOT, anchor="m")

    def draw_result(self):
        horde = horde_mode(self.game)
        k = min(1.0, (self.clock - self.result_at) / (HORDE_FADE if horde else RESULT_FADE))
        red = 85 if horde else 190
        shade = (8, 18, 34, round(215 * k)) if self.won else (60, 6, 6, round(red * k))
        px.rect(0, 0, 639, 359, shade)               # 천천히 어두워짐: 탈출은 푸르게, 죽음은 붉게
        if self.result_shown is None:
            return
        px.text(320, 14, "탈출 성공" if self.won else "사망", PAPER, bold=True, anchor="m", scale=2)
        escaped = "부산행 헬기에 올랐다" if horde_mode(self.game) else "부산행 기차에 올랐다"
        px.text(320, 48, escaped if self.won else self.game.death_cause, PAPER, anchor="m")
        since = self.clock - self.paper_at
        drop = max(0, round(30 * (1 - min(1.0, since / 0.25))))       # the paper is laid down
        l, t, r, b = 200, 70 + drop, 440, (200 if horde_mode(self.game) else 276) + drop
        gap = 22 if horde_mode(self.game) else 26
        if horde_mode(self.game):
            t = 66 + drop
            b = t + 38 + gap * len(self.result_shown) + 40           # 아래 줄: 마지막 총과 모은 강화
            ui.panel(l - 3, t - 3, r + 3, b + 3, hot=self.won)
        ink, soft = (PAPER, (190, 170, 140)) if ui.UNIFIED else (INK, (90, 80, 70))
        ui.frame9(l, t, r, b, "paper")
        px.text(320, t + 10, "기록", ink, bold=True, anchor="m", outline=False)
        px.rect(300, t + 25, 340, t + 25, BLOOD)
        for i, (label, value) in enumerate(self.result_shown):
            if since < 0.25 + RESULT_LINE_GAP * i:                    # 한 줄씩 0.2초 간격
                break
            y = t + 36 + i * gap
            px.text(l + 14, y, label, soft, outline=False)
            room = r - l - 28 - px.width(label) - 6
            while len(value) > 1 and px.width(value, True) > room:
                value = value[:-3] + ".."
            px.text(r - 14, y, value, ink, bold=True, anchor="r", outline=False)
        if horde_mode(self.game) and since >= 0.25 + RESULT_LINE_GAP * len(self.result_shown):
            self.draw_result_build(l, r, b - 36)
        if since >= 0.25 + RESULT_LINE_GAP * len(self.result_shown):
            draw_boards(self.result_boards(), self.hover(), self.pressed, self.clock)

    def draw_result_build(self, l, r, y):
        """결과표 맨 아래: 마지막에 든 총(크게)과 모은 강화 아이콘."""
        import growth
        g = self.game
        px.rect(l + 10, y - 3, r - 10, y - 3, ui.UNI_EDGE)
        hud.gun_icon(g.juice.might, l + 12, y + 5)
        for i, (key, n) in enumerate(g.build_list()[:7]):
            x = l + 66 + i * 24
            px.rect(x, y + 5, x + 21, y + 26, (18, 14, 12))
            px.frame(x, y + 5, x + 21, y + 26, (110, 90, 66))
            growth.icon(key, 24, x - 1, y + 4, 1)

    def lines_written(self):
        """How many of the result lines are on the paper now (checks)."""
        if self.result_shown is None:
            return 0
        since = self.clock - self.paper_at
        return sum(1 for i in range(len(self.result_shown)) if since >= 0.25 + RESULT_LINE_GAP * i)


def title_bg():
    """The drawn title background (GPT art), or None while assets/ui/title_bg.png is missing."""
    if not _title_bg:
        _title_bg.append(pico2d.load_image(TITLE_BG) if os.path.exists(TITLE_BG) else None)
    return _title_bg[0]


def draw_title_bg():
    """Whole-number scale to fit 1280 x 720, centred. Returns the scale, 0 when there is none."""
    img = title_bg()
    if img is None:
        return 0
    from settings import WIDTH
    k = max(1, min(WIDTH // img.w, HEIGHT // img.h))
    img.draw(WIDTH / 2, HEIGHT / 2, img.w * k, img.h * k)
    return k
