"""Playable approved rifle left/right art, using the real game input/update/fire path."""
from pathlib import Path
import os,sys,json,hashlib,math
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
os.environ['SHOT_FEEL']='B'
import pico2d,sdl2
from PIL import Image
import pistol_hero as ph
LegacyLook=ph.PistolLook
ART=ROOT/'assets/characters/previews/hero_rifle_lr_v1'
OUT=ART/'game_check'
class RifleLook(LegacyLook):
    def __init__(self,base):
        super().__init__(base)
        self.rifle={};self.points={}
        self.scale=(37/ph.K)/67
        self.STRIDES={'walk':24/ph.K,'aim_walk':24/ph.K}
        for side in ('right','left'):
            for state,count in [('aim',1),('walk',8),('fire',3)]:
                for i in range(count):
                    key=(side,state,i);path=ART/side/state/f'{i:02d}.png'
                    self.rifle[key]=pico2d.load_image(str(path))
                    if side=='right':
                        im=Image.open(path).convert('RGBA')
                        pixels=[(x,y) for y in range(20,40) for x in range(96) if im.getpixel((x,y))[3]]
                        mx=max(x for x,y in pixels)
                        ys=[y for x,y in pixels if x==mx]
                        self.points[(state,i)]=(mx+1.,sum(ys)/len(ys)+.5)
        self.display_key=('right','aim',0)
    def visual(self,side=1):
        facing='right' if side>0 else 'left'
        if self.was_moving:return (facing,'walk',int(self.phase*8)%8)
        return (facing,'fire',1) if self.kick>0 or self.recoil>.035 else (facing,'aim',0)
    def gun_shift(self):return 0
    def muzzle(self,hero,key=None):
        _,state,i=self.visual(hero.facing)
        px,py=self.points[(state,i)]
        return hero.x+(px-48)*self.scale*hero.facing,hero.y+(82-py)*self.scale
    def firing_muzzle(self,hero):
        # At a moving shot use the currently displayed stride. Never restart gait.
        state,i=('walk',int(self.phase*8)%8) if hero.moving else ('fire',1)
        px,py=self.points[(state,i)]
        return hero.x+(px-48)*self.scale*hero.facing,hero.y+(82-py)*self.scale
    def draw(self,pose,time,x,feet_y,facing,contact=None,distance=None,alpha=1.,held=None,tint=None,angle=None,**kwargs):
        if self.sprite in ('fall','down','hurt'):
            return super().draw(pose,time,x,feet_y,facing,contact,distance,alpha,held,tint,angle,**kwargs)
        self.display_key=self.visual(facing)
        im=self.rifle[self.display_key];im.opacify(alpha)
        try:im.draw(x,feet_y+(82-48)*self.scale,96*self.scale,96*self.scale)
        finally:im.opacify(1.)
        return None
class RifleGame(ph.RedJacketGame):
    def __init__(self):
        self.shot_log=[]
        self.record_shots=False
        super().__init__()
    def fire(self,slash,shot):
        old_effects={id(e) for e in self.effects} if self.record_shots else set()
        result=super().fire(slash,shot)
        if self.record_shots:
            muzzle=self.pistol_look.firing_muzzle(self.hero)
            flashes=[e for e in self.effects if isinstance(e,ph.MuzzleFlash) and id(e) not in old_effects]
            self.shot_log.append({'moving':bool(self.hero.moving),'facing':self.hero.facing,'xy':[self.hero.x,self.hero.y],'phase':self.pistol_look.phase,'muzzle':list(muzzle),'flash':bool(flashes),'new_flash_matches_muzzle':bool(flashes) and all(math.hypot(e.x-muzzle[0],e.y-muzzle[1])<1e-6 for e in flashes),'bullet_matches_muzzle':math.hypot(self.bullets[-1].x0-muzzle[0],self.bullets[-1].y0-muzzle[1])<1e-6})
        return result
    def draw_screen(self):
        super().draw_screen()
        import pixel_ui as px
        px.rect(185,2,590,26,(27,32,38))
        px.text(190,5,'RIFLE LR | 좌우 조준 · 사격 · 이동사격',(230,224,210))
        px.text(190,17,'걷기 유지 + 발사 효과 | 기존 총 규칙',(180,184,184))
