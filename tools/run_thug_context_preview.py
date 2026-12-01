"""Hidden actual-game-draw comparison. Art preview only; no gameplay integration."""
from pathlib import Path
import hashlib
import json
import os
import random
import sys

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'assets/characters/previews/hero_thug_rifle_original_v1'
OUT=ART/'context_preview'
os.environ['SDL_AUDIODRIVER']='dummy'
sys.path.insert(0,str(ROOT/'src'))
import pico2d
import sdl2
from pico2d import pico2d as canvas
from PIL import Image,ImageDraw
import pistol_hero as ph
from settings import WIDTH,HEIGHT


def hashes():
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'src').rglob('*.py')}


class ThugLook(ph.PistolLook):
    def __init__(self,base):
        super().__init__(base)
        self.frames={(d,m,i):pico2d.load_image(str(ART/d/m/f'{i:02}.png'))
                     for d in ('E','W') for m in ('aim','move','fire','move_fire') for i in range(8)}
        self.preview_key=('E','aim',0)
        self.display_scale=(37/ph.K)/23

    def draw(self,pose,time,x,feet_y,facing,contact=None,distance=None,alpha=1.,held=None,tint=None,angle=None,**kwargs):
        im=self.frames[self.preview_key]
        im.opacify(alpha)
        try:
            # One fixed source pivot: (32,46) measured from top-left of 64 cell.
            # No frame-specific bbox/feet alignment, flips, recoloring or body splits.
            im.draw(x,feet_y+(46-32)*self.display_scale,64*self.display_scale,64*self.display_scale)
        finally:
            im.opacify(1.)


class ContextGame(ph.RedJacketGame):
    preview_label='CONTEXT PREVIEW'
    def draw_screen(self):
        super().draw_screen()
        import pixel_ui as px
        px.rect(185,2,570,25,(27,32,38))
        px.text(190,6,self.preview_label,(240,225,195))


def grab():
    surface=sdl2.SDL_CreateRGBSurfaceWithFormat(0,WIDTH,HEIGHT,32,sdl2.SDL_PIXELFORMAT_ARGB8888)
    try:
        result=sdl2.SDL_RenderReadPixels(canvas.renderer,None,sdl2.SDL_PIXELFORMAT_ARGB8888,surface.contents.pixels,surface.contents.pitch)
        if result!=0:raise RuntimeError('SDL_RenderReadPixels failed')
        tmp=OUT/'capture_tmp.bmp'
        sdl2.SDL_SaveBMP(surface,str(tmp).encode())
        with Image.open(tmp) as source:img=source.convert('RGB')
        tmp.unlink()
        return img
    finally:sdl2.SDL_FreeSurface(surface)


