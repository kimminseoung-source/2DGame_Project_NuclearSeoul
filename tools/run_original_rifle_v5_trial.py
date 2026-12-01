"""Playable original-character rifle v5 pose trial. Leaves src unchanged."""
from pathlib import Path
from types import SimpleNamespace
import sys, json, hashlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import pico2d
import sdl2
import pistol_hero as ph

ART=ROOT/'assets/characters/previews/hero_original_rifle_shoulder_v5'
TRIAL=ART/'play_trial'
TITLE='부산까지 · RIFLE V5 · 고개 고정 / 권총식 사격 반응'
POSES={'idle':'idle','anticipate':'idle','raise':'raise','aim':'aim'}

def prepare():
    from PIL import Image
    TRIAL.mkdir(exist_ok=True)
    for name,file in POSES.items():
        upper=Image.open(ART/f'{file}.png').convert('RGBA')
        upper.save(TRIAL/f'{name}.png')
        for i in range(6):
            lower=Image.open(ROOT/f'assets/characters/previews/hero_redjacket_motion_v1/walk_{i}.png').convert('RGBA')
            frame=upper.copy()
            frame.paste(lower.crop((0,42,64,64)),(0,42))
            frame.save(TRIAL/f'{name}_walk_{i}.png')

class OriginalRifleLook(ph.PistolLook):
    def __init__(self,base):
        super().__init__(base)
        names=list(POSES)+[f'{n}_walk_{i}' for n in POSES for i in range(6)]
        self.trial_images={n:pico2d.load_image(str(TRIAL/f'{n}.png')) for n in names}
        self.display_key='idle'

    def reset(self):
        super().reset()
        self.pose_level=0.
        self.display_key='idle'

    def advance(self,hero,dt,dx=0.,dy=0.):
        super().advance(hero,dt,dx,dy)
        target=bool(hero.ready is not None or hero.aiming is not None or hero.slash or self.linger>0)
        self.pose_level=max(0.,min(1.,self.pose_level+(1 if target else -1)*max(dt,0.)/(.24 if target else .28)))

    def pose_key(self):
        return 'aim' if self.pose_level>=.75 else 'raise' if self.pose_level>=.33 else 'anticipate' if self.pose_level>.06 else 'idle'

    def gun_shift(self):
        # Reuse the existing pistol's local 1px / 80ms kick and dry-click response.
        return super().gun_shift()

    def muzzle(self,hero,key):
        # Pixel coordinates in these 64px sprites, mirrored around x32.
        y=29 if self.pose_key()=='aim' else 30
        return hero.x+(47-32+self.gun_shift())/ph.K*hero.facing,hero.y+(58-y)/ph.K

    def draw(self,pose,time,x,feet_y,facing,contact=None,distance=None,alpha=1.,held=None,tint=None,angle=None,**kwargs):
        key=self.pose_key()
        if self.sprite.startswith(('walk_','aim_walk_')):
            key+=f'_walk_{int(self.phase*6)%6}'
        self.display_key=key
        im=self.trial_images[key]
        shift=self.gun_shift()
        if not shift:
            ph._blit(im,x,feet_y,facing,alpha)
            return
        # Move only the forward hand/gun rectangle. Never shift head or legs.
        regions=[(0,0,64,28,0),(0,42,64,64,0),(0,28,39,42,0),(39,28,64,42,shift)]
        im.opacify(alpha)
        try:
            for l,t,r,b,move in regions:
                im.clip_composite_draw(l,64-b,r-l,b-t,0,'' if facing>0 else 'h',
                    x+((l+r)/2-32+move)/ph.K*facing,
                    feet_y+(58-(t+b)/2)/ph.K,(r-l)/ph.K,(b-t)/ph.K)
        finally:im.opacify(1.)

