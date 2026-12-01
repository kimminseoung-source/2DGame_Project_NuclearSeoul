"""PixelOE CPU 정지 원화 비교. 게임 자산/로더는 변경하지 않는다.

실행: C:/Users/doboh/busan_ai/pixeloe_trial/.venv/Scripts/python.exe
      tools/sprites/compare_pixeloe_idle.py
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from pixeloe.torch.pixelize import pixelize

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/characters/previews/pixeloe_trial_v1'
BG = (69, 78, 67)
CANVAS = (64, 64)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def common_palette(reference: Image.Image) -> np.ndarray:
    opaque = np.asarray(reference)
    colors = opaque[opaque[:, :, 3] == 255, :3]
    strip = Image.fromarray(colors[None, :, :])
    reduced = strip.quantize(colors=24, method=Image.Quantize.MEDIANCUT)
    indices = sorted(i for _, i in reduced.getcolors())
    palette = np.asarray(reduced.getpalette(), dtype=np.uint8).reshape(-1, 3)
    return palette[indices]


def snap_palette(im: Image.Image, palette: np.ndarray) -> Image.Image:
    data = np.asarray(im).copy()
    mask = data[:, :, 3] > 0
    rgb = data[mask, :3].astype(np.int32)
    dist = ((rgb[:, None, :] - palette[None, :, :].astype(np.int32)) ** 2).sum(2)
    data[mask, :3] = palette[dist.argmin(1)]
    return Image.fromarray(data)


def canvas(rgb: Image.Image, alpha: Image.Image) -> Image.Image:
    subject = rgb.convert('RGBA')
    subject.putalpha(alpha)
    result = Image.new('RGBA', CANVAS)
    # Reference bbox centre = 35.5; all generated variants share the same origin.
    result.alpha_composite(subject, (21, 21))
    return result


def stats(im: Image.Image) -> dict:
    data = np.asarray(im)
    mask = data[:, :, 3] > 0
    rgb = data[mask, :3]
    bbox = im.getbbox()
    return {
        'size': list(im.size), 'bbox': list(bbox),
        'height': bbox[3] - bbox[1], 'opaque_pixels': int(mask.sum()),
        'partial_alpha_pixels': int(((data[:, :, 3] > 0) & (data[:, :, 3] < 255)).sum()),
        'unique_rgb': int(len(np.unique(rgb, axis=0))),
        'dark_ratio_percent': round(float((rgb.max(1) < 70).mean() * 100), 3),
        'border_pixels': int(mask[0].sum() + mask[-1].sum() + mask[:, 0].sum() + mask[:, -1].sum()),
    }


def contact_sheet(rows: list[list[Image.Image]], scale: int) -> Image.Image:
    cell = 64 * scale
    sheet = Image.new('RGB', (4 * cell, len(rows) * cell), BG)
    for y, row in enumerate(rows):
        for x, im in enumerate(row):
            im = im.resize((cell, cell), Image.Resampling.NEAREST)
            sheet.paste(im, (x * cell, y * cell), im)
    return sheet


def main() -> None:
    torch.set_num_threads(4)
    source_path = OUT / 'source_idle.png'
    ref_path = OUT / 'reference_idle.png'
    original_ref = ROOT / 'assets/characters/previews/hero_redjacket_motion_v1/idle.png'
    original_source = ROOT / 'assets/characters/previews/hero_redjacket_v1/generated_poses.png'
    watched = [source_path, ref_path, original_ref, original_source]
    before = {str(p.relative_to(ROOT)): sha(p) for p in watched}
    reference = Image.open(ref_path).convert('RGBA')
    source = Image.open(source_path).convert('RGBA')
    crop = source.crop(source.getbbox())
    target = (round(crop.width * 37 / crop.height), 37)
    if target != (30, 37):
        raise ValueError(f'Input changed: expected target (30,37), got {target}')
    # PixelOE consumes RGB. Composite over a declared background, then restore
    # the SAME nearest binary source mask for every variant. This does not test
    # automatic background removal or silhouette improvement.
    opaque = Image.new('RGB', crop.size, BG)
    opaque.paste(crop, mask=crop.getchannel('A'))
    alpha = crop.getchannel('A').resize(target, Image.Resampling.NEAREST)
    alpha = alpha.point(lambda a: 255 if a >= 128 else 0)
    nearest = opaque.resize(target, Image.Resampling.NEAREST)
    variants = {'reference': reference, 'nearest': canvas(nearest, alpha)}
    timings = {}
    intermediate = opaque.resize((target[0] * 8, target[1] * 8), Image.Resampling.LANCZOS)
    intermediate.save(OUT / 'rgb_input_240x296.png')
    tensor = torch.from_numpy(np.asarray(intermediate).copy()).permute(2, 0, 1)[None].float() / 255
    for thickness in (1, 2):
        name = f'pixeloe_t{thickness}'
        start = time.perf_counter()
        with torch.inference_mode():
            result = pixelize(tensor, pixel_size=8, thickness=thickness,
                              mode='contrast', do_color_match=True,
                              do_quant=False, no_post_upscale=True, backend='torch')
        timings[name] = round(time.perf_counter() - start, 4)
        rgb = (result[0].permute(1, 2, 0).clamp(0, 1).numpy() * 255).round().astype(np.uint8)
        raw = Image.fromarray(rgb)
        if raw.size != target:
            raise ValueError(f'Unexpected PixelOE dimensions: {raw.size}')
        raw.save(OUT / f'{name}_raw_rgb.png')
        variants[name] = canvas(raw, alpha)
    palette = common_palette(reference)
    corrected = {name: im if name == 'reference' else snap_palette(im, palette)
                 for name, im in variants.items()}
    for name, im in variants.items():
        im.save(OUT / f'{name}_raw.png')
        corrected[name].save(OUT / f'{name}_palette24.png')
    rows = [list(variants.values()), list(corrected.values())]
    contact_sheet(rows, 1).save(OUT / 'comparison_native.png')
    tiles = contact_sheet(rows, 4)
    sheet = Image.new('RGB', (1024, 602), BG)
    sheet.paste(tiles.crop((0, 0, 1024, 256)), (0, 40))
    sheet.paste(tiles.crop((0, 256, 1024, 512)), (0, 336))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 18)
    for row_y, title in ((8, 'RAW / common source alpha'), (304, 'COMMON 24-COLOR PALETTE / reference unchanged')):
        draw.text((8, row_y), title, fill='white', font=font)
    for x, label in enumerate(('Reference', 'Nearest', 'PixelOE t1', 'PixelOE t2')):
        draw.text((x * 256 + 8, 574), label, fill='white', font=font)
    sheet.save(OUT / 'comparison_labeled.png')
    after = {str(p.relative_to(ROOT)): sha(p) for p in watched}
    report = {
        'status': 'comparison_generated_self_checks_only',
        'environment': {'pixeloe': importlib.metadata.version('pixeloe'),
                        'torch': torch.__version__, 'backend': 'torch CPU',
                        'python': __import__('sys').executable},
        'settings': {'target_subject': target, 'canvas': CANVAS, 'origin': [21, 21],
                     'bottom_exclusive': 58, 'pixel_size': 8, 'thickness': [1, 2],
                     'background_rgb': BG, 'do_quant': False, 'threads': 4,
                     'shared_binary_alpha': True, 'head_replacement': False,
                     'reference_palette24_rgb': palette.tolist()},
        'timings_seconds': timings,
        'raw_stats': {k: stats(v) for k, v in variants.items()},
        'palette_stats': {k: stats(v) for k, v in corrected.items()},
        'source_hashes_before': before, 'source_hashes_after': after,
        'sources_unchanged': before == after,
        'limits': ['Shared alpha is restored externally; silhouette is not a PixelOE result.',
                   'Reference is an existing edited sprite, not a matched resampling baseline.',
                   'Nearest and PixelOE input sampling differ; this compares complete workflows.',
                   'No shared head replacement; identity is not guaranteed.',
                   'No animation/game integration or independent Claude verification.'],
    }
    report['structural_checks_pass'] = before == after and all(
        s['partial_alpha_pixels'] == 0 and s['border_pixels'] == 0
        and s['height'] == 37 for s in report['raw_stats'].values())
    (OUT / 'validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'structural_checks_pass': report['structural_checks_pass'],
                      'timings_seconds': timings,
                      'raw_stats': report['raw_stats']}, ensure_ascii=False))
    if not report['structural_checks_pass']:
        raise SystemExit('Structural check failed')


if __name__ == '__main__':
    main()
