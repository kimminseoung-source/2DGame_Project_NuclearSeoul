"""Organize image_gen artwork only; no pose synthesis or pixel cleanup."""
from pathlib import Path
from PIL import Image, ImageDraw
import json, shutil, hashlib

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'raw'
GEN = Path('C:/Users/doboh/.codex/generated_images/01a21a9f-d234-7532-a7eb-be9e6aaf49bc')
SOURCES = [
 ('exec-b858781d-c54c-4e35-b4dc-b6fadf1ebf3c.png', [2,5,8,11]),
 ('exec-b892340b-56a7-4184-9e5c-b50f423f01c4.png', [1,3,4,6]),
 ('exec-6760025c-9401-4587-8cce-889fbfe62533.png', [7,9,10,12]),
]
for d in ['fullframe','keyframe']:
 (OUT/d).mkdir(parents=True, exist_ok=True)
baseline = Image.open(ROOT/'work/pistol-standard.png').convert('RGBA')
canvas = baseline.size
foot = baseline.getbbox()[3]
scale = 360 / 446
records = {}
for name, indices in SOURCES:
 sheet = Image.open(GEN/name).convert('RGBA')
 assert sheet.size == (2172,724)
 for cell, index in enumerate(indices):
  im = sheet.crop((cell*543,0,(cell+1)*543,724))
  # Remove only nearly invisible generated alpha noise; preserve subject artwork.
  im.putalpha(im.getchannel('A').point(lambda a: 0 if a <= 16 else a))
  source_box = im.getbbox()
  assert source_box and 0 < source_box[0] < source_box[2] < 543
  im = im.resize((round(543*scale),round(724*scale)), Image.Resampling.LANCZOS)
  box = im.getbbox()
  # Shared horizontal cell registration; integer Y translation to fixed ground.
  offset = ((canvas[0]-im.width)//2, foot-box[3])
  frame = Image.new('RGBA', canvas)
  frame.alpha_composite(im, offset)
  path = OUT/'fullframe'/f'hero-walk_{index:02}.png'
  frame.save(path)
  if index in [2,5,8,11]: shutil.copyfile(path, OUT/'keyframe'/path.name)
  records[str(index)] = {'source':name,'cell':cell,'sourceBBox':source_box,'offset':offset,'outputBBox':frame.getbbox()}
baseline.save(OUT/'fullframe/hero-walk_00.png')
shutil.copyfile(OUT/'fullframe/hero-walk_00.png', OUT/'fullframe/hero-walk_13.png')
frames = [Image.open(OUT/'fullframe'/f'hero-walk_{i:02}.png').convert('RGBA') for i in range(14)]
sprites = Image.new('RGBA',(canvas[0]*7,canvas[1]*2))
contact = Image.new('RGB',(canvas[0]*7,canvas[1]*2+64),'white')
draw = ImageDraw.Draw(contact)
for i,im in enumerate(frames):
 x,y = (i%7)*canvas[0],(i//7)*canvas[1]
 sprites.alpha_composite(im,(x,y))
 contact.paste(im,(x,y+32),im)
 draw.text((x+10,y+10),f'{i:02}',fill='black')
sprites.save(OUT/'spritesheet.png')
contact.save(OUT/'contact-sheet.png')
# Inspection-only image outside delivery directory.
contact.resize((1890,680)).save(ROOT/'work/contact-review.png')
manifest = {
 'source':'assets/characters/previews/hero_redjacket_motion_v1/idle.png',
 'standardizedSource':'../work/baseline-standard.png',
 'baseline':'../work/pistol-standard.png',
 'baselineAdaptation':'image_gen sword-to-two-handed-low-pistol edit; 00/13 preserve adapted standardized baseline, not original sword pixels',
 'frameCount':14,'keyframeIndices':[2,5,8,11],'anchorIndices':[0,2,5,8,11,13],
 'segmentInsertions':[1,2,2,2,1],'previewBackground':'#FFFFFF',
 'canvas':list(canvas),'footBaseline':foot,'durationMs':75,'coordinateSpace':'screen-space',
 'activeLimb':'camera-near arm, visible near shoulder to screen-right grip',
 'activeShoulder':'camera-near shoulder at screen-left of grip',
 'anchorLimb':'camera-far arm supports grip from original far shoulder',
 'activeWeapon':'one compact dark pistol','weaponHand':'near hand owns grip; far hand supports',
 'emptyHand':None,'carriedProp':None,'passiveAccessory':None,'detachedProp':None,
 'sharedGeneratedScale':scale,'horizontalRegistration':'fixed cell-center translation, no per-frame fit',
 'verticalRegistration':'translation only to fixed bottom baseline',
 'alphaCleanup':'alpha <=16 removed before standardizing pistol baseline and packing strips',
 'frameOrder':[f'fullframe/hero-walk_{i:02}.png' for i in range(14)],
 'imageGenCalls':5,'rejectedBatches':1,'records':records,
 'visualStatus':'pending review','gameIntegrated':False,
}
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'canvas':canvas,'foot':foot,'scale':scale,'heights':[im.getbbox()[3]-im.getbbox()[1] for im in frames],'count':len(frames)}))