class OriginalRifleGame(ph.RedJacketGame):
    def key_down(self,key,keys):
        if key in (sdl2.SDLK_q,sdl2.SDLK_TAB):return
        return super().key_down(key,keys)

    def draw_screen(self):
        super().draw_screen()
        import pixel_ui as px
        px.rect(185,2,510,35,(27,32,38))
        px.text(190,5,'RIFLE V5 | 고개 고정 · 사격 반응',(230,224,210))
        px.text(190,18,'보행 임시 / 기존 총 규칙 / Q·Tab 잠금',(180,184,184))

def main():
    prepare()
    ph.PistolLook=OriginalRifleLook
    import main as game_main
    game_main.Game=OriginalRifleGame
    from pico2d import pico2d as canvas
    if '--check' not in sys.argv:
        original=pico2d.update_canvas
        def present(*args,**kwargs):
            result=original(*args,**kwargs)
            if canvas.window:sdl2.SDL_SetWindowTitle(canvas.window,TITLE.encode('utf-8'))
            return result
        pico2d.update_canvas=present
        game_main.main()
        return
    from settings import WIDTH,HEIGHT
    owners=[ROOT/'src'/n for n in ['pistol_hero.py','play.py','hud.py','main.py','weapons.py']]
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in owners}
    pico2d.open_canvas(WIDTH,HEIGHT,sync=False)
    sdl2.SDL_HideWindow(canvas.window)
    try:
        import ui
        ui.enable_blending()
        game=OriginalRifleGame();look=game.pistol_look
        assert isinstance(look,OriginalRifleLook)
        draws=0
        for facing in [1,-1]:
            for key,im in look.trial_images.items():
                ph._blit(im,WIDTH/2,HEIGHT/2,facing,1.);draws+=1
        h=SimpleNamespace(ready=None,aiming=None,slash=None,moving=False,roll=0.,dead=0.,reeling=0.,facing=1,x=0.,y=0.)
        look.reset();h.aiming=object();up=[]
        for _ in range(15):look.advance(h,.02);up.append(look.pose_key())
        assert 'anticipate' in up and 'raise' in up and up[-1]=='aim'
        h.aiming=None;down=[]
        for _ in range(18):look.advance(h,.02);down.append(look.pose_key())
        assert down[-1]=='idle' and 'raise' in down
        look.reset();h.moving=True;h.aiming=object();phases=[]
        for i in range(30):
            if i==10:h.slash={'weapon':{'shot':True},'hit':True}
            look.advance(h,.02,1.,0.);phases.append(look.phase)
        assert len(set(phases))==30
        game.draw();pico2d.update_canvas()
        from PIL import Image
        head=Image.open(TRIAL/'idle.png').convert('RGBA').crop((0,0,64,28)).tobytes()
        head_fixed=all(Image.open(TRIAL/f'{n}.png').convert('RGBA').crop((0,0,64,28)).tobytes()==head for n in look.trial_images)
        assert head_fixed
        look.sprite='aim';look.kick=ph.GUN_KICK_TIME
        assert look.gun_shift()==-1
        look.pose_level=1.
        for facing in [1,-1]:look.draw('idle',0,WIDTH/2,HEIGHT/2,facing)
        h.slash=None;h.moving=False;h.aiming=object()
        for _ in range(6):look.advance(h,.02)
        assert look.gun_shift()==0
        report={'status':'TECHNICAL_TRIAL_PASS_NOT_ART_APPROVAL','head_fixed_all_frames':head_fixed,'local_pistol_kick_px':1,'kick_recovery_s':ph.GUN_KICK_TIME,'kick_excludes_head_legs':True,'loaded_images':len(look.trial_images),'left_right_draws':draws,'raise_keys':up,'lower_keys':down,'moving_phase_during_shot':True,'src_unchanged':all(hashlib.sha256(p.read_bytes()).hexdigest()==before[str(p)] for p in owners),'temporary_walk':True,'gun_rules':'existing pistol','new_recoil_roll_hurt_death_art':False,'q_tab_locked':True}
        assert report['src_unchanged']
        (TRIAL/'play_trial_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(report,ensure_ascii=False))
    finally:pico2d.close_canvas()

if __name__=='__main__':main()
