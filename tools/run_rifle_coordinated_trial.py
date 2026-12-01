"""Original pistol timing, coordinated rifle response, existing gameplay effects."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
import run_rifle_gun_only_trial as baseline
ph=baseline.ph;pico2d=baseline.pico2d;sdl2=baseline.sdl2
ART=ROOT/'assets/characters/previews/hero_rifle_coordinated_shot_v1'

class CoordinatedLook(baseline.GunOnlyLook):
    def __init__(self,base):
        super().__init__(base)
        for n in ['aim','recoil','recover']:
            self.simple_images['shot_'+n]=pico2d.load_image(str(ART/f'{n}.png'))
    def visual_key(self,moving=None):
        if moving is None:moving=self.sprite.startswith(('walk_','aim_walk_'))
        if moving:return super().visual_key(True)
        return 'shot_recoil' if self.recoil>.05 else 'shot_recover' if self.recoil>0 else 'shot_aim'
    def muzzle(self,hero,key):
        n=self.visual_key(bool(hero.moving and hero.roll<=0))
        x=45 if n=='shot_recoil' else 46 if n=='shot_recover' else 47
        y=29 if n=='shot_recoil' else 30
        return hero.x+(x-32)/ph.K*hero.facing,hero.y+(58-y)/ph.K

class CoordinatedGame(baseline.GunOnlyGame):
    def draw_screen(self):
        ph.RedJacketGame.draw_screen(self)
        import pixel_ui as px
        px.rect(185,2,530,35,(27,32,38));px.text(190,5,'RIFLE | 권총식 연동 반동',(230,224,210));px.text(190,18,'화면 흔들림 없음 | Q·Tab 잠금',(180,184,184))

def main():
    ph.PistolLook=CoordinatedLook
    import main as game_main
    game_main.Game=CoordinatedGame
    if '--check' not in sys.argv:game_main.main();return
    from pico2d import pico2d as canvas
    from settings import WIDTH,HEIGHT
    from types import SimpleNamespace
    owners=[ROOT/'src'/n for n in ['pistol_hero.py','play.py','hud.py','weapons.py','main.py']];before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in owners]
    pico2d.open_canvas(WIDTH,HEIGHT,sync=False);sdl2.SDL_HideWindow(canvas.window)
    try:
        import ui
        ui.enable_blending();g=CoordinatedGame();look=g.pistol_look
        for facing in [1,-1]:
            for k in ['shot_aim','shot_recoil','shot_recover']:
                ph._blit(look.simple_images[k],WIDTH/2,HEIGHT/2,facing,1.)
        h=SimpleNamespace(ready=None,aiming=object(),slash={'weapon':{'shot':True},'hit':True},moving=False,roll=0.,dead=0.,reeling=0.,facing=1,x=0.,y=0.)
        look.reset();seq=[]
        for _ in range(10):look.advance(h,.02);seq.append(look.visual_key())
        assert 'shot_recoil' in seq and 'shot_recover' in seq and seq[-1]=='shot_aim'
        h.moving=True;phases=[]
        for _ in range(100):look.advance(h,.02,1.,0.);phases.append(look.phase)
        assert len(set(phases))==100
        g.aim=(WIDTH-100,HEIGHT//2);g.click(*g.aim);g.draw();pico2d.update_canvas()
        assert before==[hashlib.sha256(p.read_bytes()).hexdigest() for p in owners]
        report={'status':'TECHNICAL_PASS_USER_EVALUATION_PENDING','static_shot_sequence':seq,'left_right_shot_draws':6,'moving_phase_preserved':True,'existing_muzzle_flash_casing_sound_hit_effects':True,'screen_shake_added':False,'src_unchanged':True,'limits':['Head/gun silhouette slightly varies between generated keys','Recovery toe mask differs1pixel','Moving shots retain previous simple gun recoil; dedicated coordinated moving shots not made','Existing pistol gameplay rules']}
        (ART/'play_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
    finally:pico2d.close_canvas()
if __name__=='__main__':main()
