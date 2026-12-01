"""Code-native pixel scene and three consistent HUD mockups. No src changes."""
from pathlib import Path
import json, hashlib, random
from PIL import Image, ImageDraw, ImageFont
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/characters/concepts/ui_style_compare_v1'
COLORS=['#1B2026','#262D35','#3A434D','#525C66','#6E7780','#8C949B','#B4B8B8',
        '#5A4A3C','#7A6048','#4E7A2A','#9BD13A','#D8F659','#8E2A22','#B8392C',
        '#D9822B','#F2B544','#E6E0D2','#22201E']
NAVY,BASE,MID,EDGE,GRAY,HI,LIGHT,EARTH,RUST,GREEN,LIME,GLOW,RED,HP,ORANGE,AMBER,PAPER,INK=COLORS
FONT=ROOT/'assets/fonts/galmuri/Galmuri11.ttf'
REGIONS={'health':(18,426,240,534),'weapon':(252,450,438,516),
         'parts':(450,450,750,516),'ammo_type':(762,450,942,516),
         'xp':(252,516,942,540),'notification':(330,18,630,72)}
WORDS=['부산까지 284km','체력 60%','권총 4/7','총구','탄창','조준','방아쇠','탄종','일반탄','경험치 40%','생존 알림','무리가 다가온다']

def text(im,xy,s,color,size=22):
    # Galmuri11 at native 11 px, integer scaling only. No antialias colours.
    f=ImageFont.truetype(str(FONT),11)
    box=f.getbbox(s);w=f.getlength(s)
    tile=Image.new('L',(int(w)+3,16));ImageDraw.Draw(tile).text((0,-box[1]),s,font=f,fill=255)
    tile=tile.point(lambda p:255 if p>=128 else 0)
    if size==22:tile=tile.resize((tile.width*2,tile.height*2),Image.Resampling.NEAREST)
    elif size!=11:raise ValueError(size)
    ink=Image.new('RGB',tile.size,color);im.paste(ink,xy,tile)

