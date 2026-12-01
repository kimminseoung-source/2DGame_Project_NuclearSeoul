"""공통 캐릭터의 붕대만 기존 피부색으로 편집. 원본/자세 보존."""
from pathlib import Path
import hashlib
import json
import subprocess
import time
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from build_unified_hero_v1 import save_pxo

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'assets/characters/previews/hero_unified_v1'
OUT=ROOT/'assets/characters/previews/hero_unified_no_bandage_v1'
RECOLORS={(29,36):(113,71,56),(30,36):(225,164,121),
          (28,37):(175,108,76),(29,37):(225,162,119),(30,37):(208,139,98),
          (29,38):(208,139,98),(30,38):(175,108,76),(30,39):(113,71,56)}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--pixelorama',type=Path);args=parser.parse_args()
    OUT.mkdir(exist_ok=True)
    names=('sword_idle','rifle_aim')
    paths=[SOURCE/f'{name}.png' for name in names]+[SOURCE/'hero_common.pxo']
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    old=[Image.open(SOURCE/f'{name}.png').convert('RGBA') for name in names]
    new=[im.copy() for im in old]
    for xy,rgb in RECOLORS.items():new[0].putpixel(xy,(*rgb,255))
    for name,im in zip(names,new):im.save(OUT/f'{name}.png')
    head=Image.open(SOURCE/'common_head.png').convert('RGBA')
    lower=Image.open(SOURCE/'common_lower.png').convert('RGBA')
    sword_upper=Image.open(SOURCE/'sword_upper.png').convert('RGBA')
    rifle_upper=Image.open(SOURCE/'rifle_upper.png').convert('RGBA')
    for xy,rgb in RECOLORS.items():sword_upper.putpixel(xy,(*rgb,255))
    for name,im in (('common_head',head),('common_lower',lower),('sword_upper',sword_upper),('rifle_upper',rifle_upper)):
        im.save(OUT/f'{name}.png')
    save_pxo(OUT/'hero_common_no_bandage.pxo',lower,head,(sword_upper,rifle_upper))
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    sheet=Image.new('RGB',(512,300),(69,78,67));d=ImageDraw.Draw(sheet)
    for i,(label,im) in enumerate(zip(('Sword - bare arm','Rifle - bare arms'),new)):
        d.text((i*256+8,8),label,font=font,fill='white')
        large=im.resize((256,256),Image.Resampling.NEAREST);sheet.paste(large,(i*256,36),large)
    sheet.save(OUT/'weapon_comparison_4x.png')
    detail=Image.new('RGB',(256,220),(69,78,67));d=ImageDraw.Draw(detail)
    for i,(label,im) in enumerate(zip(('Before','After'),(old[0],new[0]))):
        d.text((i*128+8,7),label,font=font,fill='white')
        crop=im.crop((25,32,33,43)).resize((128,176),Image.Resampling.NEAREST)
        detail.paste(crop,(i*128,36),crop)
    detail.save(OUT/'bandage_before_after.png')
    mask=np.zeros((64,64),bool)
    for x,y in RECOLORS:mask[y,x]=True
    a,b=np.asarray(old[0]),np.asarray(new[0]);changed=np.any(a!=b,axis=2)
    report={'stage':'bare_arm_static_pair_user_review','changed_pixels_sword':int(changed.sum()),
            'changed_pixels_rifle':int(np.any(np.asarray(old[1])!=np.asarray(new[1]),axis=2).sum()),
            'outside_bandage_changes':int((changed&~mask).sum()),
            'alpha_silhouette_unchanged':bool(np.array_equal(a[:,:,3],b[:,:,3])),
            'head_unchanged':bool(np.array_equal(a[:30],b[:30])),
            'lower_unchanged':bool(np.array_equal(a[43:],b[43:])),
            'source_hashes':hashes,'sources_unchanged':all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in hashes.items()),
            'recolors':[{'xy':list(xy),'before':list(old[0].getpixel(xy)),'after':list(new[0].getpixel(xy))} for xy in RECOLORS],
            'pixelorama_roundtrip_verified':False,
            'note':'Rifle already has bare arms and is preserved exactly. No pose or weapon edit.',
            'game_integrated':False}
    if args.pixelorama:
        exported=OUT/'pixelorama_verified.png';stamp=exported.stat().st_mtime_ns if exported.exists() else None
        run=subprocess.run([str(args.pixelorama),'--headless','--max-fps','60','--quit-after','180',
                            '--','--export','--spritesheet','--output',str(exported),str(OUT/'hero_common_no_bandage.pxo')],
                           capture_output=True,text=True,timeout=30)
        if run.returncode:raise RuntimeError(run.stderr or run.stdout)
        for _ in range(30):
            if exported.exists() and exported.stat().st_mtime_ns!=stamp:break
            time.sleep(.1)
        rendered=Image.open(exported).convert('RGBA');checks=[]
        for i,im in enumerate(new):
            wanted=np.asarray(im);actual=np.asarray(rendered.crop((i*64,0,(i+1)*64,64)));visible=wanted[:,:,3]>0
            checks.append(bool(np.array_equal(wanted[:,:,3],actual[:,:,3]) and np.array_equal(wanted[visible],actual[visible])))
        report['pixelorama_roundtrip_verified']=all(checks)
        report['pixelorama_frame_matches']=checks
    report['structural_pass']=report['sources_unchanged'] and report['outside_bandage_changes']==0 and report['alpha_silhouette_unchanged'] and report['head_unchanged'] and report['lower_unchanged'] and report['changed_pixels_rifle']==0
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('recolors','source_hashes')},ensure_ascii=False))
    if not report['structural_pass'] or (args.pixelorama and not report['pixelorama_roundtrip_verified']):raise SystemExit('Verification failed')


if __name__=='__main__':main()
