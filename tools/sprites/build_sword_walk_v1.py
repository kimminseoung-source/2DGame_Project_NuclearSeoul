"""v3 상체와 기존 AI 근접 보행 하체6장으로 확인용 루프 제작."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[2]
PRE=ROOT/'assets/characters/previews'
OUT=PRE/'hero_sword_walk_v1'
IDLE=PRE/'hero_sword_up_v3/idle_sword_up.png'
LEGS=PRE/'hero_melee_identity_v1'
BOB=[0,1,0,0,1,0]
HEAD_ROWS={21:(32,33),22:(31,35),23:(30,36),24:(30,36),25:(29,36),26:(30,35),27:(31,36),28:(32,34),29:(32,34)}
SUPPORT_BOXES=[(35,53,44,58),(30,52,38,58),(28,53,35,58),
               (35,53,42,58),(28,53,35,58),(28,53,35,58)]


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    OUT.mkdir(exist_ok=True)
    sources=[IDLE]+[LEGS/f'walk_{i}.png' for i in range(6)]
    before={str(p.relative_to(ROOT)):sha(p) for p in sources}
    idle=Image.open(IDLE).convert('RGBA')
    upper=idle.crop((0,0,64,43))
    headmask=np.zeros((64,64),bool)
    for y,(a,b) in HEAD_ROWS.items(): headmask[y,a:b]=True
    raw=np.asarray(idle)
    expected=raw[headmask].tobytes()
    frames=[]; checks=[]
    for i,dy in enumerate(BOB):
        source=Image.open(LEGS/f'walk_{i}.png').convert('RGBA')
        clean=source.copy()
        # The source is a full-body melee frame. Remove its old downward sword
        # and the palm pixels that extend below our new held upper body.
        a=np.asarray(source)
        visible=np.argwhere(a[49:52,:,3]>0)
        right_limit=int(visible[:,1].max())
        for y in range(41,49):
            for x in range(33,64):
                r,g,b,alpha=source.getpixel((x,y))
                if x>right_limit:
                    clean.putpixel((x,y),(0,0,0,0))
                elif alpha and r>=180 and g>=135:
                    clean.putpixel((x,y),(76,61,54,255))
        frame=Image.new('RGBA',(64,64))
        frame.alpha_composite(clean.crop((0,41,64,64)),(0,41))
        frame.alpha_composite(upper,(0,dy))
        frame.save(OUT/f'walk_{i}.png')
        data=np.asarray(frame)
        aligned=np.roll(data,-dy,axis=0)
        alpha=data[:,:,3]
        # Below the highest possible upper-body edge, all pixels must remain
        # the source AI walk frame, rather than rotated/rescaled limb patches.
        checks.append({'frame':i,'bob_y':dy,'bbox':list(frame.getbbox()),
                       'head_identical':aligned[headmask].tobytes()==expected,
                       'lower_source_unchanged_y49_on':bool(np.array_equal(data[49:],np.asarray(source)[49:])),
                       'source_sword_cleanup_right_limit':right_limit,
                       'partial_alpha':int(((alpha>0)&(alpha<255)).sum()),
                       'border':int((alpha[0]>0).sum()+(alpha[-1]>0).sum()+(alpha[:,0]>0).sum()+(alpha[:,-1]>0).sum())})
        frames.append(frame)
    idle.save(OUT/'idle.png')
    sheet=Image.new('RGB',(1152,222),(69,78,67)); d=ImageDraw.Draw(sheet)
    for i,im in enumerate(frames):
        d.text((i*192+8,5),f'FRAME {i}',fill='white')
        p=im.resize((192,192),Image.Resampling.NEAREST); sheet.paste(p,(192*i,28),p)
    sheet.save(OUT/'contact_sheet_3x.png')
    loop=[]
    for frame in frames:
        im=Image.new('RGB',(192,192),(69,78,67))
        large=frame.resize((192,192),Image.Resampling.NEAREST); im.paste(large,mask=large)
        loop.append(im)
    loop[0].save(OUT/'walk_loop_3x.gif',save_all=True,append_images=loop[1:],duration=100,loop=0,disposal=2)
    # Constant input travel, repeat two cycles over a stationary floor. This
    # exposes source-foot sliding instead of pretending root motion fixes it.
    moving=[]
    for t in range(24):
        im=Image.new('RGB',(480,216),(69,78,67)); d=ImageDraw.Draw(im)
        d.line((0,194,480,194),fill=(105,113,100))
        for x in range(0,480,24):d.line((x,194,x,199),fill=(105,113,100))
        large=frames[t%6].resize((192,192),Image.Resampling.NEAREST)
        im.paste(large,(int(8+t*8),20),large)
        moving.append(im)
    moving[0].save(OUT/'moving_walk_3x.gif',save_all=True,append_images=moving[1:],duration=100,loop=0,disposal=2)
    transition=[]
    for frame in [idle]*4+frames*2+[frames[0]]+[idle]*4:
        im=Image.new('RGB',(192,192),(69,78,67)); p=frame.resize((192,192),Image.Resampling.NEAREST); im.paste(p,mask=p);transition.append(im)
    transition[0].save(OUT/'idle_walk_idle_3x.gif',save_all=True,append_images=transition[1:],duration=100,loop=0,disposal=2)
    after={str(p.relative_to(ROOT)):sha(p) for p in sources}
    support=[]
    for i,frame in enumerate(frames):
        x0,y0,x1,y1=SUPPORT_BOXES[i]
        pixels=np.argwhere(np.asarray(frame)[y1-2:y1,x0:x1,3]>0)
        if len(pixels):
            center=float(pixels[:,1].mean()+x0)
            support.append({'frame':i,'sample_foot_native_x':round(center,3),
                            'preview_world_x':round(center+(i%3)*16/6,3)})
    spans=[]
    for group in (support[:3],support[3:]):
        xs=[x['preview_world_x'] for x in group]
        spans.append(round(max(xs)-min(xs),3))
    report={'status':'preview_self_checks_only','frames':checks,'duration_ms':100,
            'size':[64,64],'source_hashes':before,'sources_unchanged':before==after,
            'method':'v3 upper-body plus existing AI walk lower body, old sword cleaned; feet below row49 unchanged',
            'bob_y':BOB,'preview_screen_scale':3,'nominal_travel_native_px_per_cycle':16,
            'foot_contact_quality':'Inherited existing legs; full support interval/sliding NOT passed.',
            'support_foot_samples':support,'sampled_support_span_native_px':spans,
            'support_sample_limit':'Boot-bottom centroid samples, NOT full support-contact tracking.',
            'game_integrated':False,'user_approved':False,
            'limits':['Not a new six-pose full-body generation.','Upper torso is held to preserve v3; stop/hip junction needs visual review.','Moving GIF is an offline preview, not a game capture.','Frame count/head equality are not naturalness proof.']}
    report['structural_pass']=before==after and all(c['head_identical'] and c['lower_source_unchanged_y49_on'] and c['partial_alpha']==0 and c['border']==0 for c in checks)
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'structural_pass':report['structural_pass'],'frames':checks},ensure_ascii=False))
    if not report['structural_pass']:raise SystemExit('Structural check failed')


if __name__=='__main__':main()
