"""Rifle upper-body v2. Preserved v1 legs, reduced head bob and delayed arms.

No runtime integration and no claim of final planted-foot validation.
"""
from pathlib import Path
import json, hashlib, zipfile
import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[2]
PRE=ROOT/'assets/characters/previews'
OUT=PRE/'hero_rifle_walk_v2'
GAIT=PRE/'hero_pistol_gait_v4/identity'
CYCLE=PRE/'hero_rifle_cycle_v1'
BASE=PRE/'hero_unified_no_bandage_v1'
BOB=[0,0,0,-1,0,0,0,-1]
TORSO_SWAY=[0,0,1,1,0,0,-1,-1]
ARMS_SWAY=[0,0,0,1,1,0,0,-1]
ARMS_BOB=[0,0,1,0,0,0,1,0]
STATES=['low','raise','aim','fire','recoil','settle']

def load(p): return Image.open(p).convert('RGBA')
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def lower_frame(i,palette):
    src=GAIT/f'aim_walk_{i}.png'
    if i in (2,6): src=GAIT/'refinement'/src.name
    a=np.array(load(src));a[:40]=0
    opaque=a[:,:,3]>0
    rgb=a[opaque,:3].astype(np.int32)
    a[opaque,:3]=palette[((rgb[:,None]-palette[None])**2).sum(2).argmin(1)]
    leg=Image.new('RGBA',(64,64));leg.alpha_composite(Image.fromarray(a),(3,0))
    # Per-pose pelvis bridge. Keep original gait crotch/knees below row 44.
    # Original side gait pelvis is x29; the approved torso's pelvis is x32.
    a=np.array(leg);d=ImageDraw.Draw(leg)
    for y in range(40,44):
        xs=np.where(a[y,:,3]>0)[0]
        left=min(int(xs[0]),26+(y>=41))
        right=max(int(xs[-1]),37-(y>=42))
        for x in range(left,right+1):
            if not a[y,x,3]:
                color=(42,33,29,255) if x in (left,right) else (79,60,49,255)
                d.point((x,y),fill=color)
    return leg,src

def upper_frame(state,bob,phase):
    # Pelvis/jacket tails remain exactly as v1. Torso settles around that anchor.
    import build_rifle_walk_v1 as previous
    stable=previous.upper_frame(state,0)
    anchor=np.array(stable);anchor[:40]=0
    frame=Image.fromarray(anchor)
    torso=np.array(load(CYCLE/'body_under_arms.png'))
    torso[:30]=0;torso[40:]=0
    sway=TORSO_SWAY[phase]
    for y in range(39,29,-1):
        dx=sway if y<37 else 0
        dy=BOB[phase] if y<36 else 0
        row=Image.fromarray(torso[y:y+1])
        frame.alpha_composite(row,(dx,y+dy))
    moving=load(CYCLE/'shared_arms_weapon.png')
    angle={'low':-15,'raise':-7}.get(state,0)
    moving=moving.rotate(angle,resample=Image.Resampling.NEAREST,center=(28.5,31.5))
    rx=-1 if state in ('recoil','settle') else 0
    ry=-1 if state=='recoil' else 0
    # Both hands and rifle stay one asset; lag is relative to the shoulder, not
    # independent gun motion that would open the grip.
    ax=ARMS_SWAY[phase]+rx;ay=ARMS_BOB[phase]+ry
    frame.alpha_composite(moving,(ax,ay))
    if state=='fire':
        flash=Image.new('RGBA',(64,64));d=ImageDraw.Draw(flash)
        d.polygon([(53,28),(55,27),(55,29),(57,29),(55,30),(56,32),(53,30)],fill=(244,170,54,255))
        d.rectangle((53,29,55,30),fill=(255,238,185,255));frame.alpha_composite(flash,(ax,ay))
    # Preserve the whole source head/neck rectangle, at the reduced head bob.
    d=ImageDraw.Draw(frame);d.rectangle((27,20,37,29),fill=(0,0,0,0))
    head=load(CYCLE/f'{state}.png').crop((27,20,38,30))
    frame.alpha_composite(head,(27,20+bob))
    return frame


def gif(path,frames,durations,scale=4):
    rgb=[]
    for f in frames:
        bg=Image.new('RGBA',(64,64),(65,74,64,255));bg.alpha_composite(f)
        rgb.append(bg.convert('RGB').resize((64*scale,64*scale),Image.Resampling.NEAREST))
    atlas=Image.new('RGB',(256,len(rgb)*256))
    for i,im in enumerate(rgb):atlas.paste(im,(0,i*256))
    pal=atlas.quantize(colors=128,method=Image.Quantize.MEDIANCUT)
    q=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in rgb]
    q[0].save(path,save_all=True,append_images=q[1:],duration=durations,loop=0,disposal=2,optimize=False)

