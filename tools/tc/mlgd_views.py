# Triangle cleanup review renders (background, read only, nothing saved): main-gear bays with the gear in transit (doors at their widest)
# and down; Workbench, material colours + cavity + wire-free.  Run on the main (before) and the candidate (after).
#   blender -b <file.blend> --python mlgd_views.py -- <out dir>
import bpy, sys, os, math, json, traceback
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'renders': []}
try:
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_object_outline = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1400, 1000, 100
    sc.view_settings.view_transform = 'Standard'
    w = D.worlds.new('W'); sc.world = w; w.color = (0.75, 0.78, 0.82)
    for o in D.objects:
        if o.name.startswith('GSE_'): o.hide_render = True
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam
    door = D.objects.get('MLG_DoorLower_L')
    def door_open(f):
        sc.frame_set(f); m = door.matrix_world.copy(); sc.frame_set(0); m0 = door.matrix_world.copy()
        return (m.to_quaternion().rotation_difference(m0.to_quaternion()).angle) + (m.translation - m0.translation).length
    best = max(range(0, 101, 5), key=door_open) if door else 50
    R['transit_frame'] = best
    def persp(nm, f, loc, tgt, fov):
        sc.frame_set(f); cd.angle = math.radians(fov); cd.clip_start = 0.02; cd.clip_end = 60
        cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, nm + '.png'); bpy.ops.render.render(write_still=True); R['renders'].append(nm)
    for f, tag in ((best, 'transit'), (0, 'f000'), (100, 'f100')):
        persp('L_%s_wide' % tag, f, (2.3, 10.2, 0.45), (0.8, 10.6, 1.45), 45)
        persp('L_%s_close' % tag, f, (1.35, 10.95, 0.75), (0.72, 10.55, 1.5), 50)
        persp('R_%s_wide' % tag, f, (-2.3, 10.2, 0.45), (-0.8, 10.6, 1.45), 45)
    sc.frame_set(0)
except Exception:
    R['error'] = traceback.format_exc()
json.dump(R, open(os.path.join(OUT, 'views.json'), 'w'), indent=1); print('MLGD_VIEWS done')
