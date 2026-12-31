# Photo-camera renders for the A-post / pillar study (2026-10-21): Workbench, material colours AND random object colours (for edges).
#   blender -b <file.blend> --python pst_camrend.py -- <out_dir> <tag> <cams.json> [names,comma]
# cams.json: {name: {"M": 4x4 camera matrix_world (rows) | "R": rows x-right/y-down/z-fwd + "C", "f": px, "W", "H", "pp": [px, py] (opt),
#             "scale": render scale (opt), "hide_seats": bool}}
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG, CJ = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
WANT = a[3].split(',') if len(a) > 3 else None
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for o in D.objects:
    cols = [c.name for c in o.users_collection]
    if any(c.startswith('INT_') for c in cols) and o.name.startswith('CKPT_') and 'Seat' in o.name and 'Track' not in o.name: o.hide_render = True
    elif 'INT_EFB' in cols: o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
cd = D.cameras.new('PSTC'); cam = D.objects.new('PSTC', cd); sc.collection.objects.link(cam); sc.camera = cam
CAMS = json.load(open(CJ)); done = []
for name, c in CAMS.items():
    if WANT and name not in WANT: continue
    W, H, f = c['W'], c['H'], c['f']; s = c.get('scale', 1.0)
    if 'M' in c: M = Matrix(c['M'])
    else:
        R = c['R']; M = Matrix((Vector(R[0]), -Vector(R[1]), -Vector(R[2]))).transposed().to_4x4(); M.translation = Vector(c['C'])
    cam.matrix_world = M; cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.lens = f * 36.0 / W
    pp = c.get('pp', [W / 2, H / 2]); cd.shift_x = -(pp[0] - W / 2) / W; cd.shift_y = (pp[1] - H / 2) / W
    cd.clip_start = 0.02; cd.clip_end = 60
    sc.render.resolution_x, sc.render.resolution_y = int(W * s), int(H * s)
    for mode in ('mat', 'rand'):
        if mode == 'mat':
            sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = False
        else:
            sh.light = 'FLAT'; sh.color_type = 'RANDOM'; sh.show_cavity = False; sh.show_shadows = False
        sc.render.filepath = os.path.join(OUT, '%s_%s_%s.png' % (TAG, name, mode)); bpy.ops.render.render(write_still=True)
    done.append(name)
json.dump({'tag': TAG, 'done': done, 'file': D.filepath}, open(os.path.join(OUT, '%s_camrend.json' % TAG), 'w'))
print('PST_CAMREND_DONE', TAG, done)
