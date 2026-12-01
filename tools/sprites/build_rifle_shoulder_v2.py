"""Native editable sprite pose repair: coherent shoulder/arms, immutable head/legs.

Uses the existing editable pixel assets, not a newly generated character.
"""
from pathlib import Path
import json, hashlib, zipfile
import numpy as np
from PIL import Image, ImageDraw
from build_rifle_walk_v1 import gif

ROOT=Path(__file__).resolve().parents[2]
PRE=ROOT/'assets/characters/previews'
BASE=PRE/'hero_unified_no_bandage_v1'
CYCLE=PRE/'hero_rifle_cycle_v1'
OLD=PRE/'hero_rifle_walk_v2'
OUT=PRE/'hero_rifle_shoulder_v2'
STATES=['low','raise','seat','aim','fire','recoil','settle']
SKIN=(208,139,98,255);LIGHT=(225,164,121,255);SHADE=(113,71,56,255)
DARK=(29,24,24,255);METAL=(83,80,76,255);EDGE=(119,115,107,255)

def load(p):return Image.open(p).convert('RGBA')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def upper(state):
    raw=np.array(load(CYCLE/'body_under_arms.png'));raw[:30]=0;raw[40:]=0
    im=Image.fromarray(raw);d=ImageDraw.Draw(im)
    # A continuous fixed pelvis/jacket anchor replaces all per-row shears.
    original=np.array(load(BASE/'rifle_aim.png'))
    for y,xs in [(40,[26,27,28,35,36,37]),(41,[26,27,28,36,37]),(42,[27,28,36])]:
        for x in xs:d.point((x,y),fill=tuple(original[y,x]))
    kind=state if state in ('low','raise','seat') else 'aim'
    slope={'low':.22,'raise':.10,'seat':.05,'aim':0}[kind]
    start={'low':33,'raise':31,'seat':30,'aim':29}[kind]
    def line_y(x):
        lift=-1 if state=='recoil' and x>=39 else 0
        return start+round((x-35)*slope)+lift
    grip_y=line_y(36)+3;support_y=line_y(43)+2
    elbow_y={'low':39,'raise':37,'seat':36,'aim':36}[kind]
    # Both complete arm contours are redrawn for each weapon pose. They never
    # translate independently of a sheared torso during the walk.
    d.polygon([(26,32),(28,32),(30,elbow_y-2),(35,grip_y-1),(37,grip_y),
               (36,grip_y+2),(30,elbow_y+2),(27,elbow_y+1),(25,35)],fill=SHADE)
    d.polygon([(27,33),(28,33),(30,elbow_y),(35,grip_y),(36,grip_y+1),
               (30,elbow_y+1),(28,elbow_y)],fill=SKIN)
    d.line([(28,elbow_y),(30,elbow_y),(35,grip_y)],fill=LIGHT,width=1)
    d.polygon([(35,32),(37,33),(39,elbow_y),(42,support_y),(44,support_y-1),
               (45,support_y),(44,support_y+2),(40,elbow_y+3),(37,elbow_y+2),(34,34)],fill=SHADE)
    d.polygon([(36,33),(38,34),(39,elbow_y+1),(43,support_y),(44,support_y),
               (43,support_y+1),(40,elbow_y+2),(38,elbow_y+1)],fill=SKIN)
    d.line([(39,elbow_y+1),(43,support_y)],fill=LIGHT,width=1)
    # Short buttstock joins the receiver to the same shoulder pocket in aim.
    sy=line_y(35)
    d.polygon([(29,sy+1),(35,sy),(38,sy),(38,sy+2),(34,sy+2),(30,sy+4),(28,sy+4),(28,sy+1)],fill=DARK)
    d.line([(29,sy+1),(34,sy+1),(36,sy)],fill=METAL,width=1)
    d.line([(29,sy+2),(29,sy+3)],fill=EDGE,width=1)
    for x in range(35,53):
        y=line_y(x)
        d.line((x,y,x,y+(2 if x<44 else 1)),fill=DARK)
        if x<47:d.point((x,y),fill=EDGE if x in (36,37,40,41,42,43) else METAL)
    d.line((49,line_y(49)-1,49,line_y(49)),fill=DARK)
    d.rectangle((52,line_y(52)-1,53,line_y(52)+1),fill=DARK)
    # Magazine and trigger grip sit under the receiver, hands overlay only the
    # contact pixels; the support hand does not float beside the handguard.
    my=line_y(40)
    d.polygon([(39,my+2),(42,my+2),(41,my+6),(39,my+6)],fill=DARK)
    d.line((40,my+3,40,my+5),fill=METAL)
    d.line((36,grip_y-1,36,grip_y+2),fill=DARK,width=1)
    d.point((35,grip_y),fill=LIGHT);d.point((35,grip_y+1),fill=SKIN)
    d.point((36,grip_y),fill=SKIN)
    d.line((42,support_y,44,support_y),fill=LIGHT,width=1)
    d.point((44,support_y-1),fill=SKIN)
    # Neck and identity use the exact approved pixels, not the rejected AI face.
    head=load(BASE/'rifle_aim.png').crop((27,20,38,30))
    d.rectangle((27,20,37,29),fill=(0,0,0,0));im.alpha_composite(head,(27,20))
    if state=='fire':
        yy=line_y(53)
        d.polygon([(54,yy-1),(56,yy-2),(56,yy),(58,yy),(56,yy+1),(57,yy+3),(54,yy+1)],fill=(244,170,54,255))
        d.point((55,yy),fill=(255,238,185,255))
    return im,{'muzzle':[53,line_y(53)],'buttstock_contact':[28,sy+2],
               'trigger_hand':[35,grip_y],'support_hand':[43,support_y]}

