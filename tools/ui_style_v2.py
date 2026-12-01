"""Standalone UI art proposal; never imports or changes game code."""
from pathlib import Path
import argparse, hashlib, json, math, random
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/characters/concepts/ui_style_v2'
RAW = OUT / 'raw'
PALETTE = ['#1B2026','#262D35','#3A434D','#525C66','#6E7780','#8C949B','#B4B8B8','#5A4A3C','#7A6048','#4E7A2A','#9BD13A','#D8F659','#8E2A22','#B8392C','#D9822B','#F2B544','#E6E0D2','#22201E']
NAVY, BASE, MID, EDGE, GRAY, HI, LIGHT, EARTH, RUST, GREEN, LIME, GLOW, RED, HP, ORANGE, AMBER, PAPER, INK = PALETTE
FONT = ROOT / 'assets/fonts/galmuri/Galmuri11.ttf'
HERO = ROOT / 'assets/characters/previews/hero_pistol_gait_v4/identity/aim.png'
NEAR = Image.Resampling.NEAREST
TEXT_LOG, MASKS, REGION_LOG = {}, {}, {}
ART = {}


def rgb(c):
    return tuple(bytes.fromhex(c[1:]))


def quantize(im):
    pal = Image.new('P', (1, 1))
    arr = [v for c in PALETTE for v in rgb(c)]
    pal.putpalette(arr + list(rgb(NAVY)) * ((768-len(arr))//3))
    return im.convert('RGB').quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB')


def text(im, xy, s, color=PAPER, scale=2, anchor='l', key='', limit=None):
    f = ImageFont.truetype(str(FONT), 11)
    box = f.getbbox(s)
    w, h = math.ceil(f.getlength(s)), box[3]-box[1]
    m = Image.new('L',(max(w,1), max(h,1)))
    ImageDraw.Draw(m).text((0,-box[1]),s,font=f,fill=255)
    m = m.point(lambda x: 255 if x>=128 else 0).resize((max(w,1)*scale,max(h,1)*scale),NEAR)
    x,y = xy
    if anchor=='m': x-=m.width//2
    if anchor=='r': x-=m.width
    im.paste(rgb(color),(int(x),int(y)),m)
    rect=[int(x),int(y),int(x+m.width),int(y+m.height)]
    if key:
        entry={'text':s,'box':rect,'font_source_px':11,'scale':scale}
        if limit:
            entry['limit']=list(limit)
            entry['fits']=rect[0]>=limit[0] and rect[1]>=limit[1] and rect[2]<=limit[2] and rect[3]<=limit[3]
        TEXT_LOG.setdefault(key,[]).append(entry)
    return rect


def reg(mask,box,key,name):
    ImageDraw.Draw(mask).rectangle((box[0],box[1],box[2]-1,box[3]-1),fill=255)
    REGION_LOG.setdefault(key,[]).append({'name':name,'box':list(box)})


def plate(im, box, layout=False, kind='metal'):
    x,y,r,b=box
    d=ImageDraw.Draw(im)
    if not layout and ART.get(kind):
        # Source art is reduced to a logical pixel grid, palette mapped, then integer x2.
        tile=ART[kind].resize(((r-x)//2,(b-y)//2),NEAR)
        tile=quantize(tile).resize((r-x,b-y),NEAR)
        im.paste(tile,(x,y))
    else:
        d.rectangle((x,y,r-1,b-1),fill=BASE,outline=EDGE,width=2)
    # A quiet inset is reserved for exact typesetting; artwork remains on the edge.
    d=ImageDraw.Draw(im)
    d.rectangle((x+8,y+8,r-9,b-9),fill=NAVY)
    if not layout:
        d.line((x+10,y+6,r-11,y+6),fill=HI,width=2)


def background(size, day=False):
    w,h=size
    k=3 if size==(960,540) else 2
    sw,sh=w//k,h//k
    im=Image.new('RGB',(sw,sh),NAVY); d=ImageDraw.Draw(im)
    # Scene is a new code-native staging alley, not claimed as generated illustration.
    d.rectangle((0,0,sw,sh*.32),fill=BASE)
    for i,(a,b) in enumerate([(0,.22),(.23,.48),(.5,.77),(.78,1)]):
        x1,x2=int(sw*a),int(sw*b)
        d.polygon([(x1,0),(x2,0),(x2,int(sh*.25)),(x1,int(sh*.35))],fill=MID if day else BASE)
        for xx in range(x1+5,x2-5,15):
            d.rectangle((xx,8,xx+7,25),fill=INK)
            d.line((xx,9,xx+7,9),fill=EDGE)
        d.line((x1,sh*.34,x2,sh*.25),fill=GRAY,width=2)
    d.polygon([(0,int(sh*.39)),(sw,int(sh*.28)),(sw,int(sh*.39)),(0,int(sh*.5))],fill=MID)
    d.line((0,int(sh*.5),sw,int(sh*.39)),fill=EDGE,width=2)
    rng=random.Random(4)
    for _ in range(190):
        xx,yy=rng.randrange(sw),rng.randrange(int(sh*.45),sh)
        d.line((xx,yy,xx+rng.randrange(1,6),yy),fill=BASE if not day else MID)
    d.rectangle((int(sw*.04),int(sh*.55),int(sw*.17),int(sh*.68)),fill=EARTH)
    d.rectangle((int(sw*.06),int(sh*.56),int(sw*.14),int(sh*.60)),fill=BASE)
    for xx in [.06,.15]: d.rectangle((int(sw*xx),int(sh*.68),int(sw*xx)+4,int(sh*.70)),fill=INK)
    for nx,ny in [(.35,.58),(.67,.51),(.73,.76),(.28,.79)]:
        x,y=int(sw*nx),int(sh*ny)
        d.ellipse((x-7,y-2,x+7,y+2),fill=INK)
        d.polygon([(x-5,y-25),(x+4,y-25),(x+7,y-12),(x+3,y-7),(x+6,y),(x+1,y),(x-2,y-9),(x-5,y),(x-9,y),(x-5,y-13)],fill=EDGE)
        d.rectangle((x-3,y-33,x+3,y-26),fill=GRAY)
        d.point((x+3,y-29),fill=LIME)
        d.line((x-5,y-22,x-12,y-12),fill=GRAY,width=3)
        d.line((x+5,y-22,x+12,y-17),fill=GRAY,width=3)
    if not day:im=quantize(Image.blend(im,Image.new('RGB',im.size,rgb(NAVY)),.22))
    im=im.resize(size,NEAR)
    # Exact existing art, without repainting the face or apparel.
    hero=Image.open(HERO).convert('RGBA')
    hero=hero.crop(hero.getbbox())
    hero=hero.resize((hero.width*k,hero.height*k),NEAR)
    im.paste(hero,(w//2-hero.width//2,h//2-hero.height//2),hero)
    d=ImageDraw.Draw(im)
    for nx,ny in [(.44,.69),(.59,.65)]:
        x,y=int(w*nx),int(h*ny)
        d.polygon([(x,y-3*k),(x+2*k,y),(x,y+3*k),(x-2*k,y)],fill=GREEN)
        d.line((x,y-2*k,x,y+k),fill=LIME,width=k)
    return im


def icon(im, box, i, filled=True, layout=False, loose=False):
    x,y,r,b=box;d=ImageDraw.Draw(im)
    if not loose:d.rectangle((x,y,r-1,b-1),fill=BASE,outline=EDGE,width=2)
    else:d.ellipse((x+12,b-20,r-12,b-6),fill=INK)
    if not filled:
        # Distinct empty silhouettes, not colour alone.
        d.rectangle((x+10,y+10,r-11,b-11),outline=GRAY,width=2)
        return
    if ART.get('parts') and not layout:
        src=ART['parts'];cw,ch=src.width//3,src.height//2
        tile=src.crop(((i%3)*cw,(i//3)*ch,(i%3+1)*cw,(i//3+1)*ch))
        tile=quantize(tile.resize(((r-x-8)//2,(b-y-8)//2),NEAR)).resize((r-x-8,b-y-8),NEAR)
        im.paste(tile,(x+4,y+4))
    else:
        z=Image.new('RGBA',(12,12),(0,0,0,0));q=ImageDraw.Draw(z)
        if i==0:  # muffled barrel attachment, compact symbolic silhouette
            q.rectangle((2,4,9,7),fill=HI);q.rectangle((1,5,2,6),fill=GRAY);q.line((4,4,4,7),fill=MID)
        elif i==1:
            q.polygon([(4,2),(8,2),(8,8),(6,10),(3,9)],fill=HI);q.line((5,4,7,4),fill=MID)
        elif i==2:
            q.rectangle((2,5,8,8),fill=HI);q.rectangle((6,3,9,6),fill=GRAY);q.point((9,4),fill=ORANGE)
        elif i==3:
            q.line((4,2,4,7,7,9,9,8),fill=HI,width=2)
        elif i==4:
            q.rectangle((1,2,4,9),fill=HI);q.rectangle((7,2,10,9),fill=GRAY);q.rectangle((1,5,10,6),fill=RUST)
        else:
            for xx in [2,5,8]:
                q.rectangle((xx,4,xx+1,9),fill=AMBER);q.point((xx,3),fill=PAPER)
        # Texture and an opaque outline on the symbolic pixel silhouette.
        if i in [0,1,2,3,4]:q.point((4,5),fill=LIGHT)
        from PIL import ImageFilter
        edge=z.getchannel('A').filter(ImageFilter.MaxFilter(3))
        outlined=Image.new('RGBA',z.size,rgb(NAVY)+(0,));outlined.putalpha(edge)
        outlined.alpha_composite(z);z=outlined
        k=max(1,min((r-x-8)//12,(b-y-8)//12));z=z.resize((12*k,12*k),NEAR)
        im.paste(z,(x+(r-x-z.width)//2,y+(b-y-z.height)//2),z)


STATES={
    'normal':dict(hp=.6,old=.6,ammo=4,mag=7,label='기본 · 권총 4/7'),
    'hit':dict(hp=.6,old=.75,ammo=4,mag=7,label='피격 · 75% → 60%'),
    'low':dict(hp=.18,old=.18,ammo=2,mag=7,label='저체력 · 18%'),
    'empty':dict(hp=.6,old=.6,ammo=0,mag=7,ring=0,label='빈 탄창 · 0/7'),
    'reload':dict(hp=.6,old=.6,ammo=0,mag=7,ring=.5,label='장전 중 · 50%'),
    'loaded':dict(hp=.6,old=.6,ammo=7,mag=7,ring=1,label='장전 완료 · 7/7'),
    'expanded':dict(hp=.6,old=.6,ammo=12,mag=12,label='확장 탄창 · 12/12'),
    'tune1':dict(hp=.6,old=.6,ammo=15,mag=15,label='손질 +1 · 15/15'),
    'tune2':dict(hp=.6,old=.6,ammo=17,mag=17,label='손질 +2 · 17/17'),
    'bleed_hit':dict(hp=.6,old=.75,ammo=4,mag=7,label='출혈 + 피격'),
    'instant':dict(hp=.6,old=.6,ammo=7,mag=7,ring=1,label='즉시 장전 · 완료'),
}


def hud(size=(960,540),state='hit',day=False,layout=False,aux=False,key=None):
    w,h=size; key=key or f'{w}_{state}_{day}_{layout}'
    im=background(size,day); d=ImageDraw.Draw(im); mask=Image.new('L',size)
    st=STATES[state]
    body=(16,16,272,88); gun=(w-304,h-106,w-16,h-16)
    plate(im,body,layout);reg(mask,body,key,'body')
    text(im,(28,28),f"{round(st['hp']*100)}%",HP, key=key,limit=body)
    d=ImageDraw.Draw(im)
    # Continuous health share within each separated cell, not 16-step HP rounding.
    bx,by=100,32
    for i in range(16):
        x=bx+i*10
        d.rectangle((x,by,x+7,by+13),fill=MID)
        old=max(0,min(1,st['old']*16-i)); now=max(0,min(1,st['hp']*16-i))
        if old>now:
            d.rectangle((x,by,x+max(0,round(old*8)-1),by+13),fill=PAPER)
        if now:
            d.rectangle((x,by,x+max(0,round(now*8)-1),by+13),fill=HP)
    d.rectangle((28,64,209,69),fill=MID);d.rectangle((28,64,99,69),fill=LIME)
    text(im,(218,58),'Lv2',PAPER,key=key,limit=body)
    plate(im,gun,layout);reg(mask,gun,key,'gun')
    gx,gy=gun[:2]
    for i in range(4):icon(im,(gx+12+i*38,gy+10,gx+44+i*38,gy+42),i,i in [0,2] or state in ['expanded','tune1','tune2'] and i==1,layout)
    icon(im,(gx+194,gy+10,gx+226,gy+42),5,True,layout)
    text(im,(gx+234,gy+16),'일',AMBER,key=key,limit=gun)
    text(im,(gx+12,gy+56),'권총',PAPER,key=key,limit=gun)
    d=ImageDraw.Draw(im)
    if st['mag']<=12:
        for i in range(st['mag']):
            xx=gx+70+i*7
            d.rectangle((xx,gy+58,xx+3,gy+71),fill=AMBER if i<st['ammo'] else MID)
    else:
        text(im,(gx+72,gy+56),'잔탄',GRAY,key=key,limit=gun)
    text(im,(gx+270,gy+56),f"{st['ammo']}/{st['mag']}",HP if not st['ammo'] else PAPER,anchor='r',key=key,limit=gun)
    # cursor is deliberately free from an ammunition count.
    cx,cy=int(w*.54),int(h*.51)
    d=ImageDraw.Draw(im);d.ellipse((cx-5,cy-5,cx+5,cy+5),outline=AMBER,width=2)
    reg(mask,(cx-6,cy-6,cx+7,cy+7),key,'reticle')
    if 'ring' in st:
        rx,ry=cx+28,cy+24
        d.ellipse((rx-12,ry-12,rx+12,ry+12),outline=PAPER if st['ring']==1 else HP,width=2)
        if st['ring']>0:d.pieslice((rx-9,ry-9,rx+9,ry+9),-90,-90+360*st['ring'],fill=PAPER if st['ring']==1 else HP)
        reg(mask,(rx-13,ry-13,rx+14,ry+14),key,'reload_ring')
    notice=(w//2-126,18,w//2+126,48)
    text(im,(w//2,23),'무리가 다가온다',PAPER,anchor='m',key=key,limit=notice)
    reg(mask,notice,key,'notification')
    if aux:
        note=(16,104,236,148)
        d=ImageDraw.Draw(im);d.rectangle((16,104,235,147),fill=PAPER)
        text(im,(28,116),'목표  역으로 이동',INK,key=key,limit=note)
        reg(mask,note,key,'expanded_goal_note')
        timebox=(16,154,172,176);text(im,(18,156),'21:40  밤',LIGHT,key=key,limit=timebox);reg(mask,timebox,key,'clock')
        status=(16,182,216,206)
        text(im,(18,184),'출혈  느림  은신',HP,key=key,limit=status);reg(mask,status,key,'all_condition_labels')
        quick=(16,h-48,138,h-18)
        text(im,(20,h-42),'[1] 붕대',PAPER,key=key,limit=quick);reg(mask,quick,key,'quick_item')
    else:
        note=(16,104,120,134)
        text(im,(22,110),'목표 ▾',PAPER,key=key,limit=note);reg(mask,note,key,'folded_goal_note')
        clock=(16,140,172,162)
        text(im,(18,142),'21:40  밤',LIGHT,key=key,limit=clock);reg(mask,clock,key,'clock')
        if state=='bleed_hit':
            status=(16,170,88,194)
            text(im,(18,172),'출혈',HP,key=key,limit=status);reg(mask,status,key,'bleeding_label')
    d=ImageDraw.Draw(im)
    for i in range(2):d.rectangle((w//2-14+i*18,h//2+65,w//2-5+i*18,h//2+70),fill=AMBER)
    reg(mask,(w//2-16,h//2+63,w//2+16,h//2+73),key,'roll_charges')
    MASKS[key]=mask
    return im


CARDS=[
    ('자작 소음기','총소리 범위 절반','사거리 -20%','신규 · 총구',0),
    ('쌍탄창 테이프','두 번에 한 번','즉시 장전','이동 -5%','교체 · 탄창',4),
    ('할로포인트탄 보급','몸통 맞으면 멈칫','관통 못 함','탄종 획득',5),
]


def levelup(size=(960,540),mode='new',layout=False,key=None):
    key=key or f'level_{size[0]}_{mode}_{layout}'
    w,h=size
    im=background(size)
    im=Image.blend(im,Image.new('RGB',size,rgb(NAVY)),.65)
    box=(24,82,w-24,h-34)
    if ART.get('bench') and not layout:
        tile=ART['bench'].resize(((w-48)//2,(h-116)//2),NEAR)
        im.paste(quantize(tile).resize((w-48,h-116),NEAR),(24,82))
    else:ImageDraw.Draw(im).rectangle((24,82,w-25,h-35),fill=EARTH,outline=RUST,width=4)
    text(im,(w//2,28),'부품을 하나 고르세요',PAPER,anchor='m',key=key,limit=(0,20,w,64))
    cw=276;gap=20;left=(w-(cw*3+gap*2))//2
    for i in range(3):
        x=left+i*(cw+gap); hover=i==1
        # Icon hover moves only the art; labels and selection bounds stay fixed.
        ib=(x+88,108-(4 if hover else 0),x+188,208-(4 if hover else 0))
        icon(im,ib,[2 if mode=='no_cost' else 0,4,5][i],True,layout,loose=True)
        bounds=(x,100,x+cw,h-36)
        d=ImageDraw.Draw(im)
        if hover:d.rectangle((x,100,x+cw-1,h-63),outline=AMBER,width=2)
        tag=(x+8,228,x+cw-8,h-72)
        d.rectangle((tag[0],tag[1],tag[2]-1,tag[3]-1),fill=PAPER)
        d.line((tag[0]+6,tag[1]+6,tag[2]-7,tag[1]+6),fill=RUST,width=2)
        title=['자작 소음기','쌍탄창 테이프','할로포인트탄 보급'][i]
        status=['신규 · 총구','교체 · 탄창','탄종 획득'][i]
        if mode=='swap' and i==1:status='교체 · 확장 탄창 →'
        if mode=='tune' and i==0:title='자작 소음기 +1';status='강화 · 손질 +1'
        if mode=='tune2' and i==0:title='자작 소음기 +2';status='강화 · 손질 +2'
        if mode=='no_cost' and i==0:title='반사식 조준경';status='신규 · 조준'
        text(im,(x+20,244),title,INK,key=key,limit=tag)
        text(im,(x+20,276),status,RUST,key=key,limit=tag)
        if i==0:
            benefit={'tune':'총소리 범위 -75%','tune2':'총소리 범위 -85%','no_cost':'우클릭 조준 즉시 안정'}.get(mode,'총소리 범위 절반')
            text(im,(x+20,316),benefit,INK,key=key,limit=tag)
            if mode!='no_cost':text(im,(x+20,372),'사거리 -20%',RED,key=key,limit=tag)
        elif i==1:
            if mode=='swap':text(im,(x+20,300),'쌍탄창 테이프',RUST,key=key,limit=tag)
            shift=26 if mode=='swap' else 0
            text(im,(x+20,316+shift),'두 번에 한 번',INK,key=key,limit=tag)
            text(im,(x+20,344+shift),'즉시 장전',INK,key=key,limit=tag)
            text(im,(x+20,400+shift),'이동 -5%',RED,key=key,limit=tag)
        else:
            text(im,(x+20,316),'몸통 맞으면 멈칫',INK,key=key,limit=tag)
            text(im,(x+20,372),'관통 못 함',RED,key=key,limit=tag)
        text(im,(x+cw//2,h-60),f'[{i+1}]',PAPER,anchor='m',key=key,limit=(x,h-62,x+cw,h-36))
        REGION_LOG.setdefault(key,[]).append({'name':f'fixed_click_target_{i+1}','box':list(bounds),'tag_box':list(tag),'icon_box':list(ib)})
    text(im,(w//2,h-24),'클릭 또는 1 · 2 · 3',PAPER,anchor='m',key=key,limit=(0,h-28,w,h))
    return im


def save(im,name):
    im.save(OUT/name)


def load_art():
    for name,filename in [('metal','hud_material.png'),('bench','workbench.png'),('parts','parts.png')]:
        p=RAW/filename
        if p.exists():ART[name]=Image.open(p).convert('RGB')
    if 'metal' in ART:
        ART['metal']=ART['metal'].crop((48,60,1726,379))


def validate():
    checks={k:round((m.width*m.height-m.histogram()[0])/(m.width*m.height)*100,4) for k,m in MASKS.items()}
    overflow=[{'output':k,**v} for k,items in TEXT_LOG.items() for v in items if v.get('fits') is False]
    overlaps=[]
    for key,items in TEXT_LOG.items():
        for i,a in enumerate(items):
            for b in items[i+1:]:
                aa,bb=a['box'],b['box']
                if aa[0]<bb[2] and bb[0]<aa[2] and aa[1]<bb[3] and bb[1]<aa[3]:
                    overlaps.append({'output':key,'a':a['text'],'b':b['text']})
    allowed={rgb(c) for c in PALETTE}
    colors={}
    for filename,key in [('hud.png','hud'),('hud_native_1280.png','hud_native_1280'),('hud_day.png','hud_day'),('hud_day_native_1280.png','hud_day_native_1280'),('hud_worst_aux.png','hud_worst_aux')]:
        p=OUT/filename
        if p.exists() and key in MASKS:
            im=Image.open(p).convert('RGB');m=MASKS[key]
            outside=sum(count for count,c in im.getcolors(im.width*im.height) if c not in allowed)
            hist={}
            for c,covered in zip(im.getdata(),m.getdata()):
                if covered:hist[c]=hist.get(c,0)+1
            ui_out=sum(n for c,n in hist.items() if c not in allowed)
            colors[filename]={'ui_palette_outside_pixels':ui_out,'ui_pure_black_pixels':hist.get((0,0,0),0),'ui_pure_white_pixels':hist.get((255,255,255),0),'whole_image_outside_palette_pixels':outside,'whole_image_exception':'original FACE-R1 character colours, preserved without recolouring'}
    for key,m in MASKS.items():
        m.save(OUT/(key+'_ui_mask.png'))
    data={'kind':'standalone_art_proposal_not_game_capture','art_loaded':sorted(ART),'hud_area_percent':checks,'max_hud_area_percent':max(checks.values(),default=0),'area_limit_percent':15,'text_overflows':overflow,'text_boxes':TEXT_LOG,'regions':REGION_LOG,'health':{'value':.6,'logical_ticks':9.6,'cell_fill_px':[8]*9+[5]+[0]*6,'partial_pixel_rounding':'0.6*8=4.8 rounds to 5; displayed number stays60%'},'scales':{'960':{'background':'320x180 x3','frame':2,'icons':2,'font':'Galmuri11 11px x2'},'1280':{'background':'640x360 x2','frame':2,'icons':2,'font':'Galmuri11 11px x2'},'frame_zoom':'finished panel crops x4 nearest'},'background':'new code-native staging alley; original idle character composited unchanged apart from integer scale','generated_art_processing':'spatial downsample to logical grid + nearest palette quantization, no smoothing','source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERO,FONT]+list(RAW.glob('*.png'))},'game_code_modified':False,'claude_review':False,'user_visual_approval':False}
    data['text_overlaps']=overlaps
    data['palette_checks']=colors
    data['part_icon_source']='new code-native symbolic pixel silhouettes; imagegen parts request was safety-rejected, no retry'
    data['normal_aux_visibility']='folded goal + time only; no bleeding/slowing/sneaking labels unless applicable. hud_worst_aux.png explicitly forces all auxiliary labels, opened goal, quick item, reload ring.'
    data['scales']['960']['icons']='small12px silhouette x2; workbench12px x7'
    data['scales']['1280']['icons']='small12px silhouette x2; workbench12px x7'
    (OUT/'validation.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'max_hud_area_percent':data['max_hud_area_percent'],'text_overflows':overflow,'art_loaded':data['art_loaded']},ensure_ascii=False))
    return data


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--layout-only',action='store_true');args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    # The first saved artifact is deliberately unadorned and checked before artwork integration.
    save(hud(layout=True,state='hit',aux=True,key='layout'),'layout.png')
    save(hud((1280,720),layout=True,state='hit',aux=True,key='layout_native_1280'),'layout_native_1280.png')
    save(levelup(layout=True,key='layout_levelup'),'layout_levelup.png')
    if not args.layout_only:
        load_art()
        if not all(k in ART for k in ['metal','bench']):raise RuntimeError('Wait for raw/hud_material.png and workbench.png before final composition')
        save(hud(key='hud'),'hud.png')
        save(hud((1280,720),key='hud_native_1280'),'hud_native_1280.png')
        save(hud(day=True,key='hud_day'),'hud_day.png')
        save(hud((1280,720),day=True,key='hud_day_native_1280'),'hud_day_native_1280.png')
        save(hud(state='reload',aux=True,key='hud_worst_aux'),'hud_worst_aux.png')
        save(hud((1280,720),state='reload',aux=True,key='hud_worst_aux_native_1280'),'hud_worst_aux_native_1280.png')
        state_dir=OUT/'states';state_dir.mkdir(exist_ok=True)
        thumbs=[]
        for name,st in STATES.items():
            im=hud(state=name,key='state_'+name)
            im.save(state_dir/(name+'.png'))
            # Contact sheet thumbnails are composition overview; never readability evidence.
            thumb=im.resize((480,270),NEAR)
            card=Image.new('RGB',(480,304),rgb(NAVY));card.paste(thumb,(0,34))
            text(card,(12,8),st['label'],scale=2)
            thumbs.append(card)
        sheet=Image.new('RGB',(480*3,304*4),rgb(NAVY))
        for i,thumb in enumerate(thumbs):sheet.paste(thumb,((i%3)*480,(i//3)*304))
        save(sheet,'hud_states.png')
        for mode in ['new','swap','tune','tune2','no_cost']:
            save(levelup(mode=mode,key='level_'+mode),'levelup.png' if mode=='new' else 'levelup_'+mode+'.png')
        save(levelup((1280,720),key='level_native_1280'),'levelup_native_1280.png')
        im=Image.open(OUT/'hud.png')
        crops=[im.crop((16,16,272,88)),im.crop((656,434,944,524))]
        zoom=Image.new('RGB',(max(c.width for c in crops)*4, (72+90+12)*4),rgb(NAVY))
        yy=0
        for c in crops:zoom.paste(c.resize((c.width*4,c.height*4),NEAR),(0,yy));yy+=(c.height+12)*4
        save(zoom,'frame_zoom.png')
    validate()


if __name__=='__main__':main()
