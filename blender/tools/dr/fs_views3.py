# Flip-step review renders (read-only): cut-away side views through the swing + unfold, "video" views from outboard-aft at eye level
# while the door comes down, and the cabin views of the closed door (pano21 camera).
#   blender -b <blend> --python fs_views2.py -- <out_dir> <tag>
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer
for o in D.objects:
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder', 'CUT_')): o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True
sh.show_object_outline = True; sc.display.render_aa = '8'; sc.render.resolution_percentage = 100
door = D.objects['DOOR_Main_L']; fs = D.objects['DOOR_MainFlipStep_L']
cd = D.cameras.new('FS2'); cam = D.objects.new('FS2', cd); sc.collection.objects.link(cam); sc.camera = cam
def ang(fr):
    sc.frame_set(fr); vl.update(); zc = door.matrix_world.to_3x3().col[2]; return math.degrees(math.atan2(zc.x, zc.z))
A = {fr: ang(fr) for fr in range(0, 101)}
def frame_for(deg): return min(range(0, 94), key=lambda f: abs(A[f] - deg))
sc.frame_set(100); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
ev = door.evaluated_get(dg); me = ev.to_mesh(); GZ = min((door.matrix_world @ v.co).z for v in me.vertices) - 0.17; ev.to_mesh_clear()
info = {'tag': TAG, 'ground_wl': round(GZ, 3), 'angles': {}}
def fs_centre(fr):
    sc.frame_set(fr); vl.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = fs.evaluated_get(dg); me = ev.to_mesh()
    P = [fs.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear(); return sum(P, Vector()) / len(P)
def shot(name, fr, eye, tgt, fov=None, ortho=None, w=1000, h=1000):
    sc.frame_set(fr); vl.update(); cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else: cd.type = 'PERSP'; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.lens = 18.0 / math.tan(math.radians(fov) / 2)
    cd.clip_start = 0.02; cd.clip_end = 60; sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, name)); bpy.ops.render.render(write_still=True)
# 1. cut-away side views (object colours), as fs_survey
COL = {'DOOR_MainFlipStep_L': (1, 0.45, 0, 1), 'DOOR_MainFlipStepUnder_L': (1, 0.8, 0.2, 1), 'DOOR_MainStairs_L': (0.4, 0.6, 1, 1), 'DOOR_Main_L': (0.5, 0.9, 0.5, 1)}
oc = {o.name: tuple(o.color) for o in D.objects}
for o in D.objects: o.color = COL.get(o.name, (0.75, 0.75, 0.75, 1))
sh.color_type = 'OBJECT'
hid = []
for o in D.objects:
    if o.type == 'MESH' and not o.name.startswith('DOOR_Main') and not o.hide_render:
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if min(c[1] for c in bb) < 6.5 and max(c[1] for c in bb) > 4.5 and min(c[0] for c in bb) < 2.6: o.hide_render = True; hid.append(o.name)
for fr in (0, frame_for(15), frame_for(30), frame_for(45), frame_for(60), frame_for(90), 93, 96, 98, 100):
    info['angles']['side_%03d' % fr] = round(A[fr], 1)
    shot('side_%03d' % fr, fr, (1.4, 2.0, 1.6), (1.4, 5.48, 1.6), ortho=2.8, w=900, h=900)
for o in D.objects:
    if o.name in hid: o.hide_render = False
    o.color = oc.get(o.name, o.color)
# 2. "video" views: eye level, outboard and aft of the door like the video, fixed aim, through the swing (materials)
sh.color_type = 'MATERIAL'; sh.show_object_outline = False
EYE = (3.3, 7.0, GZ + 1.6); TGT = (1.55, 5.48, GZ + 1.35)
for deg in (30, 45, 60, 90, 115):
    fr = frame_for(deg); info['angles']['video_%03d' % deg] = (fr, round(A[fr], 1))
    shot('video_%03d' % deg, fr, EYE, TGT, fov=58, w=900, h=900)
for fr in (93, 96, 98, 100):
    info['angles']['video_f%03d' % fr] = round(A[fr], 1); shot('video_f%03d' % fr, fr, EYE, TGT, fov=58, w=900, h=900)
for fr in (93, 95, 96, 97, 100):
    c = fs_centre(93); info['angles']['videoU_%03d' % fr] = round(A[fr], 1)
    shot('videoU_%03d' % fr, fr, (3.6, 7.0, GZ + 1.55), (c.x, c.y, c.z - 0.05), fov=26, w=900, h=900)
# 3. cabin views, door closed (pano21 'left' camera; a closer one)
shot('cabin_ent21', 0, (0.1843, 5.6047, 2.8172), (1.1836, 5.6396, 2.8034), fov=90, w=1100, h=1100)
shot('cabin_close', 0, (0.1, 5.8, 2.9), (0.62, 5.47, 3.05), fov=58, w=1200, h=900)
json.dump(info, open(os.path.join(OUT, '%s_views.json' % TAG), 'w'), indent=1)
print('FS_VIEWS2_DONE')
