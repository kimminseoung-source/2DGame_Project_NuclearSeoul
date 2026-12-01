"""칼 기준 공통 머리/하체로 칼·라이플 정지와 Pixelorama 프로젝트 작성."""
from pathlib import Path
import hashlib
import json
import zipfile
import subprocess
import time
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
PRE=ROOT/'assets/characters/previews'
OUT=PRE/'hero_unified_v1'
BASE=PRE/'hero_redjacket_motion_v1/idle.png'
SWORD=PRE/'hero_sword_up_v3/idle_sword_up.png'


def save_pxo(path, common_lower, head, upper_frames):
    layers=[{'name':name,'type':0,'visible':True,'locked':locked,
             'opacity':1.0,'parent':-1,'new_cels_linked':locked}
            for name,locked in [('Common lower body',True),('Weapon pose and arms',False),('Common original head',True)]]
    for index in (0,2):
        layers[index]['link_sets']=[{'cels':list(range(len(upper_frames))),'hue':0.15}]
    frames=[]
    for _ in upper_frames:
        frames.append({'duration':1.0,'cels':[{'opacity':1.0,'z_index':0,'image_size':'Vector2i(64, 64)'} for _ in layers]})
    data={'pixelorama_version':'v1.2.4-stable','pxo_version':8,'size_x':64,'size_y':64,
          'color_mode':5,'layers':layers,'frames':frames,'current_frame':0,'current_layer':1,
          'fps':1,'tags':[],'guides':[],'brushes':[],'reference_images':[],
          'symmetry_points':[32,32],'next_keyframe_id':0}
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('data.json',json.dumps(data,ensure_ascii=False))
        for fi,upper in enumerate(upper_frames,1):
            for li,im in enumerate((common_lower,upper,head),1):
                z.writestr(f'image_data/frames/{fi}/layer_{li}',im.tobytes())


