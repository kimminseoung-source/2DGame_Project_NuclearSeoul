"""Coherent shouldering trial on existing gameplay. src/ remains untouched."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import pico2d
import pistol_hero as ph

ART=ROOT/'assets/characters/previews/hero_rifle_shoulder_v2'
STATES=['low','raise','seat','aim','fire','recoil','settle']
TITLE='부산까지 · SHOULDER V2 · 견착 수정 / 기존 총 규칙'

class ShoulderLook(ph.PistolLook):
    def __init__(self,base):
        super().__init__(base)
        self.rifle={f'{s}_{i}':pico2d.load_image(str(ART/f'{s}_walk_{i}.png')) for s in STATES for i in range(8)}
        self.stand={s:pico2d.load_image(str(ART/f'{s}_stand.png')) for s in STATES}
        self.anchors=json.loads((ART/'anchors.json').read_text(encoding='utf8'))
        self.display_key='low_stand'

    def advance(self,hero,dt,dx=0.,dy=0.):
        before=self.raise_amount
        super().advance(hero,dt,dx,dy)
        if dt<=0:return
        aimed=hero.ready is not None or hero.aiming is not None or hero.slash is not None or self.linger>0
        # Give the two intervening connected poses time to read. Gait distance
        # and recoil timers remain independent; never reset phase on a shot.
        self.raise_amount=max(0.,min(1.,before+(1 if aimed else -1)*dt/.22))

    def state(self):
        if self.recoil>.075:return 'fire'
        if self.recoil>0:return 'recoil'
        if self.linger>.02 or self.settling>0:return 'settle'
        if self.raise_amount<.12:return 'low'
        if self.raise_amount<.48:return 'raise'
        if self.raise_amount<.90:return 'seat'
        return 'aim'

    def gun_shift(self):return 0

    def muzzle(self,hero,key):
        # Firing happens before this frame's presentation advance; first shot
        # already uses the seated muzzle, regardless of the previous low pose.
        px,py=self.anchors['aim']['muzzle']
        return hero.x+(px-32)/ph.K*hero.facing,hero.y+(58-py)/ph.K

    def draw(self,pose,time,x,feet_y,facing,contact=None,distance=None,alpha=1.,held=None,tint=None,angle=None,**kwargs):
        if self.sprite in ('fall','down'):
            return super().draw(pose,time,x,feet_y,facing,alpha=alpha)
        s=self.state();moving=self.sprite.startswith(('walk_','aim_walk_'))
        if moving:
            i=int(self.phase*8)%8;im=self.rifle[f'{s}_{i}'];self.display_key=f'{s}_{i}'
        else:im=self.stand[s];self.display_key=f'{s}_stand'
        ph._blit(im,x,feet_y,facing,alpha)

class ShoulderGame(ph.RedJacketGame):
    def draw(self,*args,**kwargs):
        result=super().draw(*args,**kwargs)
        import ui
        from settings import HEIGHT
        ui.text(18,HEIGHT-32,'SHOULDER V2 · 견착 수정 · 기존 총 규칙',size=16)
        return result

def main():
    ph.PistolLook=ShoulderLook
    import main as game_main
    game_main.Game=ShoulderGame
    if '--check' not in sys.argv:
        import sdl2
        from pico2d import pico2d as canvas
        original=pico2d.update_canvas
        def present(*args,**kwargs):
            result=original(*args,**kwargs)
            sdl2.SDL_SetWindowTitle(canvas.window,TITLE.encode('utf8'))
            return result
        pico2d.update_canvas=present
        game_main.main()
        return
    import sdl2
    from pico2d import pico2d as canvas
    from settings import WIDTH,HEIGHT
    from types import SimpleNamespace
    pico2d.open_canvas(WIDTH,HEIGHT,sync=False);sdl2.SDL_HideWindow(canvas.window)
    try:
        import ui
        ui.enable_blending();game=ShoulderGame();look=game.pistol_look
        assert isinstance(look,ShoulderLook) and len(look.rifle)==56
        draws=0
        for facing in (1,-1):
            for i in range(8):
                for state in STATES:
                    im=look.rifle[f'{state}_{i}'];ph._blit(im,WIDTH/2,HEIGHT/2,facing,1.);draws+=1
        # Drive the actual presentation controller through raising and a shot.
        hero=SimpleNamespace(ready=None,aiming=object(),slash=None,moving=True,roll=0.,dead=0.,reeling=0.,facing=1,x=0.,y=0.)
        look.reset();raised=[]
        for _ in range(16):look.advance(hero,.02,1.,0.);raised.append(look.state())
        assert 'raise' in raised and 'seat' in raised and raised[-1]=='aim'
        hero.slash={'weapon':{'shot':True},'hit':True};phase_before=look.phase
        shot=[];phases=[]
        for _ in range(12):look.advance(hero,.02,1.,0.);shot.append(look.state());phases.append(look.phase)
        assert {'fire','recoil','settle'}<=set(shot) and len(set(phases))==12
        game.draw();pico2d.update_canvas()
        report={'status':'PASS','walk_states':56,'render_checks':draws,'raising_states':raised,'shot_states':shot,
                'gait_continues_during_fire':True,'game_scene_draw':True,'rules':'existing gun rules',
                'src_modified':False,'naturalness':'user review pending'}
        (ART/'runtime_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps(report,ensure_ascii=False))
    finally:pico2d.close_canvas()

if __name__=='__main__':main()
