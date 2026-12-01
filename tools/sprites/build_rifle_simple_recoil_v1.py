"""Rigid gun-only kick from existing pixel artwork; no new firing posture."""
from pathlib import Path
from PIL import Image,ImageDraw
import json
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/characters/previews/hero_rifle_simple_recoil_v1'
OUT.mkdir(exist_ok=True)
source=ROOT/'assets/characters/previews/hero_original_rifle_connected_v1'
idle=ROOT/'assets/characters/previews/hero_original_rifle_redraw_v3/idle_candidate.png'
names=['idle']+[f'walk_{i}' for i in range(8)]
reports={}
for name in names:
    base=Image.open(idle if name=='idle' else source/f'{name}.png').convert('RGBA')
    gun=Image.new('RGBA',(64,64));body=base.copy();hands=Image.new('RGBA',(64,64));mask=set()
    # Actual visible rifle silhouette rows; retain skin/jacket in the body.
    spans={29:(35,45),30:(30,48),31:(30,46),32:(35,41),33:(37,40),34:(37,39),35:(37,39)}
    for y,(l,r) in spans.items():
        for x in range(l,r):
            rgba=base.getpixel((x,y));rr,g,b,a=rgba
            if not a or rr-g>22 or rr-b>30:continue
            gun.putpixel((x,y),rgba);mask.add((x,y))
            # Behind the shoulder stock is the existing dark shirt; beyond torso is empty.
            body.putpixel((x,y),(27,26,28,255) if x<36 and y>=30 else (0,0,0,0))
    for y in range(28,38):
        for x in range(26,48):
            r,g,b,a=base.getpixel((x,y))
            if a and r>125 and r>g*1.15:hands.putpixel((x,y),(r,g,b,a))
    kick=body.copy();kick.alpha_composite(gun,(-1,0));kick.alpha_composite(hands)
    base.save(OUT/f'{name}.png');kick.save(OUT/f'{name}_kick.png')
    if name=='idle':gun.save(OUT/'gun_layer.png')
    changes={(x,y) for y in range(64) for x in range(64) if base.getpixel((x,y))!=kick.getpixel((x,y))}
    allowed=mask|{(x-1,y) for x,y in mask}
    assert changes<=allowed
    assert base.crop((0,0,64,28)).tobytes()==kick.crop((0,0,64,28)).tobytes()
    assert base.crop((0,38,64,64)).tobytes()==kick.crop((0,38,64,64)).tobytes()
    reports[name]={'gun_pixels':len(mask),'changed_pixels':len(changes),'changed_only_in_gun_union':True,'head_lower_unchanged':True}
    if name=='idle':
        arr=[]
        for f in [base,kick,base]:
            bg=Image.new('RGB',(384,384),(66,75,64));z=f.resize((384,384),Image.Resampling.NEAREST);bg.paste(z,(0,0),z);arr.append(bg)
        arr[0].save(OUT/'gun_only_preview.gif',save_all=True,append_images=arr[1:],duration=[700,80,700],loop=0,disposal=2)
        sheet=Image.new('RGB',(768,420),(66,75,64));d=ImageDraw.Draw(sheet)
        for i,f in enumerate([base,kick]):
            d.text((i*384+12,8),['UNCHANGED BODY','GUN ONLY -1px'][i],fill=(230,224,210));z=f.resize((384,384),Image.Resampling.NEAREST);sheet.paste(z,(i*384,30),z)
        sheet.save(OUT/'comparison.png')
(OUT/'validation.json').write_text(json.dumps({'status':'GUN_ONLY_CANDIDATE','kick_px':1,'kick_ms':80,'frames':reports},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(reports,ensure_ascii=False))