def project(lowers,uppers):
    layers=[dict(name=n,type=0,visible=True,locked=False,opacity=1.0,parent=-1,new_cels_linked=False)
            for n in ['Gait legs and pelvis','Common upper and rifle']]
    order=[(s,i) for s in STATES for i in range(8)]
    frames=[dict(duration=1.0,cels=[dict(opacity=1.,z_index=0,image_size='Vector2i(64, 64)') for _ in layers]) for _ in order]
    data=dict(pixelorama_version='v1.2.4-stable',pxo_version=8,size_x=64,size_y=64,color_mode=5,layers=layers,
              frames=frames,current_frame=0,current_layer=1,fps=10,tags=[],guides=[],brushes=[],reference_images=[],symmetry_points=[32,32],next_keyframe_id=0)
    for k,s in enumerate(STATES):data['tags'].append(dict(name=s,color='#b36b50',from_frame=k*8,to_frame=k*8+7))
    with zipfile.ZipFile(OUT/'rifle_walk.pxo','w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('data.json',json.dumps(data))
        for fi,(s,i) in enumerate(order,1):
            for li,im in enumerate((lowers[i],uppers[s,i]),1):z.writestr(f'image_data/frames/{fi}/layer_{li}',im.tobytes())

def main():
    OUT.mkdir(exist_ok=True)
    for state in STATES:load(CYCLE/f'{state}.png').save(OUT/f'{state}_stand.png')
    ref=np.array(load(BASE/'common_lower.png'));palette=np.unique(ref[ref[:,:,3]>0,:3],axis=0).astype(np.int32)
    lowers=[];sources={};uppers={};frames={};checks=[]
    for i in range(8):
        lower,src=lower_frame(i,palette);lowers.append(lower);sources[str(src.relative_to(ROOT))]=digest(src)
        lower.save(OUT/f'legs_{i}.png')
        for state in STATES:
            upper=upper_frame(state,BOB[i],i);uppers[state,i]=upper
            im=lower.copy();im.alpha_composite(upper);frames[state,i]=im;im.save(OUT/f'{state}_walk_{i}.png')
            a=np.array(im);base=np.array(load(CYCLE/f'{state}.png'))
            head=np.array(im.crop((27,20+BOB[i],38,30+BOB[i])))
            checks.append(dict(state=state,phase=i,head_equal=bool(np.array_equal(head,base[20:30,27:38])),
                alpha_binary=bool(set(np.unique(a[:,:,3]))<={0,255}),border_pixels=int(np.count_nonzero(a[[0,-1],:,3])+np.count_nonzero(a[:,[0,-1],3])),
                lower_shared=bool(np.array_equal(a[44:],np.array(lower)[44:]))))
    for state in ['low','aim']:
        gif(OUT/f'{state}_walk.gif',[frames[state,i] for i in range(8)],[100]*8)
    # Shot timing advances independently of the gait. Three shots every 320ms.
    sequence=[];timeline=[]
    for t in range(0,1600,20):
        phase=(t//100)%8;shot=t%320
        state='fire' if shot<40 else 'recoil' if shot<100 else 'settle' if shot<180 else 'aim'
        sequence.append(frames[state,phase]);timeline.append(dict(ms=t,phase=phase,state=state))
    gif(OUT/'moving_fire.gif',sequence,[20]*len(sequence))
    # Ground grid scrolls by actual distance; sprite stays camera-centred.
    ground=[]
    for entry,im in zip(timeline,sequence):
        canvas=Image.new('RGB',(640,280),(65,74,64));draw=ImageDraw.Draw(canvas)
        offset=entry['ms']/800*29*4
        draw.line((0,233,640,233),fill=(103,111,96))
        for x in range(-116,757,116):
            xx=round(x-offset%116);draw.line((xx,233,xx,241),fill=(134,140,119))
        scaled=im.resize((256,256),Image.Resampling.NEAREST);canvas.paste(scaled,(192,0),scaled)
        draw.text((12,12),f"MOVING FIRE / gait {entry['phase']} / {entry['state']}")
        draw.text((12,255),'29 native px / cycle | camera follows | game integration pending')
        ground.append(canvas)
    atlas=Image.new('RGB',(640,len(ground)*280))
    for i,im in enumerate(ground):atlas.paste(im,(0,i*280))
    pal=atlas.quantize(colors=128)
    q=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in ground]
    q[0].save(OUT/'moving_on_ground.gif',save_all=True,append_images=q[1:],duration=20,loop=0,disposal=2,optimize=False)
    sheet=Image.new('RGB',(8*192,3*208),(65,74,64));d=ImageDraw.Draw(sheet)
    for row,state in enumerate(['low','aim','recoil']):
        for i in range(8):
            im=frames[state,i].resize((192,192),Image.Resampling.NEAREST);sheet.paste(im,(i*192,row*208),im)
            d.text((i*192+3,row*208+192),f'{state} / {i}')
    sheet.save(OUT/'states_3x.png')
    project(lowers,uppers)
    report=dict(states=len(frames),checks=checks,sources=sources,bob=BOB,
                source_unchanged=all(digest(ROOT/p)==h for p,h in sources.items()),
                gait_advances_during_fire=all(e['phase']==(e['ms']//100)%8 for e in timeline),
                moving_fire_lower_shared=all(check['lower_shared'] for check in checks),
                root_recoil=False,game_integrated=False,claude_review='pending',foot_plant='not verified; gait source only')
    meta=json.loads((PRE/'hero_pistol_gait_v4/gait_meta.json').read_text(encoding='utf8'))
    stance={}
    for leg,indices in [('near',range(4)),('far',range(4,8))]:
        boots=meta[f'{leg}_boot']
        world=[boots[i][0]+3+i*29/8 for i in indices]
        stance[leg]={'frames':list(indices),'boot_world_x':world,'candidate_support_spread_px':max(world)-min(world)}
    report['contact_audit']={'method':'Inherited manual approximate boot centres; not a physical heel/toe contact solve',
        'stride_native_px':29,'held_frame_drift_native_px':29/8,'support':stance,'perfect_plant':False}
    (OUT/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    (OUT/'timeline.json').write_text(json.dumps(timeline,indent=2),encoding='utf8')
    assert report['source_unchanged'] and all(c['head_equal'] and c['alpha_binary'] and c['border_pixels']==0 and c['lower_shared'] for c in checks)
    print(json.dumps({k:v for k,v in report.items() if k not in ('checks','sources')}))

if __name__=='__main__':main()
