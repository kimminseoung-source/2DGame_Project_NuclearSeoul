"""원화 4열×3행을 전신 단위로 등록한다. Pillow/NumPy 외 설치 없음.

기본 실행: python tools/sprites/build_rifle_B_4dir_v1.py
생성물을 다시 만들 때만 --overwrite. src/ 및 raw/는 쓰지 않는다.
alpha 하단을 발바닥으로 보는 잠정 등록이다. 아래로 향한 총이나 그림자가
발보다 낮으면 원화를 고친 뒤 다시 만들어야 한다. 보행/견착 시각판정 별도.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

PROJECT = Path(__file__).resolve().parents[2]
BASE = PROJECT / 'assets/characters/previews/hero_rifle_B_4dir_v1'
SOURCE_DIRECTIONS = ('E', 'N', 'S', 'W')
ORDER = ('N', 'E', 'S', 'W')
NAMES = ('idle', 'aim', 'recoil', 'recover') + tuple(f'walk_{i:02}' for i in range(8))
SIZE, HEIGHT, FLOOR = 64, 37, 58


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def binary_alpha(im, threshold):
    a = np.array(im.convert('RGBA'))
    visible = a[:, :, 3] >= threshold
    a[~visible] = 0
    a[visible, 3] = 255
    return Image.fromarray(a)


def bbox_edges(box, width, height):
    return bool(box and (box[0] <= 0 or box[1] <= 0 or box[2] >= width or box[3] >= height))


def pelvis_anchor(scaled, box):
    """Opaque left/right midpoint median in floor-minus17..13 band; a proxy only."""
    mask = np.array(scaled)[:, :, 3] > 0
    y0, y1 = max(0, box[3] - 17), max(0, box[3] - 13)
    samples = []
    for y in range(y0, y1):
        xs = np.flatnonzero(mask[y])
        if xs.size:
            samples.append({'y': y, 'left': int(xs[0]), 'right_exclusive': int(xs[-1]) + 1,
                            'midpoint': float((xs[0] + xs[-1] + 1) / 2)})
    if not samples:
        raise ValueError('Pelvis proxy band is empty; manual source review required')
    center = float(np.median([s['midpoint'] for s in samples]))
    return center, [y0, y1], samples


def normalize_sheet(path, threshold):
    raw = Image.open(path).convert('RGBA')
    # Integer partition covers every source pixel even for non-divisible sizes.
    xs = [round(i * raw.width / 4) for i in range(5)]
    ys = [round(i * raw.height / 3) for i in range(4)]
    cells, bounds = [], []
    for i in range(12):
        col, row = i % 4, i // 4
        box = (xs[col], ys[row], xs[col + 1], ys[row + 1])
        bounds.append(box)
        cells.append(binary_alpha(raw.crop(box), threshold))
    reference = cells[0].getbbox()
    if not reference:
        raise ValueError(f'{path}: idle cell is empty; cannot establish shared scale')
    # One scale for ALL 12 poses. No separate arm, head, leg or pose scaling.
    factor = HEIGHT / (reference[3] - reference[1])
    frames, records = [], []
    for name, cell, source_bounds in zip(NAMES, cells, bounds):
        bb = cell.getbbox()
        if not bb:
            raise ValueError(f'{path}: {name} cell is empty')
        target_size = (max(1, round(cell.width * factor)), max(1, round(cell.height * factor)))
        scaled = cell.resize(target_size, Image.Resampling.NEAREST)
        sb = scaled.getbbox()
        if not sb:
            raise ValueError(f'{path}: {name} disappeared after downsampling')
        # Whole-cell translation only; the rifle cannot pull the horizontal center.
        pelvis_x, pelvis_band, pelvis_rows = pelvis_anchor(scaled, sb)
        dx = round(32 - pelvis_x)
        dy = FLOOR - sb[3]
        registered = (sb[0] + dx, sb[1] + dy, sb[2] + dx, sb[3] + dy)
        clipped = registered[0] < 0 or registered[1] < 0 or registered[2] > SIZE or registered[3] > SIZE
        if clipped:
            raise ValueError(f'{path}: {name} would clip at {registered}; fix source or canvas specification')
        out = Image.new('RGBA', (SIZE, SIZE))
        out.paste(scaled, (dx, dy))
        frames.append(out)
        records.append({
            'frame': name, 'source_cell_bounds_xyxy': source_bounds,
            'source_cell_size': list(cell.size), 'source_alpha_bbox_xyxy': bb,
            'source_foreground_touches_cell_edge': bbox_edges(bb, *cell.size),
            'scale_shared': factor, 'scaled_whole_cell_size': target_size,
            'translation_xy': [dx, dy], 'scaled_alpha_bbox_xyxy': sb,
            'pelvis_proxy_band_scaled_y': pelvis_band, 'pelvis_proxy_rows_scaled': pelvis_rows,
            'pelvis_proxy_center_scaled_x': pelvis_x, 'pelvis_proxy_output_x': pelvis_x + dx,
            'output_alpha_bbox_xyxy': out.getbbox(), 'output_size': list(out.size),
            'output_alpha_values': np.unique(np.array(out)[:, :, 3]).tolist(),
            'floor_exclusive': registered[3], 'output_clipped': clipped,
            'output_touches_canvas_edge': bbox_edges(out.getbbox(), SIZE, SIZE),
        })
    return frames, {
        'source_path': str(path.resolve()), 'source_sha256': digest(path),
        'source_size': list(raw.size), 'source_alpha_extrema': raw.getchannel('A').getextrema(),
        'grid': [4, 3], 'grid_x_boundaries': xs, 'grid_y_boundaries': ys,
        'reference': {'frame': 'idle', 'source_bbox': reference, 'target_alpha_height': HEIGHT},
        'source_kind': 'independently generated direction; no mirror',
        'scale_shared_all_12': factor, 'frames': records,
    }


def make_sheet(frames):
    out = Image.new('RGBA', (SIZE * 4, SIZE * 3))
    for i, frame in enumerate(frames):
        out.paste(frame, ((i % 4) * SIZE, (i // 4) * SIZE))
    return out


def gif_frame(frame):
    # Shared fixed GIF palette prevents per-frame flicker. Gray preview backdrop.
    bg = Image.new('RGB', frame.size, (44, 48, 56))
    bg.paste(frame, mask=frame.getchannel('A'))
    return bg.resize((256, 256), Image.Resampling.NEAREST)


def save_gif(frames, indices, target, durations):
    rgb = [gif_frame(frames[i]) for i in indices]
    save_rgb_gif(rgb, target, durations)


def save_rgb_gif(rgb, target, durations):
    width, height = rgb[0].size
    strip = Image.new('RGB', (width * len(rgb), height))
    for i, item in enumerate(rgb):
        strip.paste(item, (width * i, 0))
    palette = strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    indexed = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in rgb]
    indexed[0].save(target, save_all=True, append_images=indexed[1:], duration=durations,
                    loop=0, disposal=2, optimize=False)


def comparison_gif(results, indices, path, durations):
    sequence = []
    for index in indices:
        image = Image.new('RGB', (512, 512), (44, 48, 56))
        draw = ImageDraw.Draw(image)
        for i, direction in enumerate(ORDER):
            x, y = (i % 2) * 256, (i // 2) * 256
            if direction in results:
                image.paste(gif_frame(results[direction][index]), (x, y))
            draw.text((x + 8, y + 8), direction if direction in results else direction + ' MISSING', fill='white')
        sequence.append(image)
    save_rgb_gif(sequence, path, durations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-dir', type=Path, default=BASE / 'raw')
    parser.add_argument('--output-dir', type=Path, default=BASE / 'normalized')
    parser.add_argument('--alpha-threshold', type=int, default=128)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    if not 1 <= args.alpha_threshold <= 255:
        parser.error('--alpha-threshold must be 1..255')
    raw_dir, output = args.raw_dir.resolve(), args.output_dir.resolve()
    if output == raw_dir or raw_dir in output.parents or output in raw_dir.parents:
        parser.error('raw and output trees must be separate siblings')
    sources = {d: raw_dir / f'{d}.png' for d in SOURCE_DIRECTIONS if (raw_dir / f'{d}.png').is_file()}
    if not sources:
        print(json.dumps({'status': 'NO_RAW_SHEETS', 'raw_dir': str(raw_dir), 'written': []}))
        return
    # Validate everything before creating output. Never accept a clipped sprite.
    results, metadata = {}, {}
    hashes_before = {d: digest(path) for d, path in sources.items()}
    for direction, path in sources.items():
        frames, record = normalize_sheet(path, args.alpha_threshold)
        results[direction], metadata[direction] = frames, record
    targets = [output / name for name in ('metadata.json', 'idle_4dir_4x.png', 'walk_4dir.gif', 'shot_4dir.gif')]
    for direction in results:
        targets += [output / direction / f'{name}.png' for name in NAMES]
        targets += [output / direction / filename for filename in ('sheet.png', 'sheet_4x.png', 'aimfire.gif', 'walk.gif')]
    collisions = [str(path) for path in targets if path.exists()]
    if collisions and not args.overwrite:
        raise FileExistsError('Existing outputs; inspect first, then use --overwrite: ' + ', '.join(collisions[:3]))
    for direction, frames in results.items():
        dest = output / direction
        dest.mkdir(parents=True, exist_ok=True)
        for name, frame in zip(NAMES, frames):
            frame.save(dest / f'{name}.png')
        sheet = make_sheet(frames)
        sheet.save(dest / 'sheet.png')
        sheet.resize((sheet.width * 4, sheet.height * 4), Image.Resampling.NEAREST).save(dest / 'sheet_4x.png')
        save_gif(frames, (1, 2, 3, 1), dest / 'aimfire.gif', [320, 100, 160, 320])
        save_gif(frames, tuple(range(4, 12)), dest / 'walk.gif', [100] * 8)
    comparison_gif(results, tuple(range(4, 12)), output / 'walk_4dir.gif', [100] * 8)
    comparison_gif(results, (1, 2, 3, 1), output / 'shot_4dir.gif', [320, 100, 160, 320])
    comparison = Image.new('RGB', (4 * 280, 292), (44, 48, 56))
    draw = ImageDraw.Draw(comparison)
    for i, direction in enumerate(ORDER):
        x, y = (i % 4) * 280 + 12, (i // 4) * 292 + 10
        draw.text((x, y), direction if direction in results else direction + ' MISSING', fill='white')
        if direction in results:
            im = results[direction][0].resize((256, 256), Image.Resampling.NEAREST)
            comparison.paste(im, (x, y + 20), im)
    comparison.save(output / 'idle_4dir_4x.png')
    hashes_after = {d: digest(path) for d, path in sources.items()}
    report = {
        'status': 'ART_PREVIEW_ONLY_UNAPPROVED', 'canvas': [SIZE, SIZE],
        'native_reference_height': HEIGHT, 'floor_exclusive': FLOOR,
        'alpha_threshold': args.alpha_threshold, 'frame_order': NAMES,
        'existing_source_directions': list(sources), 'output_directions': list(results),
        'missing_source_directions': [d for d in SOURCE_DIRECTIONS if d not in sources],
        'input_sha256_before': hashes_before, 'input_sha256_after': hashes_after,
        'input_sha_preserved': hashes_before == hashes_after, 'directions': metadata,
        'registration': 'Per-sheet idle alpha-height defines ONE isotropic scale for all12 whole cells. Per-frame opaque pelvis-band midpoint / alpha-bottom translation only.',
        'handedness_target': 'Own RIGHT shoulder, RIGHT trigger hand, LEFT support hand in all4 independent directions. S screen-left=own-right; N screen-right=own-right. Visual verification required.',
        'limits': [
            '37px is idle foreground height proxy; anatomical body height is not segmented or independently certified.',
            'Alpha bottom assumes feet are lowest visible pixels; weapon tips/shadows below feet invalidate this proxy.',
            'Pelvis-band midpoint is an opaque silhouette proxy, not anatomical segmentation. Its per-frame registration may conceal source root motion; not proof of planted feet.',
            'Separate sheets use their own idle reference; cross-direction proportions need visual comparison.',
            'Actual alternating feet, contact phases, aim direction, head identity, hands, recoil and loop seam require visual review.',
            'All directions are independent raw sheets, with NO horizontal reflection; right-shoulder consistency still requires visual review.',
            'GIF timing is preview-only. No src edits, game integration or gameplay/fire-rate changes.',
        ],
        'output_sha256': {str(p.relative_to(output)): digest(p) for p in targets if p.exists() and p.name != 'metadata.json'},
    }
    (output / 'metadata.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': report['status'], 'directions': list(results), 'output': str(output), 'input_sha_preserved': report['input_sha_preserved']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
