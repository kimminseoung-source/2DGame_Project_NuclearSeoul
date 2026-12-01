"""Playable rifle-art V2 trial on the existing gun game; no src edits."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import pico2d
import pistol_hero as ph

ART=ROOT/'assets/characters/previews/hero_rifle_walk_v2'
ARM_X=[0,0,0,1,1,0,0,-1]
ARM_Y=[0,0,1,0,0,0,1,0]

class RifleTrialLook(ph.PistolLook):
    def __init__(self,base):
        super().__init__(base)
        self.rifle={f'{s}_{i}':pico2d.load_image(str(ART/f'{s}_walk_{i}.png'))
                    for s in ('low','raise','aim','fire','recoil','settle') for i in range(8)}
        self.stand={s:pico2d.load_image(str(ART/f'{s}_stand.png'))
                    for s in ('low','raise','aim','fire','recoil','settle')}
        self.display_key='low_stand'
        import sdl2
        from pico2d import pico2d as canvas
        sdl2.SDL_SetWindowTitle(canvas.window,'부산까지 · RIFLE UPPER V2 · 라이플 외형 시험 / 기존 총 규칙'.encode('utf8'))

    def gun_shift(self):
        return 0  # recoil is already drawn in both hands + gun; never split again

    def muzzle(self,hero,key):
        moving=hero.moving and hero.roll<=0
        i=int(self.phase*8)%8
        px=52+(ARM_X[i] if moving else 0)
        py=29+(ARM_Y[i] if moving else 0)
        return hero.x+(px-32)/ph.K*hero.facing,hero.y+(58-py)/ph.K

    def draw(self,pose,time,x,feet_y,facing,contact=None,distance=None,alpha=1.,held=None,tint=None,angle=None,**kwargs):
        if self.sprite in ('fall','down'):
            return super().draw(pose,time,x,feet_y,facing,alpha=alpha)
        moving=self.sprite.startswith(('walk_','aim_walk_'))
        if self.recoil>.075:state='fire'
        elif self.recoil>0:state='recoil'
        elif self.settling>0:state='settle'
        elif .12<self.raise_amount<.88:state='raise'
        else:state='aim' if self.raise_amount>=.88 else 'low'
        if moving:
            i=int(self.phase*8)%8
            im=self.rifle[f'{state}_{i}'];self.display_key=f'{state}_{i}'
        else:
            im=self.stand[state];self.display_key=f'{state}_stand'
        ph._blit(im,x,feet_y,facing,alpha)


def main():
    ph.PistolLook=RifleTrialLook
    import main as game_main
    if '--check' not in sys.argv:
        game_main.main()
        return
    import sdl2,json
    from pico2d import pico2d as canvas
    from settings import WIDTH,HEIGHT
    pico2d.open_canvas(WIDTH,HEIGHT,sync=False)
    sdl2.SDL_HideWindow(canvas.window)
    try:
        import ui
        ui.enable_blending()
        game=ph.RedJacketGame()
        look=game.pistol_look
        assert isinstance(look,RifleTrialLook) and len(look.rifle)==48
        # Exercise real drawing/loading and all eight phases for both facings.
        for facing in (1,-1):
            for i in range(8):
                look.phase=i/8;look.sprite=f'aim_walk_{i}';look.raise_amount=1.;look.recoil=.1
                look.draw('walk',0,WIDTH/2,HEIGHT/2,facing)
        pico2d.update_canvas()
        print(json.dumps({'loaded_walk_states':48,'draw_checks':16,'src_modified':False,'rules':'existing gun rules','status':'PASS'}))
    finally:pico2d.close_canvas()

if __name__=='__main__':main()
