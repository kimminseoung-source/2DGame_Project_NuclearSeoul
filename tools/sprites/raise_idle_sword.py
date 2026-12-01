"""기존64px 칼 정지에서 검만 분리/회전. 캐릭터 재생성 없음."""
from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/characters/previews/hero_redjacket_motion_v1/idle.png'
OUT = ROOT / 'assets/characters/previews/hero_sword_up_v2'


def main():
    OUT.mkdir(exist_ok=True)
    before = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    src = Image.open(SOURCE).convert('RGBA')
    original = np.asarray(src).copy()
    # Isolate the diagonal blade and its outline, leaving both hands untouched.
    rows = {42: (33, 34), 43: (35, 37), 44: (36, 39),
            45: (38, 41), 46: (40, 43), 47: (43, 46), 48: (46, 49)}
    old_mask = np.zeros((64, 64), dtype=bool)
    for y, (left, right) in rows.items():
        old_mask[y, left:right + 1] = original[y, left:right + 1, 3] > 0
    blade_data = np.zeros_like(original)
    blade_data[old_mask] = original[old_mask]
    blade = Image.fromarray(blade_data)
    base = original.copy()
    base[old_mask] = (0, 0, 0, 0)
    # The old blade overlaps the right thigh. No original hidden pixels exist.
    # Restore only that covered region with the nearest visible trouser colors.
    repairs = {
        (33, 42): (33, 41), (34, 42): (34, 41),
        (35, 43): (35, 42), (36, 43): (36, 42), (37, 43): (37, 42),
        (36, 44): (36, 45), (37, 44): (37, 45), (38, 44): (38, 42),
        (39, 44): (40, 44),
        (38, 45): (38, 46), (39, 45): (39, 47), (40, 45): (40, 47),
        (40, 46): (40, 47),
    }
    for (x, y), (sx, sy) in repairs.items():
        base[y, x] = original[sy, sx]
    rotated = blade.rotate(62, resample=Image.Resampling.NEAREST,
                           center=(32.5, 41.5), expand=False)
    out = Image.fromarray(base)
    out.alpha_composite(rotated)
    result = np.asarray(out)
    new_mask = np.asarray(rotated)[:, :, 3] > 0
    allowed = old_mask | new_mask
    changed = np.any(original != result, axis=2)
    outside = int((changed & ~allowed).sum())
    # The blade now occupies some upper-right empty space; compare original
    # character pixels outside the edit mask rather than the full upper rows.
    character_mask = (original[:, :, 3] > 0) & ~old_mask
    overwritten_character = changed & character_mask & new_mask
    protected = character_mask & ~new_mask
    out.save(OUT / 'idle_sword_up.png')
    src.save(OUT / 'reference.png')
    blade.save(OUT / 'sword_original_layer.png')
    rotated.save(OUT / 'sword_raised_layer.png')
    Image.fromarray((old_mask * 255).astype(np.uint8)).save(OUT / 'removed_sword_mask.png')
    preview = Image.new('RGB', (512, 288), (69, 78, 67))
    draw = ImageDraw.Draw(preview)
    draw.text((12, 8), 'ORIGINAL', fill='white')
    draw.text((268, 8), 'SWORD ONLY', fill='white')
    for x, im in ((0, src), (256, out)):
        large = im.resize((256, 256), Image.Resampling.NEAREST)
        preview.paste(large, (x, 28), large)
    preview.save(OUT / 'comparison_4x.png')
    report = {
        'method': 'existing sword pixels isolated and rotated, no regeneration',
        'source_sha256': before,
        'source_unchanged': hashlib.sha256(SOURCE.read_bytes()).hexdigest() == before,
        'size': list(out.size), 'bbox': list(out.getbbox()),
        'pivot': [32.5, 41.5], 'counterclockwise_degrees': 62,
        'removed_sword_pixels': int(old_mask.sum()),
        'raised_sword_pixels': int(new_mask.sum()),
        'changed_pixels': int(changed.sum()),
        'changes_outside_sword_masks': outside,
        'existing_character_pixels_overwritten_by_raised_blade': int(overwritten_character.sum()),
        'preserved_existing_character_pixels': bool(np.array_equal(original[protected], result[protected])),
        'head_region_identical': bool(np.array_equal(original[21:30, 27:37], result[21:30, 27:37])),
        'arm_hand_region_identical': bool(np.array_equal(original[30:42, 25:38], result[30:42, 25:38])),
        'partial_alpha_pixels': int(((result[:, :, 3] > 0) & (result[:, :, 3] < 255)).sum()),
        'restored_under_blade_pixels': len(repairs),
        'note': 'Covered trouser/grip area restored from adjacent existing colors; hidden original pixels are unknown.',
        'game_integrated': False, 'independent_review_done': False,
    }
    (OUT / 'validation.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))
    if outside or not report['source_unchanged'] or not report['head_region_identical']:
        raise SystemExit('Pixel preservation check failed')


if __name__ == '__main__':
    main()
