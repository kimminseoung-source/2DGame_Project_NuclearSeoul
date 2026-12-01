"""Export evaluated world-space joints from local CC0 Walk_Loop, source read only."""
from pathlib import Path
import bpy,json,hashlib
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/characters/previews/hero_rifle_rigguide_v1'
SRC=ROOT/'assets/source3d/quaternius_animation_library/Unreal-Godot/UAL1_Standard.glb'
before=hashlib.sha256(SRC.read_bytes()).hexdigest()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
rig.animation_data.use_nla=False
rig.animation_data.action=bpy.data.actions['Walk_Loop']
rig.animation_data.action_slot=rig.animation_data.action.slots[0]
names=['pelvis','spine_01','spine_03','neck_01','Head','clavicle_l','upperarm_l','lowerarm_l','hand_l',
       'clavicle_r','upperarm_r','lowerarm_r','hand_r','thigh_l','calf_l','foot_l','ball_l','ball_leaf_l',
       'thigh_r','calf_r','foot_r','ball_r','ball_leaf_r']
records=[]
for frame in range(32):
    bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
    evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bones={n:[round(v,7) for v in evaluated.matrix_world@evaluated.pose.bones[n].head] for n in names}
    bones['head_top']=[round(v,7) for v in evaluated.matrix_world@evaluated.pose.bones['Head'].tail]
    records.append({'frame':frame,'joints_world':bones})
r=records[0]['joints_world']
fwd=(Vector(r['ball_l'])-Vector(r['foot_l'])+Vector(r['ball_r'])-Vector(r['foot_r']))*.5
fwd.z=0;fwd.normalize()
left=Vector(r['thigh_l'])-Vector(r['thigh_r']);left.z=0;left.normalize()
for item in records:
    j=item['joints_world'];pelvis=Vector(j['pelvis'])
    item['foot_forward']={s:round((Vector(j['ball_'+s])-pelvis).dot(fwd),7) for s in ['l','r']}
report={'source':str(SRC.relative_to(ROOT)),'license':'Quaternius CC0 1.0; local License.txt',
    'source_sha256':before,'action':'Walk_Loop','action_frame_range':list(rig.animation_data.action.frame_range),
    'sampled_frames':list(range(32)),'end_frame_32_omitted_for_loop':True,
    'forward_axis':list(fwd),'left_axis':list(left),'records':records,'evaluated_bones':True}
assert before==hashlib.sha256(SRC.read_bytes()).hexdigest()
OUT.mkdir(exist_ok=True);(OUT/'rig_walk_joints.json').write_text(json.dumps(report,indent=2),encoding='utf8')
model=ROOT/'assets/source3d/scenes/hero_rifle_guidance_v1/cc0_walk_reference.blend';model.parent.mkdir(parents=True,exist_ok=True)
bpy.context.scene.frame_set(0);bpy.ops.wm.save_as_mainfile(filepath=str(model))
print('CC0_WALK_SAMPLES',json.dumps([{'f':r['frame'],'forward':r['foot_forward']} for r in records[::4]]))