def scene():
    im=Image.new('RGB',(320,180),NAVY);d=ImageDraw.Draw(im)
    # Oblique 3/4 shop fronts, sidewalk, drainage and Korean neighbourhood props.
    d.rectangle((0,0,319,37),fill=BASE)
    for x in (0,83,168,253):
        d.rectangle((x+2,3,x+76,37),fill=MID)
        d.rectangle((x+5,4,x+73,7),fill=EDGE)
        d.rectangle((x+13,14,x+63,33),fill=NAVY)
        for sx in range(x+14,x+62,5):d.line((sx,15,sx,31),fill=BASE)
        d.line((x+5,35,x+74,35),fill=EARTH)
    d.polygon([(0,38),(319,38),(319,59),(0,59)],fill=EDGE)
    d.rectangle((0,40,319,55),fill=MID)
    for y in (43,50,57):d.line((0,y,319,y),fill=BASE)
    for x in range(-10,330,17):d.line((x,40,x+7,58),fill=BASE)
    d.line((0,59,319,59),fill=HI)
    d.rectangle((0,60,319,179),fill=BASE)
    rng=random.Random(30011)
    for _ in range(420):
        x=rng.randrange(320);y=rng.randrange(63,180)
        d.rectangle((x,y,x+rng.choice([0,1,2]),y),fill=rng.choice([NAVY,BASE,BASE,MID]))
    for x,y in [(27,74),(278,99),(65,123),(221,68),(172,146)]:
        d.line([(x,y),(x+7,y+2),(x+9,y+5),(x+16,y+6)],fill=NAVY,width=1)
    # Dark, broken parked car at left, no UI behind the actors.
    d.rectangle((4,89,49,110),fill=NAVY);d.rectangle((7,86,45,106),fill=EARTH)
    d.rectangle((14,88,36,95),fill=BASE);d.rectangle((11,98,43,103),fill=RUST)
    d.rectangle((10,106,17,109),fill=INK);d.rectangle((36,106,42,109),fill=INK)
    # Meter box, bins, door lights and empty sign plates are scene objects, not UI.
    d.rectangle((283,29,300,47),fill=NAVY);d.rectangle((285,29,297,43),fill=MID)
    d.rectangle((268,44,279,57),fill=EARTH);d.line((266,44,280,44),fill=EDGE,width=2)
    d.rectangle((81,21,86,23),fill=ORANGE);d.rectangle((84,25,85,37),fill=EARTH)
    d.rectangle((176,19,195,24),fill=EARTH);d.line((179,20,190,20),fill=RUST)
    d.rectangle((237,49,253,52),fill=NAVY)
    for x in range(238,253,3):d.line((x,49,x,52),fill=EDGE)

    def zombie(x,y,flip=False):
        # Hand-authored shared cluster drawing, head/torso/legs connected.
        z=Image.new('RGBA',(26,37));q=ImageDraw.Draw(z)
        q.ellipse((2,31,24,35),fill=NAVY)
        q.polygon([(9,19),(15,19),(17,26),(14,32),(13,34),(9,34),(11,25),(8,25),(6,32),(2,32),(5,23)],fill=NAVY)
        q.rectangle((11,23,14,30),fill=EDGE);q.rectangle((4,30,9,33),fill=MID)
        q.polygon([(7,9),(15,8),(18,13),(16,22),(8,23),(5,17)],fill=MID)
        q.rectangle((9,11,13,20),fill=EDGE)
        q.polygon([(7,10),(4,13),(3,19),(1,20),(1,23),(5,23),(7,17),(10,14)],fill=GRAY)
        q.polygon([(15,10),(19,12),(21,17),(25,18),(25,21),(20,21),(16,17)],fill=EDGE)
        q.rectangle((9,2,15,8),fill=GRAY);q.rectangle((8,1,14,3),fill=NAVY)
        q.rectangle((14,5,16,6),fill=GREEN);q.point((15,5),fill=LIME)
        q.rectangle((10,9,13,10),fill=GRAY)
        if flip:z=z.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        im.paste(z,(x-13,y-34),z)
    for x,y,flip in [(112,95,False),(209,89,True),(217,133,True),(91,134,False)]:zombie(x,y,flip)
    # Red-jacket protagonist, a single coherent 33px figure with a small handgun.
    h=Image.new('RGBA',(30,40));q=ImageDraw.Draw(h)
    q.ellipse((2,34,27,38),fill=NAVY)
    q.polygon([(9,23),(19,23),(23,33),(26,35),(26,37),(20,37),(15,28),(10,34),(9,37),(4,37),(5,33)],fill=NAVY)
    q.polygon([(10,23),(18,23),(20,29),(17,30),(15,27),(10,33),(6,33)],fill=EARTH)
    q.rectangle((17,30,21,34),fill=RUST);q.rectangle((6,31,9,34),fill=RUST)
    q.polygon([(8,11),(13,9),(19,10),(22,15),(19,24),(8,25),(5,18)],fill=RED)
    q.polygon([(6,14),(10,12),(11,21),(8,22),(6,19)],fill=HP)
    q.rectangle((12,13,16,23),fill=NAVY);q.rectangle((19,15,21,22),fill=HP)
    q.polygon([(9,15),(12,17),(18,15),(20,16),(13,20),(9,19)],fill=RUST)
    q.polygon([(18,16),(22,16),(24,13),(26,14),(24,19),(20,20)],fill=RUST)
    q.rectangle((20,12,29,13),fill=NAVY);q.rectangle((22,12,28,12),fill=EDGE);q.rectangle((22,14,23,16),fill=NAVY)
    q.rectangle((12,5,17,10),fill=RUST);q.rectangle((12,3,17,5),fill=NAVY)
    q.polygon([(9,9),(10,5),(13,2),(15,2),(17,4),(17,6),(12,7),(12,10)],fill=INK)
    q.rectangle((16,7,18,8),fill=EARTH);q.point((17,6),fill=INK)
    im.paste(h,(145,73),h)
    for x,y in [(143,120),(184,108)]:
        d.polygon([(x,y-3),(x+2,y),(x,y+3),(x-2,y)],fill=GREEN)
        d.line((x,y-2,x,y+1),fill=LIME);d.point((x,y-2),fill=GLOW)
        d.point((x+3,y+2),fill=GREEN)
    return im.resize((960,540),Image.Resampling.NEAREST)

