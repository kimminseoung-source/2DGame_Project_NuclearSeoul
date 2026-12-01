"""대표 보행1장의 허리/골반을 이미지편집 결과로 다시 연결. 원본 보존."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
PRE=ROOT/'assets/characters/previews'
OUT=PRE/'hero_sword_walk_v2'
SOURCE=PRE/'hero_sword_walk_v1/walk_0.png'


def main():
    source=Image.open(SOURCE).convert('RGBA')
    guide=Image.open(OUT/'ai_normalized_guide.png').convert('RGBA')
    before=np.asarray(source)
    mask=np.zeros((64,64),bool)
    # Broad, irregular waist edit: do not retain the old horizontal splice.
    for y,a,b in [(38,24,39),(39,23,40),(40,23,40),(41,22,41),
                  (42,22,41),(43,22,41),(44,22,41),(45,23,41),(46,24,40),(47,25,39)]:
        mask[y,a:b]=True
    # Preserve the existing forearms/fingers and the separate raised blade.
    for y in range(38,43):
        for x in range(27,38):
            r,g,b,a=source.getpixel((x,y))
            if a and r>=120 and g>=90 and b>=70:
                mask[y,x]=False
    blade=np.asarray(Image.open(PRE/'hero_sword_up_v2/sword_raised_layer.png').convert('RGBA'))[:,:,3]>0
    mask[blade]=False
    result=before.copy()
    result[mask]=np.asarray(guide)[mask]
    # Keep original index palette character: nearest reference color, not a
    # new image-wide palette reduction or PixelOE pass.
    colors=np.unique(before[before[:,:,3]>0,:3],axis=0).astype(np.int32)
    opaque=mask & (result[:,:,3]>0)
    rgb=result[opaque,:3].astype(np.int32)
    distances=((rgb[:,None,:]-colors[None,:,:])**2).sum(2)
    result[opaque,:3]=colors[distances.argmin(1)].astype(np.uint8)
    im=Image.fromarray(result)
    im.save(OUT/'walk_0.png')
    Image.fromarray((mask*255).astype(np.uint8)).save(OUT/'waist_edit_mask.png')
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    sheet=Image.new('RGB',(512,300),(69,78,67));d=ImageDraw.Draw(sheet)
    for i,(title,frame) in enumerate((('Before: pasted waist',source),('After: waist redraw',im))):
        d.text((i*256+8,8),title,font=font,fill='white')
        large=frame.resize((256,256),Image.Resampling.NEAREST)
        sheet.paste(large,(i*256,36),large)
    sheet.save(OUT/'waist_comparison_4x.png')
    detail=Image.new('RGB',(512,290),(69,78,67));d=ImageDraw.Draw(detail)
    for i,(title,frame) in enumerate((('Before',source),('After',im))):
        d.text((i*256+8,8),title,font=font,fill='white')
        crop=frame.crop((22,35,42,55)).resize((256,256),Image.Resampling.NEAREST)
        detail.paste(crop,(i*256,32),crop)
    detail.save(OUT/'waist_detail.png')
    changed=np.any(before!=result,axis=2)
    report={'stage':'one_frame_waist_redraw_candidate','size':list(im.size),
            'method':'built-in image_gen waist design, nearest normalized guide, irregular local patch preserving source head/feet/weapon',
            'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            'changed_pixels':int(changed.sum()),'outside_mask_changes':int((changed&~mask).sum()),
            'head_unchanged':bool(np.array_equal(before[:32],result[:32])),
            'boots_and_lower_legs_unchanged':bool(np.array_equal(before[48:],result[48:])),
            'partial_alpha':int(((result[:,:,3]>0)&(result[:,:,3]<255)).sum()),
            'limits':['Representative frame only; other five frames not yet redrawn.','Irregular patch still requires silhouette/shading review; structure is not naturalness proof.','No game integration.']}
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