def pair(old,new,mode,direction,frame):
    result=Image.new('RGB',(1280,384),(25,29,34))
    result.paste(old.resize((640,360),Image.Resampling.NEAREST),(0,24))
    result.paste(new.resize((640,360),Image.Resampling.NEAREST),(640,24))
    draw=ImageDraw.Draw(result)
    draw.text((10,7),f'EXISTING HERO | {mode} {direction} {frame}/7',fill='white')
    draw.text((650,7),'THUG ORIGINAL | same map/light | 50% full-screen preview',fill='white')
    return result


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    before=hashes()
    sdl2.SDL_SetHint(sdl2.SDL_HINT_RENDER_SCALE_QUALITY,b'0')
    create=canvas.SDL_CreateWindow
    canvas.SDL_CreateWindow=lambda t,x,y,w,h,f:create(t,x,y,w,h,(f|sdl2.SDL_WINDOW_HIDDEN)&~sdl2.SDL_WINDOW_SHOWN)
    pico2d.open_canvas(WIDTH,HEIGHT,sync=False)
    try:
        import ui
        from infected import Zombie
        ui.enable_blending()
        random.seed(81201)
        g=ContextGame()
        g.sounds.play=lambda *a,**k:None
        g.dev.no_spawn=True;g.dev.god=True;g.to_spawn=0
        g.used.update(a for a,_ in g.TEACH)
        g.zombies=[];g.effects=[];g.bullets=[]
        h=g.hero
        h.x,h.y=500.,560.
        h.slash=None;h.roll=0;h.dead=0;h.reeling=0
        g.cam=[h.x-g.view_w/2,h.y-g.view_h/2];g.clamp_camera()
        g.daylight.hour=13
        original=g.pistol_look
        thug=ThugLook(g.hero_look)
        start_x=h.x
        for dx,dy in ((145,-20),(210,32),(265,-45)):
            z=Zombie(g.zombie_look,start_x+dx,h.y+dy)
            z.prone=False;z.state='idle';z.heading=180;z.turn_in=99
            z.health=z.full_health=999
            g.zombies.append(z)
        all_frames=[];records=[]
        for direction in ('E','W'):
            h.facing=1 if direction=='E' else -1
            # Keep the world and zombies identical on both sides of each pair.
            g.aim=(WIDTH-160 if direction=='E' else 160,HEIGHT//2)
            for mode in ('aim','move','fire','move_fire'):
                sequence=[]
                for i in range(8):
                    moving=mode in ('move','move_fire')
                    h.x=start_x+(i*5 if moving else 0)*h.facing
                    h.time=i/8;h.moving=moving
                    original.sprite=(f'aim_walk_{i}' if mode=='move_fire' else f'walk_{i}' if moving else 'recoil' if mode=='fire' else 'aim')
                    original.phase=i/8
                    original.kick=.08 if mode in ('fire','move_fire') and i in (1,4) else 0
                    g.pistol_look=original;h.look=original
                    g.preview_label=f'EXISTING | {mode} {direction} | ART COMPARISON'
                    pico2d.clear_canvas();g.draw();old=grab()
                    thug.preview_key=(direction,mode,i)
                    g.pistol_look=thug;h.look=thug
                    g.preview_label=f'THUG ORIGINAL | {mode} {direction} {i}/7 | PREVIEW ONLY'
                    pico2d.clear_canvas();g.draw();new=grab()
                    picture=pair(old,new,mode,direction,i)
                    sequence.append(picture);all_frames.append(picture)
                    if i==0:
                        old.save(OUT/f'{direction}_{mode}_existing_full_1280.png')
                        new.save(OUT/f'{direction}_{mode}_thug_full_1280.png')
                        picture.save(OUT/f'{direction}_{mode}_side_by_side.png')
                        if direction=='E' and mode=='aim':print('FIRST_CONTEXT_READY',str(OUT/'E_aim_side_by_side.png'),flush=True)
                    records.append({'direction':direction,'mode':mode,'frame':i,'hero_xy':[h.x,h.y],'camera':list(g.cam),'actual_game_draw':True})
                sequence[0].save(OUT/f'{direction}_{mode}_side_by_side.gif',save_all=True,append_images=sequence[1:],duration=125,loop=0)
        all_frames[0].save(OUT/'context_comparison_all.gif',save_all=True,append_images=all_frames[1:],duration=125,loop=0)
        after=hashes()
        report={'status':'ART_CONTEXT_COMPARISON_ONLY_NOT_INTEGRATED','actual_game_draw':True,'hidden_window':True,
                'src_sha_unchanged':before==after,'src_sha_before':before,'src_sha_after':after,
                'world_background_zombies_light':'Same g.draw world/camera/day13/3 existing zombie instances per pair; no image erasing/composite replacement.',
                'full_capture':[WIDTH,HEIGHT],'side_by_side':[1280,384],'fps_preview_only':8,
                'fixed_source_pivot_top_left':[32,46],'source_person_height_proxy':23,'target_world_person_height':37/ph.K,
                'source_pixel_to_world_scale':thug.display_scale,'records':records,
                'source_pixel_to_canvas_scale':37/23,'sdl_texture_scale_quality':'nearest',
                'limits':['Visual-only draw override. No gameplay firing/muzzle/hit/animation synchronization implemented.',
                'Existing hero uses its current game art; poses differ from Thug source and comparison is not exact joint matching.',
                'Fixed pivot and 23px body-height proxy are provisional; no per-frame registration or recoloring.',
                '37/23 is noninteger canvas magnification; nearest sampling preserves hard edges but pixel widths can repeat unevenly. Judge full-screen captures.',
                'Source 8fps loop is demonstration timing, not weapon fire rate.',
                'Full-screen originals1280x720 retained; side-by-side panels are each640x360 (50%).',
                'Background/zombies are actual game draw; world simulation is held for comparison; hero x changes manually in moving clips.']}
        (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if before!=after:raise RuntimeError('src SHA changed during preview')
        print('CONTEXT_DONE',str(OUT),flush=True)
    finally:pico2d.close_canvas()


if __name__=='__main__':main()
