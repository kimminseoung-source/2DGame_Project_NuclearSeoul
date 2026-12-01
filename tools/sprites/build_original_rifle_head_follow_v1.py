"""Animate the existing native head layer without redrawing identity or legs."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
import json,zipfile

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'assets/characters/previews/hero_original_rifle_shoulder_v5'
OUT=ROOT/'assets/characters/previews/hero_original_rifle_head_follow_v1'
OUT.mkdir(exist_ok=True)
names=['idle','raise','aim']
poses={n:Image.open(SOURCE/f'{n}.png').convert('RGBA') for n in names}
head=Image.new('RGBA',(64,64));head.paste(poses['idle'].crop((0,0,64,28)),(0,0))
specs=[('idle',0),('anticipate',1),('raise',1),('aim',1),('lower',1),('settle',1),('idle',0)]
source_names=['idle','idle','raise','aim','raise','idle','idle']
durations=[500,70,100,650,130,90,500]
frames=[]
for i,((label,dx),source_name) in enumerate(zip(specs,source_names)):
    f=poses[source_name].copy()
    f.paste((0,0,0,0),(0,0,64,28))
    f.alpha_composite(head,(dx,0))
    f.save(OUT/f'{i:02d}_{label}.png')
    frames.append(f)
gifs=[]
for f in frames:
    bg=Image.new('RGB',(384,384),(66,75,64));z=f.resize((384,384),Image.Resampling.NEAREST);bg.paste(z,(0,0),z);gifs.append(bg)
gifs[0].save(OUT/'head_follow_preview.gif',save_all=True,append_images=gifs[1:],duration=durations,loop=0,disposal=2)
board=Image.new('RGB',(960,420),(66,75,64));d=ImageDraw.Draw(board)
for i,(label,f) in enumerate([('IDLE',frames[0]),('HEAD LEADS / RAISE',frames[2]),('SHOULDER READY',frames[3])]):
    d.text((i*320+12,12),label,fill=(230,224,210));z=f.resize((384,384),Image.Resampling.NEAREST);board.paste(z,(i*320-32,30),z)
board.save(OUT/'poses_6x.png')
layers=[{'name':n,'type':0,'visible':True,'locked':lock,'opacity':1.0,'parent':-1,'new_cels_linked':False} for n,lock in [('Fixed lower body',True),('Upper body and gun',False),('Head original - animated',False)]]
data={'pixelorama_version':'v1.2.4-stable','pxo_version':8,'size_x':64,'size_y':64,'color_mode':5,'layers':layers,'frames':[{'duration':ms/10,'cels':[{'opacity':1.0,'z_index':0,'image_size':'Vector2i(64, 64)'} for _ in layers]} for ms in durations],'current_frame':0,'current_layer':2,'fps':100,'tags':[],'guides':[],'brushes':[],'reference_images':[],'symmetry_points':[32,32],'next_keyframe_id':0}
with zipfile.ZipFile(OUT/'head_follow_editable.pxo','w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('data.json',json.dumps(data,ensure_ascii=False))
    for i,f in enumerate(frames,1):
        parts=[]
        for y0,y1 in [(42,64),(28,42),(0,28)]:
            layer=Image.new('RGBA',(64,64));layer.paste(f.crop((0,y0,64,y1)),(0,y0));parts.append(layer)
        for li,part in enumerate(parts,1):z.writestr(f'image_data/frames/{i}/layer_{li}',part.tobytes())
report={'status':'HEAD_FOLLOW_TRIAL_NOT_FINAL','method':'Original head translated forward 1 native pixel. Anticipates raising by70ms; returns90ms after arms. No AI head redesign, no head rotation or neck deformation.','source':str(SOURCE.relative_to(ROOT)),'timing_ms':durations,'frames':[],'limits':['Head translation only, no actual chin-down articulation','Weapon shape differences from v5 remain','No firing/walking/game integration or user approval']}
for f,(label,dx),source_name in zip(frames,specs,source_names):
    a=np.array(f);b=np.array(poses[source_name]);restored=Image.new('RGBA',(64,28));restored.paste(f.crop((dx,0,64,28)),(0,0))
    report['frames'].append({'label':label,'head_dx':dx,'lower_equal':bool(np.array_equal(a[42:],b[42:])),'upper_equal':bool(np.array_equal(a[28:42],b[28:42])),'head_pixels_preserved':bool(np.array_equal(np.array(restored),np.array(head.crop((0,0,64,28))))),'bbox':f.getbbox()})
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report['frames'],ensure_ascii=False))