def pxo(lowers,uppers):
    layers=[dict(name=n,type=0,visible=True,locked=False,opacity=1.,parent=-1,new_cels_linked=False)
            for n in ['Preserved gait and pelvis','Connected shoulder pose']]
    order=[(s,i) for s in STATES for i in range(8)]
    data=dict(pixelorama_version='v1.2.4-stable',pxo_version=8,size_x=64,size_y=64,color_mode=5,layers=layers,
              frames=[dict(duration=1.,cels=[dict(opacity=1.,z_index=0,image_size='Vector2i(64, 64)') for _ in layers]) for _ in order],
              current_frame=0,current_layer=1,fps=10,tags=[],guides=[],brushes=[],reference_images=[],symmetry_points=[32,32],next_keyframe_id=0)
    with zipfile.ZipFile(OUT/'rifle_shoulder.pxo','w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('data.json',json.dumps(data))
        for j,(s,i) in enumerate(order,1):
            for k,im in enumerate((lowers[i],uppers[s]),1):z.writestr(f'image_data/frames/{j}/layer_{k}',im.tobytes())

def main():
    OUT.mkdir(exist_ok=True)
    source_paths=[BASE/'rifle_aim.png',CYCLE/'body_under_arms.png']+[OLD/f'legs_{i}.png' for i in range(8)]
    before={str(p.relative_to(ROOT)):sha(p) for p in source_paths}
    lowers=[load(OLD/f'legs_{i}.png') for i in range(8)]
    up={};frames={};points={};checks=[]
    for state in STATES:
        up[state],points[state]=upper(state);up[state].save(OUT/f'{state}_upper.png')
        stand=load(BASE/'common_lower.png');stand.alpha_composite(up[state]);stand.save(OUT/f'{state}_stand.png')
        for i,lower in enumerate(lowers):
            im=lower.copy();im.alpha_composite(up[state]);frames[state,i]=im;im.save(OUT/f'{state}_walk_{i}.png')
            a=np.array(im);old=np.array(load(OLD/f'aim_walk_{i}.png'));head=np.array(load(BASE/'rifle_aim.png'))[20:30,27:38]
            checks.append(dict(state=state,phase=i,head_exact=bool(np.array_equal(a[20:30,27:38],head)),
                legs_exact=bool(np.array_equal(a[44:],old[44:])),alpha_binary=bool(set(np.unique(a[:,:,3]))<={0,255}),
                border_pixels=int(np.count_nonzero(a[[0,-1],:,3])+np.count_nonzero(a[:,[0,-1],3]))))
    timing=[('low',600),('raise',80),('seat',80),('aim',500),('fire',40),('recoil',70),('settle',100),('aim',500),('seat',80),('raise',80),('low',500)]
    gif(OUT/'shoulder_cycle.gif',[load(OUT/f'{s}_stand.png') for s,_ in timing],[t for _,t in timing])
    gif(OUT/'aim_walk.gif',[frames['aim',i] for i in range(8)],[100]*8)
    gif(OUT/'low_walk.gif',[frames['low',i] for i in range(8)],[100]*8)
    timeline=[];moving=[]
    for t in range(0,1600,20):
        i=(t//100)%8;r=t%320;s='fire' if r<40 else 'recoil' if r<110 else 'settle' if r<210 else 'aim'
        moving.append(frames[s,i]);timeline.append(dict(ms=t,phase=i,state=s))
    gif(OUT/'moving_fire.gif',moving,[20]*len(moving))
    sheet=Image.new('RGB',(len(STATES)*256,278),(65,74,64));d=ImageDraw.Draw(sheet)
    for j,s in enumerate(STATES):
        im=load(OUT/f'{s}_stand.png').resize((256,256),Image.Resampling.NEAREST);sheet.paste(im,(j*256,0),im);d.text((j*256+8,256),s)
    sheet.save(OUT/'states_4x.png')
    pxo(lowers,up)
    report=dict(states=len(STATES)*8,checks=checks,sources=before,sources_unchanged=all(sha(ROOT/p)==h for p,h in before.items()),
                connected_upper_fixed_for_all_gait_phases=True,independent_torso_arm_shift=False,
                pixelorama_roundtrip='pending',visual_naturalness='user/Claude review pending',game_integration='trial only')
    assert report['sources_unchanged'] and all(c['head_exact'] and c['legs_exact'] and c['alpha_binary'] and c['border_pixels']==0 for c in checks)
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    (OUT/'anchors.json').write_text(json.dumps(points,indent=2),encoding='utf8')
    (OUT/'timeline.json').write_text(json.dumps(timeline,indent=2),encoding='utf8')
    print(f'{len(checks)} states: head/legs exact, binary alpha, borders clear; independent arm/torso shift removed')

if __name__=='__main__':main()
