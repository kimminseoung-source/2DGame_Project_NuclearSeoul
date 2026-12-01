"""Read local CC0 animation library in an empty Blender process. No source save."""
from pathlib import Path
import bpy,json,hashlib
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/characters/previews/hero_rifle_rigguide_v1'
OUT.mkdir(exist_ok=True)
SRC=ROOT/'assets/source3d/quaternius_animation_library/Unreal-Godot/UAL1_Standard.glb'
before=hashlib.sha256(SRC.read_bytes()).hexdigest()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
rigs=[o for o in bpy.data.objects if o.type=='ARMATURE']
report={'source':str(SRC.relative_to(ROOT)),'sha256':before,'blender':bpy.app.version_string,
    'actions':[{'name':a.name,'range':list(a.frame_range),'slots':[s.identifier for s in a.slots]} for a in bpy.data.actions],
    'rigs':[{'name':o.name,'bones':[b.name for b in o.data.bones]} for o in rigs]}
assert before==hashlib.sha256(SRC.read_bytes()).hexdigest()
(OUT/'library_inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('WALK_INVENTORY',json.dumps({'actions':[a['name'] for a in report['actions'] if 'walk' in a['name'].lower()],
    'rigs':[r['name'] for r in report['rigs']],'source_unchanged':True}))