def panel(im,box,style,kind):
    d=ImageDraw.Draw(im);x,y,r,b=box
    if style=='A':
        d.rectangle((x,y,r-1,b-1),fill=NAVY,outline=EDGE,width=3)
        d.line((x+6,y+6,r-7,y+6),fill=HI,width=3)
        if kind=='health':
            # Phone casing, speaker slot and a small edge crack; text stays clear.
            d.line((x+3,y+12,x+3,b-12),fill=GRAY,width=3)
            d.rectangle((x+90,y+3,x+132,y+5),fill=NAVY)
            d.line((r-18,y+9,r-9,y+18,r-15,y+33,r-9,y+42),fill=EDGE,width=3)
            d.rectangle((x+84,b-7,x+138,b-5),fill=EDGE)
        elif kind=='notification':
            d.rectangle((x+3,y+3,r-4,y+6),fill=AMBER)
    elif style=='B':
        d.rectangle((x,y,r-1,b-1),fill=BASE,outline=GRAY,width=3)
        d.line((x+5,y+6,r-7,y+6),fill=EDGE,width=3)
        for xx in (x+5,r-8):
            for yy in (y+10,b-8):d.rectangle((xx,yy,xx+2,yy+2),fill=HI)
        if kind=='notification':
            for xx in range(x+9,r-9,15):d.line((xx,y+3,xx+3,y+3),fill=ORANGE,width=3)
            d.line((x+4,y+17,x+4,b-6),fill=EARTH,width=2)
        elif kind=='health':
            # Bolted instrument housing and a printed measurement scale.
            d.rectangle((x+9,y+66,r-10,b-15),fill=NAVY)
            for xx in range(x+12,r-11,12):d.line((xx,b-14,xx,b-11),fill=GRAY,width=2)
    else:
        d.rectangle((x,y,r-1,b-1),fill=LIGHT,outline=EARTH,width=3)
        d.line((x+6,y+6,r-8,y+6),fill=HI,width=2)
        d.line((x+6,b-5,r-9,b-5),fill=HI,width=2)
        if kind in ('health','notification'):
            d.rectangle((x+9,y,x+39,y+8),fill=RUST)
            d.rectangle((r-40,b-9,r-10,b-1),fill=RUST)
            if kind=='health':
                for yy in range(y+18,b-12,18):
                    d.rectangle((x+3,yy,x+6,yy+5),fill=INK)
                for yy in (y+32,y+62):d.line((x+10,yy,r-9,yy),fill=HI,width=1)
                d.polygon([(r-12,y+3),(r-4,y+3),(r-4,y+11)],fill=PAPER)
            else:
                d.rectangle((r-39,y,r-9,y+8),fill=RUST)
        else:
            d.line((x+5,y+12,x+5,b-12),fill=EARTH,width=2)

