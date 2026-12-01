"""Connected rifle-only full-frame play trial; no sword compositing or region recoil."""
from pathlib import Path
from types import SimpleNamespace
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import pico2d,sdl2
import pistol_hero as ph
ART=ROOT/'assets/characters/previews/hero_original_rifle_connected_v1'
NAMES=['idle','raise','aim','recoil','recover']+[f'walk_{i}' for i in range(8)]
TITLE='부산까지 · RIFLE CONNECTED · 전신 라이플 시험'

class ConnectedLook(ph.PistolLook):
    def __init__(self,base):
        super().__init__(base)
        self.rifle_images={n:pico2d.load_image(str(ART/f'{n}.png')) for n in NAMES}
        self.display_key='idle'
        self.STRIDES={'walk':44/ph.K,'aim_walk':44/ph.K}
        from PIL import Image
        from statistics import median
        self.anchors={}
        for n in NAMES:
            im=Image.open(ART/f'{n}.png').convert('RGBA')
            occupied=[(x,y) for y in range(28,38) for x in range(64) if im.getpixel((x,y))[3]]
            mx=max(x for x,y in occupied);my=float(median(y for x,y in occupied if x==mx))
            self.anchors[n]=(mx,my)

    def visual_key(self,moving=None):
        if moving is None:moving=self.sprite.startswith(('walk_','aim_walk_'))
        if moving:return f'walk_{int(self.phase*8)%8}'
        if self.recoil>.055:return 'recoil'
        if self.recoil>0:return 'recover'
        return 'aim' if self.raise_amount>=.88 else 'raise' if self.raise_amount>.12 else 'idle'

    def gun_shift(self):return 0

    def muzzle(self,hero,key):
        n=self.visual_key(bool(hero.moving and hero.roll<=0))
        x,y=self.anchors[n]
        return hero.x+(x-32)/ph.K*hero.facing,hero.y+(58-y)/ph.K

    def draw(self,pose,time,x,feet_y,facing,contact=None,distance=None,alpha=1.,held=None,tint=None,angle=None,**kwargs):
        self.display_key=self.visual_key()
        # One complete connected sprite, no rectangles/foreign lower body.
        ph._blit(self.rifle_images[self.display_key],x,feet_y,facing,alpha)

class ConnectedGame(ph.RedJacketGame):
    def key_down(self,key,keys):
        if key in (sdl2.SDLK_q,sdl2.SDLK_TAB):return
        return super().key_down(key,keys)

    def draw_screen(self):
        super().draw_screen()
        import pixel_ui as px
        px.rect(185,2,530,35,(27,32,38))
        px.text(190,5,'RIFLE CONNECTED | 전신 보행·사격',(230,224,210))
        px.text(190,18,'고개 고정 | 기존 총 규칙 | Q·Tab 잠금',(180,184,184))

def main():
    owners=[ROOT/'src'/n for n in ['pistol_hero.py','play.py','hud.py','weapons.py','main.py']]
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in owners}
    ph.PistolLook=ConnectedLook
    import main as game_main
    game_main.Game=ConnectedGame
    if '--check' not in sys.argv:
        game_main.main();return
    from pico2d import pico2d as canvas
    from settings import WIDTH,HEIGHT
    pico2d.open_canvas(WIDTH,HEIGHT,sync=False);sdl2.SDL_HideWindow(canvas.window)
    try:
        import ui
        ui.enable_blending();game=ConnectedGame();look=game.pistol_look
        assert isinstance(look,ConnectedLook)
        for facing in [1,-1]:
            for n in NAMES:ph._blit(look.rifle_images[n],WIDTH/2,HEIGHT/2,facing,1.)
        h=SimpleNamespace(ready=None,aiming=object(),slash=None,moving=False,roll=0.,dead=0.,reeling=0.,facing=1,x=0.,y=0.)
        look.reset();up=[]
        for _ in range(10):look.advance(h,.02);up.append(look.visual_key())
        assert up[-1]=='aim' and 'raise' in up
        h.slash={'weapon':{'shot':True},'hit':True};keys=[]
        for _ in range(9):look.advance(h,.02);keys.append(look.visual_key())
        assert 'recoil' in keys and 'recover' in keys and keys[-1]=='aim'
        h.moving=True;seen=set();phases=[]
        for _ in range(100):
            look.advance(h,.02,1.,0.);look.draw('walk',0,WIDTH/2,HEIGHT/2,1);seen.add(look.display_key);phases.append(look.phase)
        assert len(seen)==8 and len(set(phases))==100
        # Real game firing path, animation hook and drawing both directions.
        game.aim=(WIDTH-100,HEIGHT//2);game.click(*game.aim)
        game.draw();pico2d.update_canvas()
        unchanged=all(hashlib.sha256(p.read_bytes()).hexdigest()==before[str(p)] for p in owners);assert unchanged
        report={'status':'TECHNICAL_PASS_USER_PLAY_REVIEW_PENDING','full_rifle_frames':13,'left_right_draws':26,'raising_keys':up,'shot_keys':keys,'all8_walk_keys_drawn':True,'moving_phase_continues':True,'src_unchanged':unchanged,'sword_body_compositing':False,'rectangular_recoil':False,'head_fixed':True,'actual_game_fire_draw':True,'limits':['Moving shots keep complete gait frames; no dedicated moving recoil frames yet','Reload/roll/hurt/death-specific new sprites not included','Existing pistol damage/ammo rules; stride is an estimate; physical foot plant/user approval pending']}
        (ART/'play_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
    finally:pico2d.close_canvas()

if __name__=='__main__':main()
