"""Non-destructive MPFB rifle pose guide. Run Blender on hero_redjacket_v1.blend.
Guide geometry only; not final art. No game code or source blend writes.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mpfb_pose as motion
import hero_sword_preview as factory

OUT = ROOT / 'assets/characters/previews/hero_rifle_pose_reference_v2/guide'
SCENES = ROOT / 'assets/source3d/scenes/hero_rifle_pose_reference_v2'
P = 'mixamorig:'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def vec(v):
    return [round(float(x), 7) for x in v]


def update():
    bpy.context.view_layer.update()


def empty(name, at, parent=None):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.empty_display_type = 'SPHERE'
    ob.empty_display_size = .018
    ob.location = at
    if parent:
        ob.parent = parent
    update()
    return ob


def cube(name, at, size, mat, parent):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object
    ob.name = name
    ob.parent = parent
    ob.location = at
    ob.scale = size
    ob.data.materials.append(mat)
    bevel = ob.modifiers.new('tiny bevel', 'BEVEL')
    bevel.width = .009
    bevel.segments = 1
    return ob


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    return mat


def bone_point(rig, bone, local=Vector((0, 0, 0))):
    return rig.matrix_world @ rig.pose.bones[P + bone].matrix @ local


def choose_palm(body, rig, side):
    """Choose a REAL skinned hand vertex, not wrist bone origin.
    Select near the palm middle, on its Z-negative surface in hand rest space.
    Metadata preserves vertex index and local coordinate for independent checking.
    """
    name = P + side + 'Hand'
    index = body.vertex_groups[name].index
    inverse = rig.data.bones[name].matrix_local.inverted() @ rig.matrix_world.inverted() @ body.matrix_world
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    visible_ids = {d.value for d in mesh.attributes['pose_reference_vertex_id'].data}
    shaped = {item.value: mesh.vertices[j].co.copy() for j,item in enumerate(mesh.attributes['pose_reference_vertex_id'].data)}
    evaluated.to_mesh_clear()
    points = [(v.index, inverse @ shaped[v.index]) for v in body.data.vertices
              if v.index in visible_ids and any(g.group == index and g.weight > .15 for g in v.groups)
              and sum(g.weight for g in v.groups if body.vertex_groups[g.group].name.startswith(name) and g.group != index) < .001]
    near = [(i, p) for i, p in points if -.02 < p.y < .06]
    if not near:
        raise RuntimeError('No weighted palm surface vertices for ' + side + ' bounds=' + str([[min(p[j] for _,p in points),max(p[j] for _,p in points)] for j in range(3)]))
    # Central-width vertex avoids choosing an outer finger/thumb point.
    i, point = min(near, key=lambda item: abs(item[1].x) * 1.0 + abs(item[1].y - .02) * .4 + item[1].z * .6)
    return point, i, {'weighted_hand_bounds_local': [[min(p[j] for _, p in points), max(p[j] for _, p in points)] for j in range(3)],
                     'palm_vertex': i, 'palm_local': vec(point), 'selection': 'VISIBLE evaluated shape-key skin at rest; hand weight>.15, summed finger influence<.001, local Y -.02..06; central negative-Z palm surface proxy'}


def mesh_vertex_world(body, index):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    mesh = ev.to_mesh()
    attribute = mesh.attributes.get('pose_reference_vertex_id')
    matches = [i for i,d in enumerate(attribute.data) if d.value == index] if attribute else []
    if len(matches) != 1:
        raise RuntimeError('Palm vertex removed/reindexed without unique preserved ID: '+str(index))
    point = ev.matrix_world @ mesh.vertices[matches[0]].co
    ev.to_mesh_clear()
    return point


def arm_ik(rig, body, side, root, contact, pole_position):
    palm, vertex, evidence = choose_palm(body, rig, side)
    # Hand Y follows wrist->knuckle direction. Both palms face the gun underside.
    direction = Vector((0, -.70, .714)) if side == 'Right' else Vector((0, -.97, .24))
    direction.normalize()
    palm_normal = Vector((1,0,0)) if side == 'Right' else Vector((0,direction.z,-direction.y))
    zaxis = -palm_normal
    xaxis = direction.cross(zaxis).normalized()
    rotation = Matrix((xaxis,direction,zaxis)).transposed().to_quaternion()
    target = empty(side + '_wrist_IK_target', (0, 0, 0), root)
    target.rotation_mode = 'QUATERNION'
    target.rotation_quaternion = rotation
    target.location = Vector(contact) - rotation @ palm
    pole = empty(side + '_elbow_pole', pole_position)
    factory.attach(pole, rig, 'Spine2')
    ik = rig.pose.bones[P + side + 'ForeArm'].constraints.new('IK')
    ik.name = side + '_rifle_two_bone_IK'
    ik.target = target
    ik.pole_target = pole
    ik.chain_count = 2
    ik.use_stretch = False
    ik.iterations = 256
    ik.pole_angle = math.radians(-90 if side == 'Right' else 90)
    hand = rig.pose.bones[P + side + 'Hand']
    follow = hand.constraints.new('COPY_ROTATION')
    follow.name = 'Palm_orientation_follows_rifle'
    follow.target = target
    follow.target_space = 'WORLD'
    follow.owner_space = 'WORLD'
    # Finger joints curl as a real rig, rather than drawing a replacement fist.
    for finger in ('Middle', 'Ring', 'Pinky', 'Index'):
        for joint in (1, 2, 3):
            bone = rig.pose.bones.get(P + side + 'Hand' + finger + str(joint))
            if bone:
                bone.rotation_mode = 'XYZ'
                bone.rotation_euler.x = math.radians(-35 if finger == 'Index' else -55)
    evidence['wrist_target_local'] = vec(target.location)
    evidence['hand_Y_direction_rifle_local'] = vec(direction)
    evidence['palm_minus_Z_normal_rifle_local'] = vec(palm_normal)
    return {'target': target, 'palm': palm, 'vertex': vertex, 'contact': Vector(contact), 'evidence': evidence}


def projection(scene, cam, point, size=96):
    v = world_to_camera_view(scene, cam, point)
    return [round(v.x * size, 4), round((1 - v.y) * size, 4)]


def render(scene, name, sizes):
    for size in sizes:
        folder = OUT / str(size)
        folder.mkdir(parents=True, exist_ok=True)
        scene.render.resolution_x = scene.render.resolution_y = size
        scene.display.render_aa = 'OFF' if size == 96 else '16'
        scene.render.filepath = str(folder / (name + '.png'))
        bpy.ops.render.render(write_still=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--aim-only', action='store_true')
    ap.add_argument('--overwrite', action='store_true')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source = Path(bpy.data.filepath).resolve()
    model = SCENES / 'hero_rifle_pose_reference_v2.blend'
    if source == model:
        raise RuntimeError('Start from original redjacket source, not generated scene')
    if model.exists() and not args.overwrite:
        raise RuntimeError('Study scene exists; use explicit --overwrite')
    OUT.mkdir(parents=True, exist_ok=True)
    SCENES.mkdir(parents=True, exist_ok=True)
    source_hash = sha(source)
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    body = next(o for o in bpy.data.objects if o.name.endswith('.body'))
    attribute = body.data.attributes.get('pose_reference_vertex_id') or body.data.attributes.new('pose_reference_vertex_id','INT','POINT')
    for i,item in enumerate(attribute.data):
        item.value=i
    normalized_count=0
    for vertex in body.data.vertices:
        weights=[(g.group,g.weight) for g in vertex.groups if body.vertex_groups[g.group].name in rig.data.bones]
        total=sum(w for _,w in weights)
        if total>0 and abs(total-1)>1e-5:
            for group,weight in weights:
                body.vertex_groups[group].add([vertex.index],weight/total,'REPLACE')
            normalized_count+=1
    for ob in list(bpy.data.objects):
        if any(s in ob.name.lower() for s in ('sword', 'forearm_cloth', 'backpack')):
            bpy.data.objects.remove(ob, do_unlink=True)
    # Clear any inherited action; retain existing fitted meshes and weights.
    rig.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    if rig.get('head_scale'):
        rig.pose.bones[P + 'Head'].scale = (rig['head_scale'],) * 3
    update()
    shoulder = bone_point(rig, 'RightArm') + Vector((.025, -.055, .035))
    shoulder_marker = empty('right_shoulder_contact_proxy', shoulder)
    factory.attach(shoulder_marker, rig, 'Spine2')
    root = empty('rifle_rigid_root', shoulder)
    root.rotation_euler.z=math.radians(18)
    update()
    factory.attach(root, rig, 'Spine2')
    # Entire rifle points to the character's -Y (front), butt at right shoulder.
    metal = material('reference_gun_metal', (.055, .065, .075))
    edge = material('reference_gun_edge', (.16, .18, .19))
    cube('rifle_butt_pad', (0, 0, 0), (.065, .025, .13), edge, root)
    cube('rifle_stock', (0, -.10, 0), (.055, .20, .075), metal, root)
    cube('rifle_receiver', (0, -.285, .005), (.065, .20, .08), metal, root)
    cube('rifle_grip', (0, -.22, -.075), (.045, .055, .115), edge, root)
    cube('rifle_fore_end', (0, -.41, .005), (.06, .22, .065), edge, root)
    cube('rifle_magazine', (0, -.29, -.085), (.045, .07, .13), metal, root)
    cube('rifle_barrel', (0, -.60, .016), (.028, .18, .028), metal, root)
    cube('rifle_muzzle', (0, -.70, .016), (.04, .045, .04), edge, root)
    cube('rifle_front_sight', (0, -.53, .06), (.015, .02, .035), edge, root)
    right = arm_ik(rig, body, 'Right', root, (-.0225, -.22, -.075), (-.46, -.15, 1.01))
    left = arm_ik(rig, body, 'Left', root, (0, -.38, -.0275), (.32, -.25, 1.02))
    update()
    scene = bpy.context.scene
    factory.setup_render(scene)
    scene.render.resolution_x = scene.render.resolution_y = 96
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.new('fixed_right_3quarter_camera', bpy.data.cameras.new('reference_ortho'))
    scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 2.30
    cam.location = (-5, -3.7, 2.7)
    look = Vector((0, -.1, .85))
    cam.rotation_euler = (look - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    update()
    records = []

    def record(name, frame, source_frame=None):
        update()
        joints = {b: vec(bone_point(rig, b)) for b in ('Hips','Spine2','Head','RightArm','RightForeArm','RightHand','LeftArm','LeftForeArm','LeftHand','RightFoot','LeftFoot','RightToeBase','LeftToeBase') if P+b in rig.pose.bones}
        contacts = {}
        for side, data in [('right', right), ('left', left)]:
            palm = bone_point(rig, side.title() + 'Hand', data['palm'])
            surface = mesh_vertex_world(body, data['vertex'])
            target = root.matrix_world @ data['contact']
            contacts[side] = {'hand_bone_palm_marker_world': vec(palm), 'actual_skinned_palm_vertex_world': vec(surface),
                              'gun_contact_world': vec(target), 'bone_marker_error_m': (palm-target).length,
                              'actual_vertex_error_m': (surface-target).length,
                              'palm_projection_96': projection(scene, cam, surface), 'gun_projection_96': projection(scene,cam,target)}
        butt = root.matrix_world.translation
        contacts['butt'] = {'world': vec(butt), 'shoulder_proxy_world': vec(shoulder_marker.matrix_world.translation),
                            'shoulder_proxy_error_m': (butt-shoulder_marker.matrix_world.translation).length,
                            'note': 'Proxy near right upper-arm root; not collision-certified shoulder skin contact.'}
        feet = {}
        for side in ('Right','Left'):
            foot = rig.pose.bones[P+side+'Foot']
            heel = rig.matrix_world @ foot.matrix @ Vector((0, -.025, -.015))
            toe = bone_point(rig,side+'ToeBase') if P+side+'ToeBase' in rig.pose.bones else rig.matrix_world @ foot.tail
            feet[side] = {'heel_proxy_world': vec(heel), 'toe_joint_world':vec(toe),
                          'heel_96':projection(scene,cam,heel), 'toe_96':projection(scene,cam,toe),
                          'note':'Foot-space heel proxy and actual toe joint, not mesh-sole contact segmentation.'}
        records.append({'name':name,'timeline_frame':frame,'source_walk_frame':source_frame,'joints_world':joints,'contacts':contacts,'feet':feet,
                        'root_world':vec(rig.matrix_world.translation),'camera_world':vec(cam.location)})

    base_location = root.location.copy()
    for index, (name, offset) in enumerate([('aim',0),('recoil',.018),('recover',0)]):
        frame = index+1
        scene.frame_set(frame)
        root.location = base_location + Vector((0, offset, 0))
        root.keyframe_insert('location',frame=frame)
        update()
        record(name,frame)
        render(scene,name,(96,384,768))
        if index == 0:
            print('AIM_768_READY',str(OUT/'768/aim.png'),flush=True)
            (OUT/'aim_contact_draft.json').write_text(json.dumps(records[-1],indent=2),encoding='utf-8')
            if args.aim_only:
                break
    if not args.aim_only:
        root.location = base_location
        root.keyframe_insert('location',frame=4)
        srcpath = ROOT/'assets/source3d/mixamo/Walking.fbx'
        src = motion.import_source(str(srcpath))
        f0,f1 = src.animation_data.action.frame_range
        samples=[round(f0+(f1-f0)*i/8) for i in range(8)]
        snaps=[motion.snapshot(src,f) for f in samples]
        start=snaps[0][P+'Hips'].translation.copy()
        exclude=set().union(motion.subtree(rig,P+'RightArm'),motion.subtree(rig,P+'LeftArm'))
        include=set(rig.pose.bones.keys())-exclude
        for i,(f,snap) in enumerate(zip(samples,snaps)):
            hips=snap[P+'Hips'].copy()
            hips.translation.x,hips.translation.y=start.x,start.y
            snap[P+'Hips']=hips
            scene.frame_set(11+i)
            motion.retarget(src,rig,f,snap=snap,only=include)
            scene.frame_set(11+i)
            root.location=base_location
            root.keyframe_insert('location',frame=11+i)
            for pb in rig.pose.bones:
                pb.keyframe_insert('rotation_quaternion',frame=11+i) if pb.rotation_mode=='QUATERNION' else pb.keyframe_insert('rotation_euler',frame=11+i)
                pb.keyframe_insert('location',frame=11+i)
                pb.keyframe_insert('scale',frame=11+i)
            update()
            name=f'walk_{i:02}'
            record(name,11+i,f)
            render(scene,name,(96,384,768))
    scene.frame_set(1)
    scene.render.resolution_x=scene.render.resolution_y=768
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(model))
    report={'status':'3D_POSE_GUIDE_ONLY_NOT_FINAL_ART','source_blend':str(source),'source_sha_before':source_hash,'source_sha_after':sha(source),
            'blender_version':bpy.app.version_string,'scene_copy':str(model),'right_palm':right['evidence'],'left_palm':left['evidence'],
            'copied_body_vertices_deform_weight_normalized':normalized_count,
            'camera_fixed':True,'camera_ortho_scale':cam.data.ortho_scale,'canvas_sizes':[96,384,768],
            'records':records,'limits':['Guide only; no final pixel art or game integration.','Contact error numbers do not certify finger wrap, skin collision, anatomy or naturalness.',
            'Walking uses source lower/torso bones and explicit rifle-arm IK, never free-swing arms.','Feet are joint/local proxies, not exact sole contact; contact phases and cycle seam need visual review.',
            'No frame-wise image registration, body cropping or horizontal lower-body replacement.']}
    (OUT/'pose_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('POSE_GUIDE_DONE',str(OUT),flush=True)


if __name__=='__main__':
    main()