def configure():
    ph.PistolLook=RifleLook
    import main as game_main
    game_main.Game=RifleGame
    return game_main
def capture(path):
    from pico2d import pico2d as canvas
    from settings import WIDTH,HEIGHT
    surface=sdl2.SDL_CreateRGBSurfaceWithFormat(0,WIDTH,HEIGHT,32,sdl2.SDL_PIXELFORMAT_ARGB8888)
    try:
        assert sdl2.SDL_RenderReadPixels(canvas.renderer,None,sdl2.SDL_PIXELFORMAT_ARGB8888,surface.contents.pixels,surface.contents.pitch)==0
        tmp=path.with_suffix('.bmp');sdl2.SDL_SaveBMP(surface,str(tmp).encode())
        with Image.open(tmp) as im:result=im.convert('RGB')
        tmp.unlink();result.save(path)
        return result
    finally:sdl2.SDL_FreeSurface(surface)
def check():
    from settings import WIDTH,HEIGHT,DOT
    from pico2d import pico2d as canvas
    import ui,random
    OUT.mkdir(parents=True,exist_ok=True)
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'src').rglob('*.py')}
    pico2d.open_canvas(WIDTH,HEIGHT,sync=False)
    try:
        sdl2.SDL_HideWindow(canvas.window);ui.enable_blending();random.seed(81201)
        g=RifleGame();g.record_shots=True;g.sounds.play=lambda *a,**k:None
        g.growth=None;g.zombies=[];g.to_spawn=0;g.dev.no_spawn=True;g.dev.god=True
        g.used.update(a for a,_ in g.TEACH);g.daylight.hour=13
        h=g.hero;h.x,h.y=500.,560.;g.ammo=60
        g.cam=[h.x-g.view_w/2,h.y-g.view_h/2];g.clamp_camera()
        keys=(sdl2.Uint8*sdl2.SDL_NUM_SCANCODES)()
        records=[];pictures=[];seen={};shots_by_segment={}
        for side in (1,-1):
            # Isolate each direction's traversal without altering animation per shot.
            h.x,h.y=500.,560.;h.facing=side
            for mode,n in [('aim',24),('fire',48),('move_fire',144)]:
                starting_shots=len(g.shot_log);seen[(side,mode)]=set()
                for frame in range(n):
                    keys[sdl2.SDL_SCANCODE_D]=int(mode=='move_fire' and side>0)
                    keys[sdl2.SDL_SCANCODE_A]=int(mode=='move_fire' and side<0)
                    wx,wy=h.x+side*180,h.y+40
                    k=g.zoom*DOT
                    g.aim=((wx-g.cam[0])*k,HEIGHT-1-(wy-g.cam[1])*k)
                    h.face_toward(wx)
                    if mode!='aim' and frame%24==0:g.click(*g.aim)
                    x0,y0=h.x,h.y;phase0=g.pistol_look.phase
                    g.update(1/60,keys)
                    pico2d.clear_canvas();g.draw()
                    key=g.pistol_look.display_key;seen[(side,mode)].add(key[1:])
                    records.append({'side':side,'mode':mode,'frame':frame,'xy':[h.x,h.y],'delta':[h.x-x0,h.y-y0],'phase_before':phase0,'phase_after':g.pistol_look.phase,'display':key,'ammo':g.ammo,'shot_count':len(g.shot_log)})
                    if frame%3==0:
                        im=capture(OUT/'last.png')
                        pictures.append(im.resize((640,360),Image.Resampling.NEAREST))
                    if frame==n//2:capture(OUT/f'{side}_{mode}_1280.png')
                shots_by_segment[f'{side}_{mode}']=len(g.shot_log)-starting_shots
        # Stop after sustained fire: the whole original neutral pose returns.
        keys[sdl2.SDL_SCANCODE_A]=keys[sdl2.SDL_SCANCODE_D]=0
        for _ in range(30):g.update(1/60,keys)
        assert g.pistol_look.visual(h.facing)[1:] == ('aim',0)
        assert all(shots_by_segment[f'{s}_fire']>0 and shots_by_segment[f'{s}_move_fire']>0 for s in (1,-1)),shots_by_segment
        for side in (1,-1):
            selected=seen[(side,'move_fire')]
            assert selected=={('walk',i) for i in range(8)},selected
            rows=[r for r in records if r['side']==side and r['mode']=='move_fire']
            assert all(r['display'][1]=='walk' for r in rows)
            assert any(abs(r['delta'][0])>0 for r in rows)
        moving_shots=[s for s in g.shot_log if s['moving']]
        assert moving_shots and all(s['flash'] for s in g.shot_log)
        assert all(s['new_flash_matches_muzzle'] and s['bullet_matches_muzzle'] for s in g.shot_log)
        assert {s['facing'] for s in moving_shots}=={1,-1}
        # Normal game growth stays enabled: real press/release plus held D.
        live=RifleGame();live.record_shots=True;live.sounds.play=lambda *a,**k:None
        assert live.growth is not None
        live.dev.no_spawn=True;live.dev.god=True;live.zombies=[];live.to_spawn=0
        live.used.update(a for a,_ in live.TEACH)
        live.hero.x,live.hero.y=500.,560.
        live.cam=[live.hero.x-live.view_w/2,live.hero.y-live.view_h/2];live.clamp_camera()
        keys[sdl2.SDL_SCANCODE_D]=1
        for frame in range(90):
            hh=live.hero;k=live.zoom*DOT
            live.aim=((hh.x+180-live.cam[0])*k,HEIGHT-1-(hh.y+40-live.cam[1])*k)
            if frame%24==0:live.press(*live.aim)
            if frame%24==1:live.release(*live.aim)
            live.update(1/60,keys)
        assert any(s['moving'] for s in live.shot_log),'normal press/release path produced no moving shots'
        live_check={'growth_enabled':True,'actual_press_release_and_movement':True,'shots':len(live.shot_log),'moving_shots':sum(s['moving'] for s in live.shot_log)}
        (OUT/'normal_input_smoke.json').write_text(json.dumps(live_check,indent=2),encoding='utf-8')
        after={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'src').rglob('*.py')}
        assert before==after,'src changed while checking'
        pictures[0].save(OUT/'gameplay.gif',save_all=True,append_images=pictures[1:],duration=50,loop=0)
        report={'status':'PASS_REAL_UPDATE_FIRE_DRAW_INPUT_SIMULATION','hidden':True,'src_unchanged':before==after,'shots_by_segment':shots_by_segment,'shots':g.shot_log,'moving_shots':len(moving_shots),'both_directions_all8_walk_keys_during_firing':True,'moving_fire_never_replaces_legs_with_standing_shot':True,'returns_to_approved_aim':True,'records':records,'muzzle_points_right_canvas':{f'{s}_{i}':xy for (s,i),xy in g.pistol_look.points.items()},'display_scale_world':g.pistol_look.scale,'stride_world':g.pistol_look.STRIDES,'limits':['Existing pistol combat rules retained; this is rifle art integration.','Moving fire uses uninterrupted approved walk plus real flash/casing/bullet, without separate recoil sprite.','Foot contact/slip and existing peak art differences need user gameplay judgment.','Up/down/reload/roll/hurt/death art not newly made; old hurt/death fallback retained.','Automated SDL key states and actual click/update path, not human play approval.']}
        (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({k:v for k,v in report.items() if k not in ('records','shots')},ensure_ascii=False))
    finally:pico2d.close_canvas()
if __name__=='__main__':
    game_main=configure()
    if '--check' in sys.argv:check()
    else:game_main.main()
