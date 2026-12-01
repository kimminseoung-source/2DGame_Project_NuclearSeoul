"""Foot-registered whole-body shot response; no body-part splicing."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,json
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/characters/previews/hero_rifle_coordinated_shot_v1'
raw=Image.open(OUT/'raw.png').convert('RGBA');cells=[]
for i in range(3):
    a=np.array(raw.crop((raw.width*i//3,0,raw.width*(i+1)//3,raw.height)));a[a[:,:,3]<128]=0;a[a[:,:,3]>=128,3]=255;cells.append(Image.fromarray(a))
scale=37/max(c.getbbox()[3]-c.getbbox()[1] for c in cells)
frames=[];names=['aim','recoil','recover']
for name,c in zip(names,cells):
    s=c.resize((round(c.width*scale),round(c.height*scale)),Image.Resampling.NEAREST)
    b=s.getbbox();a=np.array(s);yy,xx=np.where(a[b[3]-2:b[3],:,3]>0);cx=(xx.min()+xx.max())/2
    f=Image.new('RGBA',(64,64));f.paste(s,(round(32-cx),58-b[3]));frames.append(f)
# Register whole poses to their planted feet; no independent upper/lower alignment.
reference=np.array(frames[0])[54:58,:,3]>0
for i in (1,2):
    best=None
    for dx in range(-2,3):
        f=Image.new('RGBA',(64,64));f.paste(frames[i],(dx,0));mask=np.array(f)[54:58,:,3]>0
        score=int(np.logical_xor(mask,reference).sum())+10*int(np.logical_xor(mask[-1],reference[-1]).sum())
        if best is None or (score,abs(dx))<(best[0],abs(best[1])):best=(score,dx,f)
    frames[i]=best[2]
for n,f in zip(names,frames):f.save(OUT/f'{n}.png')
sheet=Image.new('RGB',(960,420),(66,75,64));d=ImageDraw.Draw(sheet)
for i,(n,f) in enumerate(zip(names,frames)):
    d.text((i*320+12,10),n.upper(),fill=(230,224,210));z=f.resize((384,384),Image.Resampling.NEAREST);sheet.paste(z,(i*320-32,30),z)
sheet.save(OUT/'poses_6x.png')
sequence=[0,1,2,0];durations=[600,60,90,600]
for zoom in [3,6]:
    arr=[]
    for j in sequence:
        bg=Image.new('RGB',(64*zoom,64*zoom),(66,75,64));z=frames[j].resize(bg.size,Image.Resampling.NEAREST);bg.paste(z,(0,0),z);arr.append(bg)
    arr[0].save(OUT/f'shot_{zoom}x.gif',save_all=True,append_images=arr[1:],duration=durations,loop=0,disposal=2)
report={'status':'VISUAL_REVIEW_PENDING','method':'Whole poses, common scale, ground registration; no sword pixels, no waist/arm rectangular cut','body_motion_allowed':True,'duration_ms':durations,'frames':{}}
for n,f in zip(names,frames):
    a=np.array(f);report['frames'][n]={'bbox':f.getbbox(),'floor_x':np.where(a[57,:,3]>0)[0].tolist(),'foot_mask_diff_vs_aim':int(np.logical_xor(a[54:58,:,3]>0,reference).sum())}
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
