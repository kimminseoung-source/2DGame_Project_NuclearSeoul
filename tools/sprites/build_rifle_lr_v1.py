from pathlib import Path
from PIL import Image, ImageDraw, ImageOps, ImageChops
import hashlib, json

P=Path(__file__).resolve().parents[2]
PRE=P/'assets/characters/previews'
OUT=PRE/'hero_rifle_lr_v1'
OUT.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sources={'aim':[PRE/'hero_rifle_mocap_reference_v1/redraw/aim_96.png'],
 'walk':sorted((PRE/'hero_rifle_mocap_motion_v1/redraw/walk').glob('[0-9][0-9].png')),
 'fire':sorted((PRE/'hero_rifle_mocap_motion_v1/redraw/fire_v2').glob('[0-9][0-9].png'))}
assert [len(sources[k]) for k in ['aim','walk','fire']]==[1,8,3]
before={str(p.relative_to(P)):sha(p) for paths in sources.values() for p in paths}
frames={};states={};checks=[]
for state,paths in sources.items():
 frames[state]=[]
 for facing in ['right','left']:
  folder=OUT/facing/state;folder.mkdir(parents=True,exist_ok=True)
  strip=Image.new('RGBA',(96*len(paths),96))
  for i,path in enumerate(paths):
   original=Image.open(path).convert('RGBA')
   assert original.size==(96,96)
   im=original if facing=='right' else ImageOps.mirror(original)
   dest=folder/f'{i:02d}.png';im.save(dest)
   actual=Image.open(dest).convert('RGBA')
   assert actual.tobytes()==im.tobytes()
   bbox=actual.getbbox();assert bbox and bbox[0]>0 and bbox[1]>0 and bbox[2]<96 and bbox[3]<96
   assert set(actual.getchannel('A').get_flattened_data())=={0,255}
   checks.append({'file':str(dest.relative_to(OUT)),'sha256':sha(dest),'bbox':bbox,'binary_alpha':True,'source_identical_or_exact_mirror':True})
   strip.paste(im,(i*96,0))
   if facing=='right':frames[state].append(im)
  strip.save(OUT/facing/f'{state}_strip.png')
 states[state]={'count':len(paths),'right':[f'right/{state}/{i:02d}.png' for i in range(len(paths))],'left':[f'left/{state}/{i:02d}.png' for i in range(len(paths))],'duration_ms':[170]*8 if state=='walk' else ([220,70,320] if state=='fire' else [500]),'timing_status':'trial; game weapon rate must be handled separately' if state=='fire' else 'reference preview timing'}
assert frames['fire'][0].tobytes()==frames['fire'][2].tobytes()==frames['aim'][0].tobytes()
sequence=[('aim',0,500)]+[('walk',i,170) for i in range(8)]+[('fire',i,d) for i,d in enumerate([220,70,320])]+[('aim',0,350)]
movie=[];durations=[]
for state,i,dt in sequence:
 canvas=Image.new('RGB',(640,420),'#424b40');draw=ImageDraw.Draw(canvas)
 draw.text((12,10),'LEFT / MIRRORED',(230,224,210));draw.text((332,10),'RIGHT / APPROVED',(230,224,210))
 draw.text((12,32),f'IN-PLACE PREVIEW: {state.upper()} {i+1}',(230,224,210))
 r=frames[state][i];l=ImageOps.mirror(r)
 for image,x in [(l,12),(r,332)]:
  up=image.resize((288,288),Image.Resampling.NEAREST);canvas.paste(up,(x,55),up)
  small=image.resize((54,54),Image.Resampling.NEAREST);canvas.paste(small,(x+117,350),small)
 movie.append(canvas);durations.append(dt)
movie[0].save(OUT/'preview.gif',save_all=True,append_images=movie[1:],duration=durations,loop=0,disposal=2)
movie[3].save(OUT/'preview.png')
after={str(p.relative_to(P)):sha(p) for paths in sources.values() for p in paths}
assert before==after
manifest={'status':'user-approved motion exported to left/right; game integration pending','cell':[96,96],'layout':'strips left-to-right chronological; filenames start00','left_method':'exact horizontal pixel mirror; left shoulder accepted by user2026-12-01','states':states,'source_sha256':before,'limits':['No up/down, moving-fire-specific recoil, reload, hurt or death art in this pack.','Existing overlapped legs and small peak costume/weapon changes remain; no redraw performed.','In-place preview, not actual movement/foot-slip or input integration validation.','Muzzle positions and game pivot must be measured during Claude integration; no guessed coordinates provided.']}
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'validation.json').write_text(json.dumps({'status':'EXPORT_CHECKS_PASS_NOT_GAME_QA','png_count':len(checks),'source_unchanged':before==after,'fire_returns_exact_aim':True,'checks':checks},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'output':str(OUT),'png_count':len(checks),'state_counts':{k:len(v) for k,v in frames.items()},'source_unchanged':before==after,'exact_mirror':True},ensure_ascii=False))
