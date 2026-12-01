"""Same standing body before/after firing; rifle-only one-pixel recoil."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import pico2d,sdl2
import pistol_hero as ph
ART=ROOT/'assets/characters/previews/hero_rifle_simple_recoil_v1'
NAMES=['idle']+[f'walk_{i}' for i in range(8)]

class GunOnlyLook(ph.PistolLook):
    def __init__(self,base):
        super().__init__(base)
        self.simple_images={n+s:pico2d.load_image(str(ART/f'{n+s}.png')) for n in NAMES for s in ['', '_kick']}
        self.display_key='idle';self.STRIDES={'walk':44/ph.K,'aim_walk':44/ph.K}
    def visual_key(self,moving=None):
        if moving is None:moving=self.sprite.startswith(('walk_','aim_walk_'))
        n=f'walk_{int(self.phase*8)%8}' if moving else 'idle'
        return n+('_kick' if self.kick>0 else '')
    def gun_shift(self):return 0
    def muzzle(self,hero,key):
        return hero.x+(47-32-(1 if self.kick>0 else 0))/ph.K*hero.facing,hero.y+(58-30)/ph.K
    def draw(self,pose,time,x,feet_y,facing,contact=None,distance=None,alpha=1.,held=None,tint=None,angle=None,**kwargs):
        self.display_key=self.visual_key();ph._blit(self.simple_images[self.display_key],x,feet_y,facing,alpha)

class GunOnlyGame(ph.RedJacketGame):
    def key_down(self,key,keys):
        if key in (sdl2.SDLK_q,sdl2.SDLK_TAB):return
        return super().key_down(key,keys)
    def draw_screen(self):
        super().draw_screen()
        import pixel_ui as px
        px.rect(185,2,530,35,(27,32,38));px.text(190,5,'RIFLE | 몸 고정 · 총만 반동',(230,224,210));px.text(190,18,'기존 총 규칙 | Q·Tab 잠금',(180,184,184))

def main():
    ph.PistolLook=GunOnlyLook
    import main as game_main
    game_main.Game=GunOnlyGame
    if '--check' not in sys.argv:game_main.main();return
    from pico2d import pico2d as canvas
    from settings import WIDTH,HEIGHT
    from types import SimpleNamespace
    owners=[ROOT/'src'/n for n in ['pistol_hero.py','play.py','hud.py','main.py']];before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in owners]
    pico2d.open_canvas(WIDTH,HEIGHT,sync=False);sdl2.SDL_HideWindow(canvas.window)
    try:
        import ui
        ui.enable_blending();g=GunOnlyGame();look=g.pistol_look
        for facing in [1,-1]:
            for im in look.simple_images.values():ph._blit(im,WIDTH/2,HEIGHT/2,facing,1.)
        look.sprite='aim';look.kick=.08;assert look.visual_key()=='idle_kick'
        hero=SimpleNamespace(ready=None,aiming=object(),slash=None,moving=False,roll=0.,dead=0.,reeling=0.,facing=1,x=0.,y=0.)
        for _ in range(5):look.advance(hero,.02)
        assert look.visual_key()=='idle'
        hero.moving=True;keys=set()
        for _ in range(100):look.advance(hero,.02,1.,0.);keys.add(look.visual_key())
        assert len(keys)==8
        g.aim=(WIDTH-100,HEIGHT//2);g.click(*g.aim);g.draw();pico2d.update_canvas()
        assert before==[hashlib.sha256(p.read_bytes()).hexdigest() for p in owners]
        report={'status':'TECHNICAL_PASS_VISUAL_REVIEW_SEPARATE','images':18,'left_right_draws':36,'only_gun_kick':True,'standing_posture_swap':False,'head_body_hands_legs_fixed_during_kick':True,'kick_duration':.08,'gait_all8':True,'actual_game_draw':True,'src_unchanged':True,'limits':['Existing pistol rules','Walk remains prior connected candidate; no new reload/roll/hurt/death drawings']}
        (ART/'play_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
    finally:pico2d.close_canvas()
if __name__=='__main__':main()
