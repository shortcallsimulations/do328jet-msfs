# Flip-step survey (read-only): objects, parents, animation, poses through the door swing, side-view renders.
#   blender -b <main.blend> --python fs_survey.py -- <out_dir>
import bpy, sys, os, json, numpy as np
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1:][0]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {}
FS = [o for o in D.objects if 'Flip' in o.name or o.name.startswith(('DOOR_MainStep', 'DOOR_MainStairs', 'DOOR_Main_L', 'DOOR_MainStructure'))]
def fcurves_of(act):
    out = []
    for L in getattr(act, 'layers', []):
        for st in L.strips:
            for cb in getattr(st, 'channelbags', []): out += list(cb.fcurves)
    return out
for o in FS:
    ad = o.animation_data; act = ad.action if ad else None
    fc = {}
    if act:
        for c in fcurves_of(act):
            k = [(round(p.co[0], 1), round(p.co[1], 4)) for p in c.keyframe_points]
            vals = [v for _, v in k]
            fc['%s[%d]' % (c.data_path, c.array_index)] = {'n': len(k), 'first': k[:2], 'last': k[-2:], 'min': round(min(vals), 4), 'max': round(max(vals), 4),
                                                         'changes': [k[i] for i in range(1, len(k)) if abs(k[i][1] - k[i - 1][1]) > 1e-4][:3] + ['...'] + [k[i] for i in range(1, len(k)) if abs(k[i][1] - k[i - 1][1]) > 1e-4][-3:]}
    R[o.name] = {'parent': o.parent.name if o.parent else '', 'type': o.type, 'nv': len(o.data.vertices) if o.type == 'MESH' else 0,
                 'mats': [s.material.name if s.material else '' for s in o.material_slots], 'action': act.name if act else '', 'fcurves': fc,
                 'props': {k: str(v)[:300] for k, v in o.items()}, 'rot_mode': o.rotation_mode, 'loc': [round(x, 4) for x in o.location],
                 'rot': [round(x, 4) for x in o.rotation_euler], 'children': [c.name for c in o.children]}
poses = {}
for fr in (0, 20, 30, 40, 50, 60, 70, 75, 80, 85, 90, 95, 100):
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); p = {}
    for n in ('DOOR_Main_L', 'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L', 'DOOR_MainStairs_L'):
        o = D.objects.get(n)
        if not o: continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world
        V = np.array([(M @ v.co)[:] for v in me.vertices]); ev.to_mesh_clear()
        p[n] = {'origin': [round(x, 4) for x in M.translation], 'euler': [round(x, 4) for x in M.to_euler()], 'lo': V.min(0).round(4).tolist(), 'hi': V.max(0).round(4).tolist()}
    poses[fr] = p
R['poses'] = poses
# flip step in the door's local frame at frame 0 and 100 (vertices relative to the door)
for fr in (0, 100):
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); Md = D.objects['DOOR_Main_L'].matrix_world.inverted()
    for n in ('DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L'):
        o = D.objects[n]; ev = o.evaluated_get(dg); me = ev.to_mesh(); M = Md @ o.matrix_world
        V = np.array([(M @ v.co)[:] for v in me.vertices]); ev.to_mesh_clear()
        R['%s_doorlocal_%d' % (n, fr)] = {'lo': V.min(0).round(4).tolist(), 'hi': V.max(0).round(4).tolist()}
json.dump(R, open(os.path.join(OUT, 'fs_survey.json'), 'w'), indent=1)
# side renders (looking along -Y from forward of the door at the stair centre plane, ortho) through the swing + inside view closed
for o in D.objects:
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder')): o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True
sh.show_object_outline = True; sc.display.render_aa = '8'; sc.render.resolution_percentage = 100
COL = {'DOOR_MainFlipStep_L': (1, 0.45, 0, 1), 'DOOR_MainFlipStepUnder_L': (1, 0.8, 0.2, 1), 'DOOR_MainStairs_L': (0.4, 0.6, 1, 1), 'DOOR_Main_L': (0.5, 0.9, 0.5, 1)}
for o in D.objects: o.color = COL.get(o.name, (0.75, 0.75, 0.75, 1))
cd = D.cameras.new('FS'); cam = D.objects.new('FS', cd); sc.collection.objects.link(cam); sc.camera = cam
def shot(name, fr, eye, tgt, lens=None, ortho=None, w=1000, h=1000):
    sc.frame_set(fr); cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else: cd.type = 'PERSP'; cd.sensor_width = 36; cd.lens = lens
    cd.clip_start = 0.02; cd.clip_end = 50; sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
# a cut-away side view: hide everything at y < 5.40 so the stair's centre section shows (fuselage hidden near the door)
hid = []
for o in D.objects:
    if o.type == 'MESH' and not o.name.startswith('DOOR_Main') and not o.hide_render:
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if min(c[1] for c in bb) < 6.5 and max(c[1] for c in bb) > 4.5 and min(c[0] for c in bb) < 2.6: o.hide_render = True; hid.append(o.name)
for fr in (0, 30, 50, 70, 85, 100):
    shot('side_%03d' % fr, fr, (1.4, 2.0, 1.6), (1.4, 5.48, 1.6), ortho=2.8)
for o in D.objects:
    if o.name in hid: o.hide_render = False
sh.color_type = 'MATERIAL'
shot('inside_closed', 0, (-0.25, 5.48, 1.9), (0.9, 5.48, 1.6), lens=18)
shot('outside_open', 100, (3.6, 5.3, 1.6), (1.8, 5.48, 1.0), lens=24)
print('FS_SURVEY_DONE', len(hid))
