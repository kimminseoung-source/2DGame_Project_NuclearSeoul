"""공통 맨팔 캐릭터 라이플 들기/발사/복귀 확인용 시연."""
from pathlib import Path
import hashlib
import json
import zipfile
import argparse
import subprocess
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from build_unified_hero_v1 import save_pxo

ROOT=Path(__file__).resolve().parents[2]
PRE=ROOT/'assets/characters/previews'
BASE=PRE/'hero_unified_no_bandage_v1'
OUT=PRE/'hero_rifle_cycle_v1'
TIMELINE=[('low',550),('raise',100),('aim',350),('fire',40),('recoil',70),
          ('settle',90),('aim',500),('raise',100),('low',400)]


def normalized_pose(path, aim):
    image=Image.open(path).convert('RGBA');raw=np.asarray(image).copy()
    raw[:,:,3]=np.where(raw[:,:,3]>=128,255,0)
    image=Image.fromarray(raw);bbox=image.getbbox();crop=image.crop(bbox)
    width=round(crop.width*37/crop.height)
    small=crop.resize((width,37),Image.Resampling.NEAREST)
    a=np.asarray(small);hair=np.argwhere(a[:6,:,3]>0)
    x=round(32.5-float(hair[:,1].mean()))
    canvas=Image.new('RGBA',(64,64));canvas.alpha_composite(small,(x,21))
    a=np.asarray(canvas).copy();source=np.asarray(aim)
    palette=np.unique(source[source[:,:,3]>0,:3],axis=0).astype(np.int32)
    rgb=a[:,:,:3];opaque=a[:,:,3]>0
    neutral=(rgb.max(2).astype(int)-rgb.min(2).astype(int))<24
    cloth=opaque&~neutral
    colors=rgb[cloth].astype(np.int32)
    dist=((colors[:,None,:]-palette[None,:,:])**2).sum(2)
    a[cloth,:3]=palette[dist.argmin(1)].astype(np.uint8)
    guide=Image.fromarray(a)
    guide.save(OUT/f'{path.stem}_aligned.png')
    upper=Image.new('RGBA',(64,64))
    upper.alpha_composite(guide.crop((0,30,64,43)),(0,30))
    upper.alpha_composite(guide.crop((38,20,64,30)),(38,20))
    # Preserve the shared neck and the central waist where there is no new
    # hand/metal in front. Do not paste a whole horizontal row over the gun.
    target=np.asarray(upper).copy()
    for y in range(40,43):
        for xx in range(22,39):
            r,g,b,alpha=target[y,xx]
            skin=alpha>0 and r>130 and g>85 and int(r)-int(g)>25
            metal=alpha>0 and r>65 and max(int(r),int(g),int(b))-min(int(r),int(g),int(b))<24
            if not skin and not metal:target[y,xx]=source[y,xx]
    target[30,31:35]=source[30,31:35]
    return Image.fromarray(target),{'crop':list(bbox),'native_width':width,'x':x}


def shared_arms_weapon(aim, guide):
    """One immutable rifle/two-arm asset, no independently generated guns."""
    raw=np.asarray(aim);mask_im=Image.new('L',(64,64));d=ImageDraw.Draw(mask_im)
    d.polygon([(26,32),(29,31),(31,32),(34,30),(38,30),(39,32),
               (36,34),(31,36),(28,36),(26,35)],fill=255)
    d.polygon([(37,31),(43,30),(46,30),(46,33),(43,36),(40,37),(37,35)],fill=255)
    for y,x0,x1 in [(28,38,39),(28,48,50),(29,38,53),(30,34,53),
                   (31,38,43),(32,39,43),(33,39,42),(34,39,42)]:
        d.rectangle((x0,y,x1-1,y),fill=255)
    mask=np.asarray(mask_im)>0
    moving=np.zeros_like(raw);moving[mask]=raw[mask]
    body=raw.copy()
    original=np.asarray(Image.open(PRE/'hero_redjacket_motion_v1/idle.png').convert('RGBA'))
    g=np.asarray(guide)
    for y,x in np.argwhere(mask & (raw[:,:,3]>0)):
        if 26<=x<=37 and 30<=y<=40 and original[y,x,3]>0:
            r,gg,b,alpha=g[y,x]
            skin=r>130 and gg>85 and int(r)-int(gg)>25
            neutral=max(int(r),int(gg),int(b))-min(int(r),int(gg),int(b))<24
            if alpha and not skin and not neutral:
                body[y,x]=g[y,x]
            elif x<=29:body[y,x]=(99,64,58,255)
            elif x>=35:body[y,x]=(85,49,45,255)
            else:body[y,x]=(29,24,24,255)
        else:body[y,x]=(0,0,0,0)
    Image.fromarray(moving).save(OUT/'shared_arms_weapon.png')
    mask_im.save(OUT/'shared_arms_weapon_mask.png')
    Image.fromarray(body).save(OUT/'body_under_arms.png')
    return Image.fromarray(body),Image.fromarray(moving)


