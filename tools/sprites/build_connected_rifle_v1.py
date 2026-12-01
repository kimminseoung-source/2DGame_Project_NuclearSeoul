"""Whole-frame rifle animation preparation. Never imports sword walk pixels."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,json,hashlib
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/characters/previews/hero_original_rifle_connected_v1'
BASE=ROOT/'assets/characters/previews/hero_original_rifle_redraw_v3/idle_candidate.png'
base=Image.open(BASE).convert('RGBA')
frames={}
info={}
for group,cols,rows,names in [('walk',4,2,[f'walk_{i}' for i in range(8)]),('fire',3,1,['aim','recoil','recover'])]:
    raw=Image.open(OUT/f'raw_{group}.png').convert('RGBA');cells=[];boxes=[]
    for i in range(cols*rows):
        x,y=i%cols,i//cols
        a=np.array(raw.crop((raw.width*x//cols,raw.height*y//rows,raw.width*(x+1)//cols,raw.height*(y+1)//rows)))
        a[a[:,:,3]<128]=0;a[a[:,:,3]>=128,3]=255
        c=Image.fromarray(a);cells.append(c);boxes.append(c.getbbox())
    height=max(b[3] for b in boxes)-min(b[1] for b in boxes)
    scale=37/height
    for name,c,b in zip(names,cells,boxes):
        a=np.array(c);top=b[1];yy,xx=np.where(a[top:top+3,:,3]>0)
        center=float(np.median(xx));small=c.resize((round(c.width*scale),round(c.height*scale)),Image.Resampling.NEAREST)
        f=Image.new('RGBA',(64,64));f.paste(small,(32-round(center*scale),21-round(top*scale)))
        # User requested fixed head, preserving exact original face; no waist/leg splice.
        if name in ('recoil','recover'):
            # Register the entire pose to the aim feet, not an arm/waist cut.
            registered=Image.new('RGBA',(64,64));registered.paste(f,(-1,0));f=registered
        f.paste(base.crop((0,0,64,28)),(0,0));f.save(OUT/f'{name}.png');frames[name]=f
    info[group]={'scale':scale,'boxes':boxes,'sha256':hashlib.sha256((OUT/f'raw_{group}.png').read_bytes()).hexdigest()}
for name,src in [('idle',BASE),('raise',ROOT/'assets/characters/previews/hero_original_rifle_shoulder_v5/raise.png')]:
    frames[name]=Image.open(src).convert('RGBA');frames[name].save(OUT/f'{name}.png')
def board(names,path,cols):
    rows=(len(names)+cols-1)//cols;im=Image.new('RGB',(cols*256,rows*282),(66,75,64));d=ImageDraw.Draw(im)
    for i,n in enumerate(names):
        x,y=i%cols*256,i//cols*282;d.text((x+8,y+6),n,fill=(230,224,210));z=frames[n].resize((256,256),Image.Resampling.NEAREST);im.paste(z,(x,y+24),z)
    im.save(OUT/path)
board([f'walk_{i}' for i in range(8)],'walk_sheet_4x.png',4)
board(['idle','raise','aim','recoil','recover'],'fire_sheet_4x.png',5)
for name,keys,ms in [('walk',[f'walk_{i}' for i in range(8)],[100]*8),('fire',['idle','raise','aim','recoil','recover','aim','idle'],[500,100,350,60,90,400,500])]:
    arr=[]
    for k in keys:
        bg=Image.new('RGB',(384,384),(66,75,64));z=frames[k].resize((384,384),Image.Resampling.NEAREST);bg.paste(z,(0,0),z);arr.append(bg)
    arr[0].save(OUT/f'{name}.gif',save_all=True,append_images=arr[1:],duration=ms,loop=0,disposal=2)
report={'status':'PENDING_VISUAL_REVIEW','method':'Whole rifle-frame resize; original fixed head only. NO sword lower-body copy, NO rectangular recoil shift.','source_info':info,'frames':{}}
for n,f in frames.items():
    a=np.array(f);report['frames'][n]={'bbox':f.getbbox(),'head_equal':bool(np.array_equal(a[:28],np.array(base)[:28])),'alpha':np.unique(a[:,:,3]).tolist(),'edge_clip':bool(np.any(a[0,:,3]) or np.any(a[-1,:,3]) or np.any(a[:,0,3]) or np.any(a[:,-1,3]))}
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report['frames'],ensure_ascii=False))