def hud(bg,style):
    im=bg.copy()
    for name,box in REGIONS.items():panel(im,box,style,name)
    d=ImageDraw.Draw(im);fg=INK if style=='C' else PAPER;muted=EARTH if style=='C' else EDGE
    text(im,(30,435),'부산까지 284km',fg)
    text(im,(30,465),'체력 60%',fg)
    d.rectangle((30,499,225,513),fill=muted)
    d.rectangle((30,499,146,513),fill=HP)  # 60% current
    d.rectangle((147,499,161,513),fill=PAPER)  # recent damage trail, no pure white
    if style=='B':
        for x in range(30,226,24):d.line((x,510,x,513),fill=NAVY,width=2)
    text(im,(264,456),'권총 4/7',fg)
    for i in range(7):
        x=264+23*i
        d.rectangle((x,489,x+15,506),fill=AMBER if i<4 else muted)
        d.line((x+3,492,x+12,492),fill=ORANGE if i<4 else GRAY,width=2)
    for i,s in enumerate(['총구','탄창','조준','방아쇠']):
        x=462+70*i;text(im,(x,456),s,fg)
        d.rectangle((x,483,x+59,509),fill=EARTH if i<2 else (PAPER if style=='C' else NAVY),outline=ORANGE if i<2 else muted,width=2)
        if i==0:
            d.rectangle((x+14,493,x+45,499),fill=AMBER)
            for xx in (x+23,x+32,x+41):d.line((xx,490,xx,502),fill=ORANGE,width=2)
        elif i==1:
            d.polygon([(x+20,488),(x+37,488),(x+41,504),(x+24,504)],fill=AMBER)
            d.line((x+27,491,x+30,501),fill=ORANGE,width=2)
        else:d.line((x+25,496,x+34,496),fill=muted,width=2)
    text(im,(774,456),'탄종',fg);text(im,(774,486),'일반탄',fg)
    d.polygon([(906,495),(911,488),(916,495),(916,506),(906,506)],fill=ORANGE)
    text(im,(252,518),'경험치 40%',fg)
    d.rectangle((396,525,941,533),fill=muted)
    d.rectangle((396,525,613,533),fill=ORANGE)
    if style=='A':
        for x in range(402,941,15):d.line((x,531,x,533),fill=INK,width=2)
    elif style=='B':
        for x in range(402,941,18):d.line((x,525,x,527),fill=BASE,width=2)
    text(im,(342,21),'생존 알림',fg,size=11)
    text(im,(342,43),'무리가 다가온다',fg)
    d.line((612,27,618,33),fill=muted,width=2);d.line((618,27,612,33),fill=muted,width=2)
    return im

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    bg=scene();bg.save(OUT/'scene.png')
    mask=Image.new('L',(960,540));d=ImageDraw.Draw(mask)
    for x,y,r,b in REGIONS.values():d.rectangle((x,y,r-1,b-1),fill=255)
    mask.save(OUT/'ui_coverage_mask.png')
    allowed={tuple(bytes.fromhex(c[1:])) for c in COLORS};m=np.asarray(mask)>0
    report={'canvas':[960,540],'coverage_method':'union of complete HUD panel rectangles, including internal blank space',
            'ui_pixels':int(m.sum()),'ui_coverage_pct':float(m.mean()*100),'regions':REGIONS,
            'common_state':{'health_current':.6,'health_recent_damage':.08,'magazine_remaining':4,'magazine_capacity':7,
                'parts':['muzzle_filled','magazine_filled','sight_empty','trigger_empty'],'ammo_type':'일반탄','experience':.4,
                'notification':'무리가 다가온다','zombies':4,'crystals':2},'variants':{},'palette':COLORS,'text':WORDS,
            'claude_independent_review':'pending','movie_imitation':'No movie images, logos, titles or fonts referenced',
            'source_font':str(FONT.relative_to(ROOT))}
    outputs=[]
    for name in 'ABC':
        im=hud(bg,name);im.save(OUT/f'{name}.png');outputs.append(im);a=np.asarray(im)
        outside=sum(int(n) for c,n in zip(*np.unique(a.reshape(-1,3),axis=0,return_counts=True)) if tuple(c) not in allowed)
        report['variants'][name]={'palette_outside_pixels':outside,'palette_outside_pct':outside/a.shape[0]/a.shape[1]*100,
            'scene_outside_ui_identical':bool(np.array_equal(a[~m],np.asarray(bg)[~m])),
            'pure_white_pixels':int(np.all(a==255,axis=2).sum()),'danger_green_in_ui_pixels':int(sum(np.all(a[m]==tuple(bytes.fromhex(c[1:])),axis=1).sum() for c in [GREEN,LIME,GLOW]))}
    compare=Image.new('RGB',(2880,540),NAVY)
    for i,im in enumerate(outputs):compare.paste(im,(960*i,0))
    compare.save(OUT/'compare.png')
    report['scene_sha256']=hashlib.sha256(bg.tobytes()).hexdigest()
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    assert report['ui_coverage_pct']<=20 and all(v['palette_outside_pixels']==0 and v['scene_outside_ui_identical'] for v in report['variants'].values())
    print(json.dumps({'ui_coverage_pct':report['ui_coverage_pct'],'variants':report['variants']},ensure_ascii=False))

if __name__=='__main__':main()
