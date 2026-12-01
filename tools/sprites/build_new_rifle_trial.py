"""Prepare new whole-body AI poses for a small 96px trial, no old-body splicing."""
from pathlib import Path
import json,hashlib,zipfile
import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/characters/previews/hero_rifle_new_v1'
SIZE=96

def rgba(path):
    a=np.array(Image.open(path).convert('RGBA'));a[:,:,3]=np.where(a[:,:,3]>=128,255,0)
    a[a[:,:,3]==0]=0
    return Image.fromarray(a)

def transform(im,scale,x,y):
    small=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.NEAREST)
    canvas=Image.new('RGBA',(SIZE,SIZE));canvas.alpha_composite(small,(x,y));return canvas

def makegif(path,frames,durations):
    rgb=[]
    for f in frames:
        bg=Image.new('RGBA',(SIZE,SIZE),(65,74,64,255));bg.alpha_composite(f)
        rgb.append(bg.convert('RGB').resize((288,288),Image.Resampling.NEAREST))
    atlas=Image.new('RGB',(288,len(rgb)*288))
    for i,f in enumerate(rgb):atlas.paste(f,(0,i*288))
    palette=atlas.quantize(colors=128)
    q=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in rgb]
    q[0].save(path,save_all=True,append_images=q[1:],duration=durations,loop=0,optimize=False,disposal=2)

def pxo(frames):
    layer=dict(name='Coherent whole body',type=0,visible=True,locked=False,opacity=1.,parent=-1,new_cels_linked=False)
    data=dict(pixelorama_version='v1.2.4-stable',pxo_version=8,size_x=96,size_y=96,color_mode=5,layers=[layer],
        frames=[dict(duration=1.,cels=[dict(opacity=1.,z_index=0,image_size='Vector2i(96, 96)')]) for _ in frames],
        current_frame=0,current_layer=0,fps=10,tags=[],guides=[],brushes=[],reference_images=[],symmetry_points=[48,48],next_keyframe_id=0)
    with zipfile.ZipFile(OUT/'new_rifle_trial.pxo','w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('data.json',json.dumps(data))
        for i,im in enumerate(frames,1):z.writestr(f'image_data/frames/{i}/layer_1',im.tobytes())

def main():
    paths=[OUT/n for n in ['reference.png','raw_low.png','raw_raise.png','raw_walk.png']]
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    # One transform for all three standing poses, one for every walk cell.
    # No per-key height scaling, foot snapping, limb rotation or old lower body.
    stand_scale=56/789;walk_scale=56/404
    frames={s:transform(rgba(OUT/f),stand_scale,4,0) for s,f in [('low','raw_low.png'),('raise','raw_raise.png'),('aim','reference.png')]}
    sheet=rgba(OUT/'raw_walk.png')
    for i in range(8):
        x0=(i%4)*sheet.width//4;y0=(i//4)*sheet.height//2
        x1=(i%4+1)*sheet.width//4;y1=(i//4+1)*sheet.height//2
        frames[f'walk_{i}']=transform(sheet.crop((x0,y0,x1,y1)),walk_scale,18,23)
    # Exact shared new head, while leaving neck/shoulder/arms/hips from the
    # coherent full pose. This does not reuse the rejected original character.
    head_box=(36,25,57,38)
    mask=Image.new('L',(SIZE,SIZE));md=ImageDraw.Draw(mask)
    md.rectangle((36,25,56,34),fill=255)
    md.rectangle((39,35,51,35),fill=255)
    md.rectangle((44,36,52,36),fill=255)
    md.rectangle((49,37,50,37),fill=255)
    head_mask=np.array(mask)>0
    head_source=np.array(frames['aim'])
    # A shaped mask stops below the jaw and excludes the rifle sights/stock;
    # a rectangle here would copy an unwanted floating gun into low-ready.
    shared=np.zeros_like(head_source);shared[head_mask]=head_source[head_mask]
    Image.fromarray(shared).save(OUT/'common_head.png')
    for name,im in frames.items():
        if name!='aim':
            a=np.array(im);a[head_mask]=head_source[head_mask];frames[name]=im=Image.fromarray(a)
        im.save(OUT/f'{name}.png')
    timeline=[('low',600),('raise',140),('aim',600)]+[(f'walk_{i}',100) for i in range(8)]+[('aim',400),('raise',140),('low',600)]
    makegif(OUT/'ready_walk.gif',[frames[s] for s,_ in timeline],[t for _,t in timeline])
    makegif(OUT/'shoulder.gif',[frames[s] for s in ['low','raise','aim','raise']],[600,140,600,140])
    makegif(OUT/'walk.gif',[frames[f'walk_{i}'] for i in range(8)],[100]*8)
    overview=Image.new('RGB',(4*288,3*312),(65,74,64));d=ImageDraw.Draw(overview)
    for k,(name,im) in enumerate(frames.items()):
        scaled=im.resize((288,288),Image.Resampling.NEAREST);x=(k%4)*288;y=(k//4)*312
        overview.paste(scaled,(x,y),scaled);d.text((x+8,y+288),name)
    overview.save(OUT/'states_3x.png')
    pxo(list(frames.values()))
    checks=[]
    for name,im in frames.items():
        a=np.array(im)
        checks.append(dict(name=name,bbox=im.getbbox(),head_exact=bool(np.array_equal(a[head_mask],head_source[head_mask])),
            alpha_binary=bool(set(np.unique(a[:,:,3]))<={0,255}),border_pixels=int(np.count_nonzero(a[[0,-1],:,3])+np.count_nonzero(a[:,[0,-1],3]))))
    report=dict(canvas=[96,96],body_height_reference=56,head_box=head_box,checks=checks,input_sha256=hashes,
        source_unchanged=all(hashlib.sha256((OUT/name).read_bytes()).hexdigest()==h for name,h in hashes.items()),
        old_character_parts_used=False,independent_limb_shift=False,per_frame_scale=False,per_frame_ground_snap=False,
        standing_transform=dict(scale=stand_scale,offset=[4,0]),walk_transform=dict(scale=walk_scale,offset=[18,23]),
        palette='source colours, one shared GIF palette per animation',game_integrated=False,
        foot_contact='not measured; art sequence candidate only',user_visual_approval='pending')
    assert all(c['head_exact'] and c['alpha_binary'] and c['border_pixels']==0 for c in checks)
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    (OUT/'timeline.json').write_text(json.dumps(timeline,indent=2),encoding='utf8')
    print(json.dumps({'poses':len(frames),'checks':checks},ensure_ascii=False))

if __name__=='__main__':main()
