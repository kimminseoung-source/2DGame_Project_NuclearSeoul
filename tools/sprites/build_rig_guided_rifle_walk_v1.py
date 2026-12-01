"""Use measured rig guide correction for key4, preserve the other 7 whole poses."""
from pathlib import Path
import shutil,json,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import build_new_rifle_trial as builder
ROOT=Path(__file__).resolve().parents[2]
PRE=ROOT/'assets/characters/previews'
BASE=PRE/'hero_rifle_new_v1'
OUT=PRE/'hero_rifle_rig_walk_v1'

def main():
    OUT.mkdir(exist_ok=True)
    for name in ['reference.png','raw_low.png','raw_raise.png']:
        shutil.copy2(BASE/name,OUT/name)
    before=Image.open(BASE/'raw_walk.png').convert('RGBA')
    fix=Image.open(OUT/'raw_walk_fix_source.png').convert('RGBA')
    assert before.size==fix.size,'Unexpected cell layout; do not guess alignment'
    w,h=before.size;box=(3*w//4,0,w,h//2)
    sheet=before.copy();sheet.paste(fix.crop(box),box[:2]);sheet.save(OUT/'raw_walk.png')
    # Check every pixel outside the edited fourth full-body cell is unchanged.
    a=np.array(before);b=np.array(sheet);mask=np.zeros(a.shape[:2],bool);mask[:h//2,3*w//4:]=True
    assert np.array_equal(a[~mask],b[~mask])
    builder.OUT=OUT;builder.main()
    checks={f'walk_{i}':bool(np.array_equal(np.array(Image.open(BASE/f'walk_{i}.png')),np.array(Image.open(OUT/f'walk_{i}.png')))) for i in range(8) if i!=3}
    assert all(checks.values())
    font=ImageFont.truetype(str(ROOT/'assets/fonts/galmuri/Galmuri11.ttf'),22)
    compare=Image.new('RGB',(576,324),(65,74,64));d=ImageDraw.Draw(compare)
    for col,folder in enumerate((BASE,OUT)):
        im=Image.open(folder/'walk_3.png').convert('RGBA').resize((288,288),Image.Resampling.NEAREST)
        compare.paste(im,(col*288,18),im)
    d.text((12,7),'이전 4번째',font=font,fill=(230,224,210));d.text((300,7),'수정 4번째',font=font,fill=(230,224,210))
    d.text((300,294),'왼발 전진 후보',font=font,fill=(85,185,225));compare.save(OUT/'fourth_before_after.png')
    sheet=Image.new('RGB',(4*288,2*324),(65,74,64));d=ImageDraw.Draw(sheet)
    for i in range(8):
        x=i%4*288;y=i//4*324;im=Image.open(OUT/f'walk_{i}.png').convert('RGBA').resize((288,288),Image.Resampling.NEAREST)
        sheet.paste(im,(x,y+18),im);d.text((x+8,y+4),f'{i+1}',font=font,fill=(230,224,210))
        label=['오른발 접촉','오른발 지지','왼발 통과','왼발 전진','왼발 접촉','왼발 지지','오른발 통과','오른발 전진'][i]
        d.text((x+8,y+296),label,font=font,fill=(85,185,225) if i in (2,3,4,5) else (242,181,68))
    sheet.save(OUT/'sequence_review.png')
    v=json.loads((OUT/'validation.json').read_text(encoding='utf8'))
    v['other_seven_poses_exact']=checks;v['changed_pose_index']=3;v['guide']='hero_rifle_rigguide_v1/guide_sheet.png'
    v['rig_guide_does_not_control_pixels']='AI edit follows guide visually; not mesh skinning/automatic retarget of sprite'
    v['visual_foot_identity']='bright cargo pocket R planted; darker L forward on key4, maker visual review only; user confirmation pending'
    v['physical_foot_plant']='not measured';(OUT/'validation.json').write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
    print('Key4 full-pose correction prepared; other 7 native walk frames byte-pixel identical')

if __name__=='__main__':main()
