"""Read-only independent artifact checks, writes only review/ results."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from collections import Counter
import hashlib, itertools, json, math

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[3]
V = json.loads((OUT/'validation.json').read_text(encoding='utf-8'))
PALETTE = {tuple(bytes.fromhex(c)) for c in ['1B2026','262D35','3A434D','525C66','6E7780','8C949B','B4B8B8','5A4A3C','7A6048','4E7A2A','9BD13A','D8F659','8E2A22','B8392C','D9822B','F2B544','E6E0D2','22201E']}
font = ImageFont.truetype(str(ROOT/'assets/fonts/galmuri/Galmuri11.ttf'),11)
result = {'reviewer':'GPT independent review, not Claude or user approval', 'area':{},'texts':{},'images':{},'health_pixels':{},'issues':[]}

for key,regs in V['regions'].items():
    if key not in V['hud_area_percent']: continue
    mp=OUT/(key+'_ui_mask.png')
    saved=Image.open(mp).convert('L')
    m=Image.new('L',saved.size)
    d=ImageDraw.Draw(m)
    for reg in regs:
        x,y,r,b=reg['box'];d.rectangle((x,y,r-1,b-1),fill=255)
    area=100*m.histogram()[255]/(m.width*m.height)
    matches=m.tobytes()==saved.tobytes()
    result['area'][key]={'percent':round(area,4),'matches_saved_mask':matches}
    if area>15 or not matches:result['issues'].append('Area/mask: '+key)

for key,texts in V['text_boxes'].items():
    problems=[]
    for t in texts:
        x,y,r,b=t['box'];bb=font.getbbox(t['text']);scale=t['scale']
        if r-x != math.ceil(font.getlength(t['text']))*scale or b-y != (bb[3]-bb[1])*scale:
            problems.append('Incorrect actual font dimensions: '+t['text'])
        if 'limit' in t:
            l,tt,rr,bb=t['limit']
            if not (x>=l and y>=tt and r<=rr and b<=bb):problems.append('Overflow: '+t['text'])
    for a,b in itertools.combinations(texts,2):
        x=max(a['box'][0],b['box'][0]);y=max(a['box'][1],b['box'][1]);r=min(a['box'][2],b['box'][2]);bb=min(a['box'][3],b['box'][3])
        if r>x and bb>y:problems.append('Text overlap: '+a['text']+' / '+b['text'])
    result['texts'][key]={'count':len(texts),'issues':problems}
    result['issues'].extend(key+': '+p for p in problems)

required={'layout.png':(960,540),'hud.png':(960,540),'hud_native_1280.png':(1280,720),'hud_day.png':(960,540),'hud_day_native_1280.png':(1280,720),'levelup.png':(960,540),'levelup_native_1280.png':(1280,720)}
for name,size in required.items():
    p=OUT/name
    if not p.exists():result['issues'].append('Missing: '+name);continue
    im=Image.open(p).convert('RGB');counts=Counter(im.getdata())
    stat={'size':list(im.size),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'pure_black':counts[(0,0,0)],'pure_white':counts[(255,255,255)],'full_outside_palette_pixels':sum(n for c,n in counts.items() if c not in PALETTE)}
    if im.size!=size:result['issues'].append('Size: '+name)
    mp=OUT/(p.stem+'_ui_mask.png')
    if mp.exists():
        m=Image.open(mp).convert('L');ui=Counter(c for c,a in zip(im.getdata(),m.getdata()) if a)
        bad={str(c):n for c,n in ui.items() if c not in PALETTE}
        stat['ui_outside_palette']=bad
        if bad:result['issues'].append('UI palette: '+name)
    result['images'][name]=stat

for state in ['normal','hit','low','empty','reload','loaded','expanded','tune1','tune2','bleed_hit','instant']:
    p=OUT/'states'/(state+'.png')
    if not p.exists():result['issues'].append('Missing state: '+state);continue
    im=Image.open(p).convert('RGB')
    fills=[]
    for i in range(16):fills.append(sum(im.getpixel((100+i*10+dx,38))==(184,57,44) for dx in range(8)))
    result['health_pixels'][state]=fills
    if state in ['normal','hit','empty','reload','loaded','expanded','tune1','tune2','bleed_hit','instant'] and fills!=[8]*9+[5]+[0]*6:
        result['issues'].append('60% partial health pixels: '+state)

result['levelup_palette']={}
for p in sorted(OUT.glob('levelup*.png')):
    im=Image.open(p).convert('RGB')
    bench=im.crop((24,82,im.width-24,im.height-34))
    bad=sum(n for c,n in Counter(bench.getdata()).items() if c not in PALETTE)
    full_bad=sum(n for c,n in Counter(im.getdata()).items() if c not in PALETTE)
    result['levelup_palette'][p.name]={'workbench_ui_outside_palette_pixels':bad,'full_outside_palette_pixels_due_to_background_dimming':full_bad}
    if bad:result['issues'].append('Workbench palette: '+p.name)

baseline=OUT/'raw/protected_before.json'
if baseline.exists():
    before=json.loads(baseline.read_text(encoding='utf-8'))
    changed=[p for p,h in before.items() if not (ROOT/p).exists() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    result['protected_files']={'checked':len(before),'changed':changed}
    result['issues'].extend('Protected file changed: '+p for p in changed)

result['numeric_pass']=not result['issues']
(OUT/'review/independent_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'numeric_pass':result['numeric_pass'],'issues':result['issues'],'max_area':max(x['percent'] for x in result['area'].values()),'text_count':sum(x['count'] for x in result['texts'].values())},ensure_ascii=False))
