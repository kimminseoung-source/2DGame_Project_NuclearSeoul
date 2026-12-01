"""검사용 비교만 생성. 원화/게임용 스프라이트는 수정하지 않는다."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageDraw

folder = Path(__file__).resolve().parent
root = folder.parents[3]
source = root / 'assets/characters/previews/hero_redjacket_motion_v1/idle.png'
draft = folder / 'generated_draft.png'
original = Image.open(source).convert('RGBA')
generated = Image.open(draft).convert('RGBA')
alpha = generated.getchannel('A')
mask = alpha.point(lambda value: 255 if value >= 128 else 0)
bbox = mask.getbbox()
# 정규화는 비교판에만 적용. 원본 위치/픽셀 보존을 뜻하지 않는다.
crop = generated.crop(bbox)
height = 37
width = round(crop.width * height / crop.height)
normalized = crop.resize((width, height), Image.Resampling.NEAREST)
tile = Image.new('RGBA', (64, 64))
tile.alpha_composite(normalized, (21, 58-height))
board = Image.new('RGB', (680, 520), '#262d35')
draw = ImageDraw.Draw(board)
draw.text((16, 10), 'LEFT: original   RIGHT: generated draft (diagnostic scaling only)', fill='white')
draw.text((16, 32), 'NOT an approved 64x64 asset. Face / legs / alpha differ.', fill='#ffb070')
for index, im in enumerate((original, tile)):
    x = 44 + index * 320
    board.paste(im, (x, 70), im)
    large = im.resize((256, 256), Image.Resampling.NEAREST)
    board.paste(large, (x, 164), large)
draw.text((16, 440), 'TOP: 1x diagnostic   BOTTOM: 4x. No game integration.', fill='white')
draw.text((16, 464), '37px height normalization is NOT pixel identity verification.', fill='white')
board.save(folder / 'comparison_diagnostic.png')
# 손/개머리판/총열 연결을 원 생성본에서 잘라 확인한다.
detail = generated.crop((int(generated.width*.35), int(generated.height*.40), int(generated.width*.79), int(generated.height*.59)))
bg = Image.new('RGB', detail.size, '#525c66')
bg.paste(detail, (0, 0), detail)
bg.save(folder / 'grip_detail.png')
report = {
    'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'source_size': list(original.size), 'source_bbox': original.getbbox(),
    'draft_sha256': hashlib.sha256(draft.read_bytes()).hexdigest(),
    'draft_size': list(generated.size), 'draft_mode': generated.mode,
    'draft_alpha_bbox': generated.getbbox(), 'draft_alpha128_bbox': bbox,
    'draft_semitransparent_pixels': sum(0 < v < 255 for v in alpha.get_flattened_data()),
    'border_alpha_pixels': sum(alpha.getpixel((x, y)) > 0 for x,y in
        [(x,0) for x in range(generated.width)] + [(x,generated.height-1) for x in range(generated.width)] +
        [(0,y) for y in range(1,generated.height-1)] + [(generated.width-1,y) for y in range(1,generated.height-1)]),
    'production_64x64': False, 'head_pixels_preserved': False,
    'leg_pixels_preserved': False, 'feet_position_preserved': False,
    'comparison_only': '37px normalization is diagnostic, not a deliverable sprite',
    'self_review': 'FAIL: exact canvas, alpha and identity constraints unmet',
    'claude_review': 'pending', 'user_approval': 'pending', 'game_integration': False,
}
(folder/'validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False))
