"""Normalize generated key poses; preserve v3 head/lower body. Preview only."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
import json, hashlib

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/characters/previews/hero_original_rifle_shoulder_v4'
BASE = ROOT / 'assets/characters/previews/hero_original_rifle_redraw_v3/idle_candidate.png'
base = Image.open(BASE).convert('RGBA')
raw = Image.open(OUT / 'raw_pose_study.png').convert('RGBA')
frames = [base]
boxes = []
for i in (1, 2):
    cell = raw.crop((raw.width*i//3, 0, raw.width*(i+1)//3, raw.height))
    a = np.array(cell)
    a[a[:,:,3] < 128] = 0
    a[a[:,:,3] >= 128, 3] = 255
    cell = Image.fromarray(a)
    box = cell.getbbox()
    boxes.append(box)
    # One shared crop and scale for every pose; never normalize each body separately.
    sprite = cell.crop((176,60,636,687))
    sprite = sprite.resize((27,37), Image.Resampling.NEAREST)
    frame = Image.new('RGBA', (64,64))
    frame.paste(sprite, (21,21))
    frame.paste(base.crop((0,0,64,28)), (0,0))
    frame.paste(base.crop((0,42,64,64)), (0,42))
    frames.append(frame)
names = ['idle','raise','aim']
for name, frame in zip(names,frames):
    frame.save(OUT / f'{name}.png')
board = Image.new('RGB',(960,420),(66,75,64))
d = ImageDraw.Draw(board)
for i,(name,frame) in enumerate(zip(names,frames)):
    d.text((i*320+16,12),name.upper(),fill=(230,224,210))
    z=frame.resize((384,384),Image.Resampling.NEAREST)
    board.paste(z,(i*320-32,30),z)
board.save(OUT/'poses_6x.png')
gif=[]
for idx in [0,1,2,1,0]:
    bg=Image.new('RGB',(384,384),(66,75,64))
    z=frames[idx].resize((384,384),Image.Resampling.NEAREST)
    bg.paste(z,(0,0),z)
    gif.append(bg)
gif[0].save(OUT/'shoulder_keypose_preview.gif',save_all=True,append_images=gif[1:],duration=[650,150,800,150,650],loop=0,disposal=2)
report={'status':'KEYPOSE_PREVIEW_NOT_FINAL_ANIMATION','source_sha256':hashlib.sha256((OUT/'raw_pose_study.png').read_bytes()).hexdigest(),'source_boxes':boxes,'canvas':[64,64],'frames':{},'limits':['3 key poses only; intermediate motion not smoothness-approved','Common crop/scale; AI may still vary rifle clusters','No firing, walking or game integration','Head unchanged: no cheek lean yet']}
for name,frame in zip(names,frames):
    a=np.array(frame);b=np.array(base)
    report['frames'][name]={'head_equal':bool(np.array_equal(a[:28],b[:28])),'lower_equal':bool(np.array_equal(a[42:],b[42:])),'alpha':np.unique(a[:,:,3]).tolist(),'bbox':frame.getbbox()}
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
