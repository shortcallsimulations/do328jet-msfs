# Flip-step review animation frames (read-only): door_main frames F0..F1 every STEP, two cameras - outboard-aft at eye level (like the
# video, materials) and a cut-away side view framed on the stair end (object colours).
#   blender -b <blend> --python fs_anim.py -- <out_dir> <tag> [F0 F1 STEP]
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]
F0, F1, STEP = (int(a[2]), int(a[3]), int(a[4])) if len(a) >= 5 else (30, 100, 1)
os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer
for o in D.objects:
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder', 'CUT_')): o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True
sc.display.render_aa = '8'; sc.render.resolution_percentage = 100; sc.render.resolution_x = sc.render.resolution_y = 640
door = D.objects['DOOR_Main_L']
sc.frame_set(100); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
ev = door.evaluated_get(dg); me = ev.to_mesh(); GZ = min((door.matrix_world @ v.co).z for v in me.vertices) - 0.17; ev.to_mesh_clear()
cd = D.cameras.new('FA'); cam = D.objects.new('FA', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 60
def aim(eye, tgt):
    cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
COL = {'DOOR_MainFlipStep_L': (1, 0.45, 0, 1), 'DOOR_MainFlipStepUnder_L': (1, 0.8, 0.2, 1), 'DOOR_MainStairs_L': (0.4, 0.6, 1, 1), 'DOOR_Main_L': (0.5, 0.9, 0.5, 1)}
oc = {o.name: tuple(o.color) for o in D.objects}
hid = []
for o in D.objects:
    if o.type == 'MESH' and not o.name.startswith('DOOR_Main') and not o.hide_render:
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if min(c[1] for c in bb) < 6.5 and max(c[1] for c in bb) > 4.5 and min(c[0] for c in bb) < 2.6: hid.append(o.name)
FRS = list(range(F0, F1 + 1, STEP))
# A. video-like (materials), all frames
sh.color_type = 'MATERIAL'; sh.show_object_outline = False
cd.type = 'PERSP'; cd.sensor_width = 36; cd.lens = 18.0 / math.tan(math.radians(64) / 2)
aim((3.3, 7.0, GZ + 1.6), (1.55, 5.48, GZ + 1.10))
for fr in FRS:
    sc.frame_set(fr); sc.render.filepath = os.path.join(OUT, '%s_A_%03d.png' % (TAG, fr)); bpy.ops.render.render(write_still=True)
# B. cut-away side view on the stair end (object colours), all frames
for n in hid: D.objects[n].hide_render = True
for o in D.objects: o.color = COL.get(o.name, (0.75, 0.75, 0.75, 1))
sh.color_type = 'OBJECT'; sh.show_object_outline = True
cd.type = 'ORTHO'; cd.ortho_scale = 2.85
aim((1.75, 2.0, 2.05), (1.75, 5.48, 2.05))
for fr in FRS:
    sc.frame_set(fr); sc.render.filepath = os.path.join(OUT, '%s_B_%03d.png' % (TAG, fr)); bpy.ops.render.render(write_still=True)
print('FS_ANIM_DONE')
