"""Playable 96px rig-guided walk study on current game, no src edits."""
from pathlib import Path
from types import SimpleNamespace
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import pico2d
import sdl2
import pistol_hero as ph

ART=ROOT/'assets/characters/previews/hero_rifle_rig_walk_v1'
# Preserve the displayed height of the old 36px D hero, not the 96px canvas.
WORLD_HEIGHT=36/ph.K
NATIVE_SCALE=56/WORLD_HEIGHT
TITLE='부산까지 · RIG WALK V1 · 4번째 왼발 수정 시험'

def draw_native(im,x,feet_y,facing,alpha):
    im.opacify(alpha)
    try:im.composite_draw(0,'' if facing>0 else 'h',x,feet_y+(82-48)/NATIVE_SCALE,96/NATIVE_SCALE,96/NATIVE_SCALE)
    finally:im.opacify(1.)

class RigWalkLook(ph.PistolLook):
    def __init__(self,base):
        super().__init__(base)
        self.new_images={n:pico2d.load_image(str(ART/f'{n}.png')) for n in ['low','raise','aim']+[f'walk_{i}' for i in range(8)]}
        self.new_sources={n:str((ART/f'{n}.png').relative_to(ROOT)) for n in self.new_images}
        # First movement trial estimate. Physical stance drift remains unverified.
        self.STRIDES={'walk':52/NATIVE_SCALE,'aim_walk':52/NATIVE_SCALE}
        self.display_key='low';self.display_phase=None

    def gun_shift(self):return 0

    def muzzle(self,hero,key):
        moving=hero.moving and hero.roll<=0
        key=f'walk_{int(self.phase*8)%8}' if moving else 'aim'
        # Native pixel anchors, not the previous 64px art's muzzle coordinates.
        px,py=(70,39) if moving else (70,38)
        return hero.x+(px-48)/NATIVE_SCALE*hero.facing,hero.y+(82-py)/NATIVE_SCALE

    def draw(self,pose,time,x,feet_y,facing,contact=None,distance=None,alpha=1.,held=None,tint=None,angle=None,**kwargs):
        moving=self.sprite.startswith(('walk_','aim_walk_'))
        if moving:
            phase=int(self.phase*8)%8;key=f'walk_{phase}';self.display_phase=phase+1
        else:
            self.display_phase=None
            key='aim' if self.recoil>0 or self.raise_amount>=.88 else 'raise' if self.raise_amount>.12 else 'low'
            if self.sprite in ('fall','down','hurt'):key='aim' # no old-face fallback; dedicated new art pending
        self.display_key=key;draw_native(self.new_images[key],x,feet_y,facing,alpha)

class RigWalkGame(ph.RedJacketGame):
    def key_down(self,key,keys):
        # Single-weapon visual trial. Do not switch into an old-character melee set.
        if key in (sdl2.SDLK_q,sdl2.SDLK_TAB):return
        return super().key_down(key,keys)

    def draw_screen(self):
        super().draw_screen()
        import pixel_ui as px
        phase=self.pistol_look.display_phase
        px.rect(180,3,px.width('RIG WALK V1 | 보행 8/8')+188,31,(27,32,38))
        px.text(184,6,'RIG WALK V1 | 보행 '+(f'{phase}/8' if phase else '정지'),(230,224,210))
        px.text(184,18,'견착 보행 시험 | Q/Tab 잠금',(180,184,184))

def main():
    ph.PistolLook=RigWalkLook
    import main as game_main
    game_main.Game=RigWalkGame
    if '--check' not in sys.argv:
        from pico2d import pico2d as canvas
        original=pico2d.update_canvas
        original_time=pico2d.get_time
        def trial_time():
            result=original_time()
            if canvas.window:sdl2.SDL_SetWindowTitle(canvas.window,TITLE.encode('utf8'))
            return result
        def present(*args,**kwargs):
            result=original(*args,**kwargs);sdl2.SDL_SetWindowTitle(canvas.window,TITLE.encode('utf8'));return result
        pico2d.get_time=trial_time
        pico2d.update_canvas=present
        game_main.main()
        return
    from pico2d import pico2d as canvas
    from settings import WIDTH,HEIGHT
    owners=[ROOT/'src/pistol_hero.py',ROOT/'src/play.py',ROOT/'src/hud.py']
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in owners}
    pico2d.open_canvas(WIDTH,HEIGHT,sync=False);sdl2.SDL_HideWindow(canvas.window)
    try:
        import ui
        ui.enable_blending();game=RigWalkGame();look=game.pistol_look
        assert isinstance(look,RigWalkLook) and len(look.new_images)==11
        drawn=[]
        for facing in (1,-1):
            for i in range(8):
                look.sprite=f'aim_walk_{i}';look.phase=i/8
                look.draw('walk',0,WIDTH/2,HEIGHT/2,facing)
                assert look.display_key==f'walk_{i}' and look.display_phase==i+1
                drawn.append(look.display_key)
        hero=SimpleNamespace(ready=None,aiming=object(),slash=None,moving=True,roll=0.,dead=0.,reeling=0.,facing=1,x=0.,y=0.)
        look.reset();phases=[]
        for i in range(30):
            if i==8:hero.slash={'weapon':{'shot':True},'hit':True}
            look.advance(hero,.02,1.,0.);phases.append(look.phase)
            look.draw('walk',0,WIDTH/2,HEIGHT/2,1)
        assert len(set(phases))==30 and look.display_key.startswith('walk_')
        game.draw();pico2d.update_canvas()
        report={'status':'PASS','loaded_states':11,'left_right_walk_draws':len(drawn),'gait_advances_during_shot':True,
            'native_canvas':96,'body_pixels':56,'world_body_height':WORLD_HEIGHT,'native_scale':NATIVE_SCALE,
            'feet_native_y':82,'muzzle_native':{'stand':[70,38],'walk':[70,39]},'estimated_stride_world':52/NATIVE_SCALE,
            'source_files_unchanged':all(hashlib.sha256(p.read_bytes()).hexdigest()==before[str(p.relative_to(ROOT))] for p in owners),
            'new_recoil_reload_hurt_death_art':False,'q_tab_locked_in_this_trial':True,'gameplay':'existing gun rules',
            'physical_foot_plant':'pending user/independent review'}
        assert report['source_files_unchanged']
        (ART/'play_trial_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps(report,ensure_ascii=False))
    finally:pico2d.close_canvas()

if __name__=='__main__':main()