def pose_from_parts(body, moving, head, lower, degrees=0, dx=0, dy=0):
    transformed=moving.rotate(degrees,resample=Image.Resampling.NEAREST,
                             center=(28.5,31.5),expand=False)
    frame=body.copy()
    frame.alpha_composite(transformed,(dx,dy))
    draw=ImageDraw.Draw(frame)
    draw.rectangle((27,20,37,29),fill=(0,0,0,0))
    draw.rectangle((0,43,63,63),fill=(0,0,0,0))
    frame.alpha_composite(lower);frame.alpha_composite(head)
    return frame


def main():
    p=argparse.ArgumentParser();p.add_argument('--pixelorama',type=Path);args=p.parse_args()
    OUT.mkdir(exist_ok=True)
    aim=Image.open(BASE/'rifle_aim.png').convert('RGBA')
    head=Image.open(BASE/'common_head.png').convert('RGBA')
    lower=Image.open(BASE/'common_lower.png').convert('RGBA')
    before={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest()
            for f in (BASE/'rifle_aim.png',BASE/'hero_common_no_bandage.pxo')}
    low_upper,low_fit=normalized_pose(OUT/'low_pose_reference.png',aim)
    raise_upper,raise_fit=normalized_pose(OUT/'raise_pose_reference.png',aim)
    body,moving=shared_arms_weapon(aim,low_upper)
    frames={
        'low':pose_from_parts(body,moving,head,lower,-15),
        'raise':pose_from_parts(body,moving,head,lower,-7),
        'aim':pose_from_parts(body,moving,head,lower),
        'recoil':pose_from_parts(body,moving,head,lower,0,-1,-1),
        'settle':pose_from_parts(body,moving,head,lower,0,-1,0),
    }
    if not np.array_equal(np.asarray(frames['aim']),np.asarray(aim)):
        raise RuntimeError('Shared parts fail to reconstruct original aim')
    flash=aim.copy();d=ImageDraw.Draw(flash)
    d.polygon([(53,28),(55,27),(55,29),(57,29),(55,30),(56,32),(53,30)],fill=(244,170,54,255))
    d.line((53,29,55,29),fill=(255,238,185,255),width=1)
    frames['fire']=flash
    for name,im in frames.items():im.save(OUT/f'{name}.png')
    # Export project in the same state order/timing as the demo.
    upper_frames=[]
    for name,_ in TIMELINE:
        upper=frames[name].copy();d=ImageDraw.Draw(upper)
        d.rectangle((0,43,63,63),fill=(0,0,0,0));d.rectangle((27,20,37,29),fill=(0,0,0,0))
        upper_frames.append(upper)
    project=OUT/'rifle_cycle.pxo'
    save_pxo(project,lower,head,upper_frames)
    with zipfile.ZipFile(project) as z:files={n:z.read(n) for n in z.namelist()}
    data=json.loads(files['data.json']);data['fps']=10
    for frame,(_,duration) in zip(data['frames'],TIMELINE):frame['duration']=duration/100
    files['data.json']=json.dumps(data,ensure_ascii=False).encode('utf8')
    with zipfile.ZipFile(project,'w',zipfile.ZIP_DEFLATED) as z:
        for name,content in files.items():z.writestr(name,content)
    order=['low','raise','aim','fire','recoil','settle']
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
    sheet=Image.new('RGB',(1152,222),(69,78,67));sd=ImageDraw.Draw(sheet)
    for i,name in enumerate(order):
        sd.text((i*192+7,5),name,font=font,fill='white')
        im=frames[name].resize((192,192),Image.Resampling.NEAREST);sheet.paste(im,(i*192,28),im)
    sheet.save(OUT/'states_3x.png')
    images=[]
    for name,_ in TIMELINE:
        canvas=Image.new('RGB',(256,300),(69,78,67));cd=ImageDraw.Draw(canvas)
        cd.text((8,8),name,font=font,fill='white')
        im=frames[name].resize((256,256),Image.Resampling.NEAREST);canvas.paste(im,(0,36),im);images.append(canvas)
    palette_board=Image.new('RGB',(256*len(images),300))
    for i,im in enumerate(images):palette_board.paste(im,(i*256,0))
    palette=palette_board.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
    images=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in images]
    images[0].save(OUT/'ready_fire_recover.gif',save_all=True,append_images=images[1:],
                   duration=[ms for _,ms in TIMELINE],loop=0,disposal=2)
    burst=[('aim',400)]+[state for _ in range(3) for state in [('fire',40),('recoil',70),('settle',90),('aim',180)]]+[('aim',400)]
    burst_images=[]
    for name,_ in burst:
        bg=Image.new('RGB',(192,192),(69,78,67));im=frames[name].resize((192,192),Image.Resampling.NEAREST);bg.paste(im,mask=im);burst_images.append(bg)
    burst_images=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in burst_images]
    burst_images[0].save(OUT/'burst_recovery.gif',save_all=True,append_images=burst_images[1:],duration=[ms for _,ms in burst],loop=0,disposal=2)
    base=np.asarray(aim);checks={}
    for name,im in frames.items():
        a=np.asarray(im);alpha=a[:,:,3]
        checks[name]={'head_identical':bool(np.array_equal(base[20:30,27:38],a[20:30,27:38])),
                      'lower_identical':bool(np.array_equal(base[43:],a[43:])),
                      'partial_alpha':int(((alpha>0)&(alpha<255)).sum()),
                      'border':int((alpha[0]>0).sum()+(alpha[-1]>0).sum()+(alpha[:,0]>0).sum()+(alpha[:,-1]>0).sum()),
                      'bbox':list(im.getbbox())}
    report={'stage':'static_rifle_handling_demo','frames':checks,'timeline':TIMELINE,
            'duration_ms':sum(ms for _,ms in TIMELINE),'pose_guides':{'low':low_fit,'raise':raise_fit},
            'method':'One shared rifle and both-arm layer rotates around rear shoulder for ready/raise; no gun resizing.',
            'recoil':'Shared rifle and both arms move together (-1,-1), then (-1,0), then exact aim. Root/head/legs fixed.',
            'parts_poses':{'low_degrees':-15,'raise_degrees':-7,'shoulder_pivot':[28.5,31.5]},
            'sources_unchanged':all(hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h for f,h in before.items()),
            'source_hashes':before,'pixelorama_roundtrip_verified':False,'game_integrated':False,
            'limits':['Stationary handling only; no walk/moving fire or game hit validation.',
                      'AI pose guides were not used as final whole-body frames; common parts preserve weapon/hand proportions.',
                      'Rigid arm-group posing is a first stationary handling demo; elbow articulation needs visual review.',
                      'A shared head/lower body is not by itself naturalness proof.']}
    if args.pixelorama:
        exported=OUT/'pixelorama_export.png';old=exported.stat().st_mtime_ns if exported.exists() else None
        run=subprocess.run([str(args.pixelorama),'--headless','--max-fps','60','--quit-after','180','--','--export','--spritesheet','--output',str(exported),str(project)],capture_output=True,text=True,timeout=30)
        if run.returncode:raise RuntimeError(run.stderr or run.stdout)
        for _ in range(40):
            if exported.exists() and exported.stat().st_mtime_ns!=old:break
            time.sleep(.1)
        exported_im=Image.open(exported).convert('RGBA')
        tiles=[np.asarray(exported_im.crop((x,y,x+64,y+64))) for y in range(0,exported_im.height,64) for x in range(0,exported_im.width,64)]
        matches=[]
        for name,_ in TIMELINE:
            a=np.asarray(frames[name]);visible=a[:,:,3]>0
            matches.append(any(np.array_equal(a[:,:,3],t[:,:,3]) and np.array_equal(a[visible],t[visible]) for t in tiles))
        report['pixelorama_roundtrip_verified']=all(matches);report['pixelorama_frame_matches']=matches
    report['structural_pass']=report['sources_unchanged'] and all(c['head_identical'] and c['lower_identical'] and c['partial_alpha']==0 and c['border']==0 for c in checks.values())
    gif=Image.open(OUT/'ready_fire_recover.gif');gif_head=[];gif_ms=0
    for i in range(gif.n_frames):
        gif.seek(i);gif_ms+=gif.info.get('duration',0)
        decoded=gif.convert('RGB')
        gif_head.append(np.asarray(decoded.crop((27*4,20*4+36,38*4,30*4+36))))
    report['gif_decoded_duration_ms']=gif_ms
    report['gif_global_palette_head_stable']=all(np.array_equal(gif_head[0],a) for a in gif_head)
    report['gif_global_palette']=True
    embedded_timeline=json.dumps(TIMELINE)
    html='''<!doctype html><meta charset="utf-8"><title>Rifle animation inspection</title>
<style>body{margin:24px;background:#202723;color:#eee;font:16px sans-serif}canvas{image-rendering:pixelated;background:#454e43}section{display:flex;gap:24px;align-items:start}button{padding:8px 14px;margin:8px 6px 16px 0}p{margin:8px 0}</style>
<h2>Rifle ready / aim / fire / recover</h2><p>Offline animation preview. Fixed camera; shared head and feet.</p>
<button id="toggle">Pause</button><button id="next">Next state</button><button id="slow">Half speed</button><button id="restart">Restart</button>
<p id="status">Loading</p><section><div>Default scale 3x<br><canvas id="native" width="192" height="192"></canvas></div><div>Inspection 6x<br><canvas id="large" width="384" height="384"></canvas></div></section>
<p id="timeline"></p><script>
const timeline=TIMELINE_DATA, total=timeline.reduce((s,x)=>s+x[1],0), images={};
let elapsed=0,last=0,playing=true,speed=1,ticks=0,shotCount=0,previous='';
Promise.all([...new Set(timeline.map(x=>x[0]))].map(n=>new Promise(r=>{let im=new Image();im.onload=()=>{images[n]=im;r()};im.src=n+'.png'}))).then(()=>requestAnimationFrame(loop));
function indexAt(t){let s=0;for(let i=0;i<timeline.length;i++){s+=timeline[i][1];if(t%total<s)return i}return 0}
function render(){let idx=indexAt(elapsed),name=timeline[idx][0];if(playing&&name==='fire'&&previous!==name)shotCount++;previous=name;
for(let id of ['native','large']){let c=document.getElementById(id),ctx=c.getContext('2d');ctx.imageSmoothingEnabled=false;ctx.fillStyle='#454e43';ctx.fillRect(0,0,c.width,c.height);ctx.drawImage(images[name],0,0,c.width,c.height)}
document.getElementById('status').textContent=(playing?'PLAYING':'PAUSED')+' | state '+name+' | cycle '+Math.floor(elapsed/total)+' | rendered '+ticks+' | observed fire '+shotCount+' | '+Math.round(elapsed%total)+' / '+total+' ms';
document.getElementById('timeline').textContent=timeline.map((x,i)=>(i===idx?'[':'')+x[0]+' '+x[1]+'ms'+(i===idx?']':'')).join(' → ')}
function loop(now){if(last&&playing)elapsed+=(now-last)*speed;last=now;ticks++;render();requestAnimationFrame(loop)}
document.getElementById('toggle').onclick=()=>{playing=!playing;document.getElementById('toggle').textContent=playing?'Pause':'Play'};
document.getElementById('next').onclick=()=>{playing=false;document.getElementById('toggle').textContent='Play';let idx=(indexAt(elapsed)+1)%timeline.length;elapsed=timeline.slice(0,idx).reduce((s,x)=>s+x[1],0)};
document.getElementById('slow').onclick=()=>{speed=speed===1?.5:1;document.getElementById('slow').textContent=speed===1?'Half speed':'Normal speed'};
document.getElementById('restart').onclick=()=>{elapsed=0;shotCount=0;previous='';playing=true;document.getElementById('toggle').textContent='Pause'};
</script>'''.replace('TIMELINE_DATA',embedded_timeline)
    (OUT/'preview.html').write_text(html,encoding='utf8')
    (OUT/'timeline.json').write_text(json.dumps({'timeline':TIMELINE,'burst':burst},indent=2),encoding='utf8')
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'structural_pass':report['structural_pass'],'pixelorama_roundtrip_verified':report['pixelorama_roundtrip_verified'],'frames':checks},ensure_ascii=False))
    if not report['structural_pass']:raise SystemExit('Structural check failed')


if __name__=='__main__':main()
