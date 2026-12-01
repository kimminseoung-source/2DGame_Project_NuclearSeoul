"""기존 도트의 전완/양손/칼을 함께 맞춘 정지 후보. 원본·src 보존."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
PRE = ROOT / 'assets/characters/previews'
OUT = PRE / 'hero_sword_up_v4'
REF = PRE / 'hero_redjacket_motion_v1/idle.png'
V3 = PRE / 'hero_sword_up_v3/idle_sword_up.png'
INK = (24, 20, 21, 255)
SKIN = (225, 163, 121, 255)
LIGHT = (228, 174, 136, 255)
SHADE = (166, 105, 77, 255)


def main():
    OUT.mkdir(exist_ok=True)
    watched = (REF, V3)
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in watched}
    reference = Image.open(REF).convert('RGBA')
    previous = Image.open(V3).convert('RGBA')
    base = previous.copy()
    # Remove only the previous raised weapon by recovering its underlying
    # original colors. For pixels outside the original body, recover alpha0.
    old_blade = Image.open(PRE / 'hero_sword_up_v2/sword_raised_layer.png').convert('RGBA')
    blade_mask = np.asarray(old_blade)[:, :, 3] > 0
    for y, x in np.argwhere(blade_mask):
        base.putpixel((int(x), int(y)), reference.getpixel((int(x), int(y))))
    # Recover the v3 local grip region before redesigning the forearms.
    for y in range(35, 43):
        for x in range(27, 38):
            r, g, b, a = reference.getpixel((x, y))
            if a and r > 140 and g > 95:
                color = (81, 64, 56, 255) if y >= 41 else (
                    (29, 24, 24, 255) if 30 <= x <= 34 else
                    (109, 73, 63, 255) if x < 30 else (85, 49, 45, 255))
                base.putpixel((x, y), color)
    draw = ImageDraw.Draw(base)
    # Restore the previously enlarged lower hand to clothing.
    draw.line((31, 42, 34, 42), fill=(43, 34, 30, 255))
    # Continuous weapon, diagonal grip and guard, rendered UNDER the fingers.
    weapon = Image.new('RGBA', (64, 64))
    wd = ImageDraw.Draw(weapon)
    wd.line((31, 41, 36, 36), fill=INK, width=3)
    wd.line((31, 41, 36, 36), fill=(68, 47, 35, 255), width=1)
    wd.point((31, 41), fill=(146, 130, 130, 255))
    wd.line((36, 36, 48, 27), fill=INK, width=3)
    wd.line((37, 35, 48, 27), fill=(157, 139, 135, 255), width=2)
    wd.line((37, 35, 47, 27), fill=(230, 206, 192, 255), width=1)
    wd.line((35, 35, 37, 37), fill=INK, width=1)
    wd.point((36, 36), fill=(146, 130, 130, 255))
    base.alpha_composite(weapon)
    draw = ImageDraw.Draw(base)
    # Left forearm reaches the lower grip, elbow remains attached to sleeve.
    draw.polygon([(27,35),(29,35),(30,37),(32,38),(34,38),(35,40),
                  (33,42),(31,41),(28,39),(27,37)], fill=INK)
    draw.polygon([(28,35),(29,36),(29,38),(31,39),(33,39),(34,40),
                  (33,41),(31,40),(28,38)], fill=SHADE)
    draw.line((28,36,29,38,32,40), fill=SKIN, width=1)
    draw.point((32,39), fill=LIGHT)
    # Right forearm bends to the upper grip instead of retaining down-sword wrist.
    draw.polygon([(35,34),(37,34),(37,36),(36,37),(36,39),
                  (34,40),(33,38),(34,36)], fill=INK)
    draw.polygon([(35,35),(36,35),(36,36),(35,37),(35,38),
                  (34,38),(34,37)], fill=SHADE)
    draw.line((36,35,35,37), fill=SKIN, width=1)
    # Two separate small fists around the same diagonal handle. Keep one dark
    # grip pixel between them so the wrists do not merge into one skin blob.
    for xy in ((34,37),(35,37),(35,38)):
        draw.point(xy, fill=SKIN)
    draw.point((35,37), fill=LIGHT)
    for xy in ((31,40),(32,40),(32,41)):
        draw.point(xy, fill=SKIN)
    draw.point((32,40), fill=LIGHT)
    # Reveal two grip pixels between separated hands and the handle end below
    # the lower fist. These are drawn LAST, so the forearm cannot hide them.
    draw.point((33,39), fill=(105,75,54,255))
    draw.point((34,38), fill=(133,102,77,255))
    draw.point((31,41), fill=(105,75,54,255))
    draw.point((30,42), fill=(157,139,135,255))
    result = base
    result.save(OUT / 'idle_sword_up.png')
    weapon.save(OUT / 'weapon_under_hands.png')
    previous.save(OUT / 'previous_v3.png')
    ref, prev, new = np.asarray(reference), np.asarray(previous), np.asarray(result)
    changed = np.any(prev != new, axis=2)
    allowed = blade_mask.copy()
    allowed[33:43, 26:39] = True
    allowed |= np.asarray(weapon)[:, :, 3] > 0
    Image.fromarray((changed * 255).astype(np.uint8)).save(OUT / 'changed_mask.png')
    protected = ~allowed
    head = np.zeros((64,64), dtype=bool); head[21:30,27:37] = True
    final_alpha = new[:,:,3]
    report = {
        'stage': 'static_pose_self_review_then_independent_review',
        'size':list(result.size), 'bbox':list(result.getbbox()),
        'changed_pixels_vs_v3':int(changed.sum()),
        'changes_outside_declared_arm_weapon_region':int((changed & protected).sum()),
        'head_pixels_identical_to_original':bool(np.array_equal(ref[head],new[head])),
        'legs_identical_to_v3':bool(np.array_equal(prev[43:],new[43:])),
        'upper_body_above_arms_identical_to_v3':bool(np.array_equal(prev[:33][~allowed[:33]],new[:33][~allowed[:33]])),
        'partial_alpha_pixels':int(((final_alpha>0)&(final_alpha<255)).sum()),
        'border_pixels':int((final_alpha[0]>0).sum()+(final_alpha[-1]>0).sum()+(final_alpha[:,0]>0).sum()+(final_alpha[:,-1]>0).sum()),
        'hands':{'upper_grip':[35,37],'lower_grip':[32,40], 'visible_handle_between':[[33,39],[34,38]], 'visible_handle_end':[[31,41],[30,42]], 'guard':[36,36]},
        'source_hashes':hashes,
        'sources_unchanged':all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in hashes.items()),
        'game_integrated':False,
        'limits':['Static pose only; no walk/attack naturalness verification.',
                  'Clothing under the previous arms is locally reconstructed.',
                  'Independent review and user approval are separate.'],
    }
    report['structural_pass'] = all((report['head_pixels_identical_to_original'],report['legs_identical_to_v3'],report['sources_unchanged'],report['changes_outside_declared_arm_weapon_region']==0,report['partial_alpha_pixels']==0,report['border_pixels']==0))
    (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
    sheet = Image.new('RGB',(768,304),(69,78,67)); sd=ImageDraw.Draw(sheet)
    for i,(name,im) in enumerate((('Original',reference),('Previous v3',previous),('Wrist + grip v4',result))):
        sd.text((i*256+10,8),name,font=font,fill='white')
        scaled=im.resize((256,256),Image.Resampling.NEAREST)
        sheet.paste(scaled,(i*256,40),scaled)
    sheet.save(OUT/'comparison_4x.png')
    # Actual default gameplay scale (3 screen pixels per logical sprite pixel).
    native = Image.new('RGB',(384,222),(69,78,67))
    nd=ImageDraw.Draw(native)
    for i,(name,im) in enumerate((('Previous v3',previous),('Current v4',result))):
        nd.text((i*192+8,4),name,font=font,fill='white')
        enlarged=im.resize((192,192),Image.Resampling.NEAREST)
        native.paste(enlarged,(i*192,28),enlarged)
    native.save(OUT/'default_scale_3x.png')
    detail = Image.new('RGB',(512,368),(69,78,67)); dd=ImageDraw.Draw(detail)
    for i,(name,im) in enumerate((('Before v3',previous),('After v4',result))):
        dd.text((i*256+8,5),name,font=font,fill='white')
        crop=im.crop((25,32,41,53)).resize((256,336),Image.Resampling.NEAREST)
        detail.paste(crop,(i*256,32),crop)
    detail.save(OUT/'grip_detail.png')
    print(json.dumps(report,ensure_ascii=False))
    if not report['structural_pass']:
        raise SystemExit('Preservation check failed')


if __name__=='__main__':
    main()
