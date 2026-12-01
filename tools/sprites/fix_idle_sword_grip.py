"""v2의 손잡이 연결만 국소 수정. 재생성/원본 편집 없음."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
PRE = ROOT / 'assets/characters/previews/hero_sword_up_v2/idle_sword_up.png'
REF = ROOT / 'assets/characters/previews/hero_redjacket_motion_v1/idle.png'
OUT = ROOT / 'assets/characters/previews/hero_sword_up_v3'


def main():
    OUT.mkdir(exist_ok=True)
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in (PRE, REF)}
    ref = Image.open(REF).convert('RGBA')
    previous = Image.open(PRE).convert('RGBA')
    im = previous.copy()
    # Restore pixels that were incorrectly extended from the palm in v2.
    for xy in ((33, 42), (34, 42), (34, 40)):
        im.putpixel(xy, ref.getpixel(xy))
    # A continuous diagonal grip, its short guard and visible pommel. The
    # original skin pixels above the grip act as fingers, not the blade edge.
    changes = {
        (31, 43): (18, 15, 16, 255),       # small pommel
        (32, 42): (68, 47, 35, 255),       # grip below the lower hand
        (32, 41): ref.getpixel((31, 41)),  # lower palm closes around the grip
        (35, 39): ref.getpixel((34, 39)),  # upper finger covers steel at root
        (35, 38): (68, 47, 35, 255),       # exposed grip just above the hand
        (35, 37): (24, 20, 21, 255),       # short guard, perpendicular to blade
    }
    for xy, rgba in changes.items():
        im.putpixel(xy, rgba)
    im.save(OUT / 'idle_sword_up.png')
    # Match the source with exact pixels outside this declared local patch.
    before, after = np.asarray(previous), np.asarray(im)
    changed = np.any(before != after, axis=2)
    patch = np.zeros((64, 64), dtype=bool)
    patch[37:44, 31:36] = True
    preview = Image.new('RGB', (768, 300), (69, 78, 67))
    draw = ImageDraw.Draw(preview)
    for i, (label, frame) in enumerate((('ORIGINAL', ref), ('BEFORE: GRIP ISSUE', previous), ('AFTER: GRIP FIX', im))):
        draw.text((i * 256 + 8, 8), label, fill='white')
        enlarged = frame.resize((256, 256), Image.Resampling.NEAREST)
        preview.paste(enlarged, (i * 256, 28), enlarged)
    preview.save(OUT / 'comparison_4x.png')
    detail = Image.new('RGB', (384, 240), (69, 78, 67))
    for x, frame in ((0, previous), (192, im)):
        crop = frame.crop((27, 34, 39, 48)).resize((192, 224), Image.Resampling.NEAREST)
        detail.paste(crop, (x, 16), crop)
    detail_draw = ImageDraw.Draw(detail)
    detail_draw.text((8, 0), 'BEFORE', fill='white')
    detail_draw.text((200, 0), 'AFTER', fill='white')
    detail.save(OUT / 'grip_detail.png')
    report = {
        'size': list(im.size), 'modified_pixels_vs_v2': int(changed.sum()),
        'changes_outside_hand_grip_patch': int((changed & ~patch).sum()),
        'head_identical_to_original': bool(np.array_equal(np.asarray(ref)[21:30, 27:37], after[21:30, 27:37])),
        'legs_identical_to_v2': bool(np.array_equal(before[44:], after[44:])),
        'partial_alpha_pixels': int(((after[:, :, 3] > 0) & (after[:, :, 3] < 255)).sum()),
        'source_hashes': hashes,
        'sources_unchanged': all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in hashes.items()),
        'limits': ['Local finger/grip patch is hand authored; visual grasp correctness requires review.',
                   'V2 repairs under the removed original blade are inherited.',
                   'No game integration or independent review.'],
    }
    (OUT / 'validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))
    if report['changes_outside_hand_grip_patch'] or not report['sources_unchanged']:
        raise SystemExit('Preservation check failed')


if __name__ == '__main__':
    main()