def main():
    OUT.mkdir(exist_ok=True)
    original=Image.open(BASE).convert('RGBA')
    sword=Image.open(SWORD).convert('RGBA')
    generated=Image.open(OUT/'rifle_pose_reference.png').convert('RGBA')
    data=np.asarray(generated).copy()
    data[:,:,3]=np.where(data[:,:,3]>=128,255,0)
    clean=Image.fromarray(data)
    crop=clean.crop(clean.getbbox())
    width=round(crop.width*37/crop.height)
    small=crop.resize((width,37),Image.Resampling.NEAREST)
    # Align the top-six-row hair centroid to the original head, not the rifle's
    # extended bounding-box centre. The gun must not shift the whole character.
    small_array=np.asarray(small)
    hair=np.argwhere(small_array[:6,:,3]>0)
    hair_center=float(hair[:,1].mean())
    x0=round(32.5-hair_center)
    guide=Image.new('RGBA',(64,64)); guide.alpha_composite(small,(x0,21))
    guide.save(OUT/'rifle_aligned_guide.png')
    rgb=np.asarray(guide).copy()
    palette=np.unique(np.asarray(original)[np.asarray(original)[:,:,3]>0,:3],axis=0).astype(np.int32)
    mask=(rgb[:,:,3]>0)
    # Preserve a restrained neutral range for metal; skin/clothing is remapped
    # to actual original sword colors, without applying PixelOE.
    gun=np.zeros((64,64),bool);gun[27:36,31:61]=True
    chroma=rgb[:,:,:3].max(2).astype(int)-rgb[:,:,:3].min(2).astype(int)
    metal=mask & gun & (chroma<24)
    cloth=mask & ~metal
    pixels=rgb[cloth,:3].astype(np.int32)
    distances=((pixels[:,None,:]-palette[None,:,:])**2).sum(2)
    rgb[cloth,:3]=palette[distances.argmin(1)].astype(np.uint8)
    recolored=Image.fromarray(rgb)
    # Shared data layers, not independent redraws of the head/legs.
    head=Image.new('RGBA',(64,64));head.alpha_composite(sword.crop((27,20,38,30)),(27,20))
    lower=Image.new('RGBA',(64,64));lower.alpha_composite(sword.crop((0,43,64,64)),(0,43))
    sword_upper=sword.copy();sd=ImageDraw.Draw(sword_upper);sd.rectangle((0,43,63,63),fill=(0,0,0,0));sd.rectangle((27,20,37,29),fill=(0,0,0,0))
    rifle_upper=Image.new('RGBA',(64,64));rifle_upper.alpha_composite(recolored.crop((0,30,64,43)),(0,30))
    # The barrel is level with the lower face. Preserve its top rows to the
    # right of the protected head instead of clipping the rifle at row30.
    rifle_upper.alpha_composite(recolored.crop((38,0,64,30)),(38,0))
    # Keep the original neck base so the shared head does not float.
    rifle_upper.alpha_composite(sword.crop((31,30,35,31)),(31,30))
    variants=[]
    for upper in (sword_upper,rifle_upper):
        im=lower.copy();im.alpha_composite(upper);im.alpha_composite(head);variants.append(im)
    for name,im in zip(('sword_idle','rifle_aim'),variants):im.save(OUT/f'{name}.png')
    head.save(OUT/'common_head.png');lower.save(OUT/'common_lower.png')
    sword_upper.save(OUT/'sword_upper.png');rifle_upper.save(OUT/'rifle_upper.png')
    save_pxo(OUT/'hero_common.pxo',lower,head,(sword_upper,rifle_upper))
    sheet=Image.new('RGB',(512,300),(69,78,67));d=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    for i,(label,im) in enumerate(zip(('Sword baseline','Rifle - shared character'),variants)):
        d.text((i*256+8,8),label,font=font,fill='white')
        scaled=im.resize((256,256),Image.Resampling.NEAREST);sheet.paste(scaled,(i*256,36),scaled)
    sheet.save(OUT/'weapon_comparison_4x.png')
    before,after=[np.asarray(im) for im in variants]
    report={'stage':'unified_static_pair_user_review_pending','size':[64,64],
            'baseline':str(BASE.relative_to(ROOT)),'sword_pose':str(SWORD.relative_to(ROOT)),
            'shared_head_identical':bool(np.array_equal(before[20:30,27:38],after[20:30,27:38])),
            'shared_lower_identical':bool(np.array_equal(before[43:],after[43:])),
            'sword_preserved_exactly':bool(np.array_equal(before,np.asarray(sword))),
            'feet_bottom':[im.getbbox()[3] for im in variants],
            'partial_alpha':[int(((np.asarray(im)[:,:,3]>0)&(np.asarray(im)[:,:,3]<255)).sum()) for im in variants],
            'rifle_guide_fit':{'crop':list(clean.getbbox()),'native_width':width,'x':x0,'y':21},
            'source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (BASE,SWORD)},
            'pixelorama_project':'hero_common.pxo','pixelorama_roundtrip_verified':False,
            'limits':['Static pair only; rifle arms/shoulder/waist appearance requires visual review.',
                      'Common layers guarantee head/lower identity, not full-body aesthetic correctness.',
                      'No game integration or animation completion.']}
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    args=argparse.ArgumentParser()
    args.add_argument('--pixelorama',type=Path)
    options=args.parse_args()
    if options.pixelorama:
        exported=OUT/'pixelorama_verified.png'
        old_stamp=exported.stat().st_mtime_ns if exported.exists() else None
        completed=subprocess.run([str(options.pixelorama),'--headless','--max-fps','60','--quit-after','180',
                                  '--','--export','--spritesheet','--output',str(exported),str(OUT/'hero_common.pxo')],
                                 capture_output=True,text=True,timeout=30)
        if completed.returncode:
            raise RuntimeError(completed.stderr or completed.stdout)
        for _ in range(30):
            if exported.exists() and exported.stat().st_mtime_ns!=old_stamp:break
            time.sleep(.1)
        exported_image=Image.open(exported).convert('RGBA')
        checks=[]
        for i,im in enumerate(variants):
            wanted=np.asarray(im)
            actual=np.asarray(exported_image.crop((i*64,0,(i+1)*64,64)))
            visible=wanted[:,:,3]>0
            checks.append(bool(np.array_equal(wanted[:,:,3],actual[:,:,3]) and np.array_equal(wanted[visible],actual[visible])))
        report['pixelorama_roundtrip_verified']=all(checks)
        report['pixelorama_export_visible_pixel_checks']=checks
        report['pixelorama_export_size']=list(exported_image.size)
        (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        if not all(checks):raise RuntimeError('Pixelorama exported pixels differ')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
