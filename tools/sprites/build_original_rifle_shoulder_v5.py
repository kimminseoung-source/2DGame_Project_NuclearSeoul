"""Native-v3-referenced keypose trial; no game changes or synthetic limb drawing."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
import hashlib, json, zipfile

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/characters/previews/hero_original_rifle_shoulder_v5'
BASE=ROOT/'assets/characters/previews/hero_original_rifle_redraw_v3/idle_candidate.png'
base=Image.open(BASE).convert('RGBA')
frames=[base]
source_info={}
for name in ['raise','aim']:
    source=OUT/f'raw_{name}.png'
    raw=Image.open(source).convert('RGBA')
    a=np.array(raw);a[a[:,:,3]<128]=0;a[a[:,:,3]>=128,3]=255
    clean=Image.fromarray(a)
    # Both generated files have the same canvas/character framing.
    # One shared crop and one shared resize; no per-frame body scaling.
    sprite=clean.crop((410,410,942,1137)).resize((27,37),Image.Resampling.NEAREST)
    frame=Image.new('RGBA',(64,64));frame.paste(sprite,(21,21))
    frame.paste(base.crop((0,0,64,28)),(0,0))
    frame.paste(base.crop((0,42,64,64)),(0,42))
    frames.append(frame)
    source_info[name]={'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'size':raw.size,'alpha_bbox':clean.getbbox()}
names=['idle','raise','aim']
for name,f in zip(names,frames):f.save(OUT/f'{name}.png')
sheet=Image.new('RGB',(960,420),(66,75,64));d=ImageDraw.Draw(sheet)
for i,(name,f) in enumerate(zip(names,frames)):
    d.text((i*320+16,12),name.upper(),fill=(230,224,210))
    z=f.resize((384,384),Image.Resampling.NEAREST);sheet.paste(z,(i*320-32,30),z)
sheet.save(OUT/'poses_6x.png')
sequence=[0,1,2,2,1,0]
timing=[550,100,200,500,130,550]
gif=[]
for idx in sequence:
    bg=Image.new('RGB',(384,384),(66,75,64));z=frames[idx].resize((384,384),Image.Resampling.NEAREST);bg.paste(z,(0,0),z);gif.append(bg)
gif[0].save(OUT/'shoulder_preview.gif',save_all=True,append_images=gif[1:],duration=timing,loop=0,disposal=2)
grid=Image.new('RGB',(640,210),(66,75,64));d=ImageDraw.Draw(grid)
for i,(name,f) in enumerate(zip(names,frames)):
    d.text((i*210+8,8),name.upper(),fill=(230,224,210));z=f.resize((192,192),Image.Resampling.NEAREST);grid.paste(z,(i*210,18),z)
grid.save(OUT/'poses_3x.png')
report={'status':'REVIEW_CANDIDATE_NOT_FINAL','sources':source_info,'shared_crop':[410,410,942,1137],'resize':[27,37],'canvas':[64,64],'frames':{},'sequence':sequence,'duration_ms':timing,'limits':['Rifle stock/receiver thickness varies','Aiming remains a raised ready pose; sight/cheek alignment unapproved','Firing grip readability needs visual work','No firing/walking/game integration or final approval']}
for name,f in zip(names,frames):
    a=np.array(f);b=np.array(base)
    report['frames'][name]={'head_equal':bool(np.array_equal(a[:28],b[:28])),'lower_equal':bool(np.array_equal(a[42:],b[42:])),'alpha':np.unique(a[:,:,3]).tolist(),'bbox':f.getbbox(),'edge_clipped':bool(np.any(a[0,:,3]) or np.any(a[-1,:,3]) or np.any(a[:,0,3]) or np.any(a[:,-1,3]))}
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
# Editable project: fixed head/lower body and independent upper-pose layer.
layers=[{'name':name,'type':0,'visible':True,'locked':locked,'opacity':1.0,'parent':-1,'new_cels_linked':locked}
        for name,locked in [('Original lower - locked',True),('Arms jacket rifle - edit',False),('Original head - locked',True)]]
for i in (0,2):layers[i]['link_sets']=[{'cels':[0,1,2],'hue':0.15}]
data={'pixelorama_version':'v1.2.4-stable','pxo_version':8,'size_x':64,'size_y':64,'color_mode':5,
      'layers':layers,'frames':[{'duration':dur,'cels':[{'opacity':1.0,'z_index':0,'image_size':'Vector2i(64, 64)'} for _ in layers]} for dur in (6.,1.,7.)],
      'current_frame':0,'current_layer':1,'fps':10,'tags':[],'guides':[],'brushes':[],'reference_images':[],
      'symmetry_points':[32,32],'next_keyframe_id':0}
with zipfile.ZipFile(OUT/'shoulder_editable.pxo','w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('data.json',json.dumps(data,ensure_ascii=False))
    for fi,f in enumerate(frames,1):
        lower=Image.new('RGBA',(64,64));lower.paste(base.crop((0,42,64,64)),(0,42))
        upper=Image.new('RGBA',(64,64));upper.paste(f.crop((0,28,64,42)),(0,28))
        head=Image.new('RGBA',(64,64));head.paste(base.crop((0,0,64,28)),(0,0))
        for li,im in enumerate([lower,upper,head],1):z.writestr(f'image_data/frames/{fi}/layer_{li}',im.tobytes())
print(json.dumps(report['frames'],ensure_ascii=False))
