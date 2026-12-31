# Pillar study renders (2026-10-21): Workbench views from a JSON list - look-at views and solved photo cameras.
#   blender -b <file.blend> --python pst_rend.py -- <out_dir> <tag> <views.json> [names,comma]
# views.json: {name: {"look": [C, T, fov_deg], "W":, "H":} | {"M": 4x4 rows | "R": rows x-right/y-down/z-fwd + "C", "f", "W", "H",
#              "pp": [px, py] (opt), "scale": (opt)}, ...}; optional per view "modes": ["mat", "rand", "cull"], "hide": [name prefixes]
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG, VJ = a[0], a[1], a[2]; os.makedirs(OUT, exist_ok=True)
WANT = a[3].split(',') if len(a) > 3 else None
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
BASE_HIDE = []
for o in D.objects:
    cols = [c.name for c in o.users_collection]
    if any(c.startswith('INT_') for c in cols) and o.name.startswith('CKPT_') and 'Seat' in o.name and 'Track' not in o.name: BASE_HIDE.append(o)
    elif 'INT_EFB' in cols: BASE_HIDE.append(o)
for o in BASE_HIDE: o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
cd = D.cameras.new('PSTV'); cam = D.objects.new('PSTV', cd); sc.collection.objects.link(cam); sc.camera = cam
V = json.load(open(VJ)); done = []
for name, v in V.items():
    if WANT and name not in WANT: continue
    hidden = []
    for pre in v.get('hide', []):
        for o in D.objects:
            if o.name.startswith(pre) and not o.hide_render: o.hide_render = True; hidden.append(o)
    cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.clip_start = 0.01; cd.clip_end = 60
    if 'look' in v:
        C, T, fov = v['look']; C = Vector(C); cam.location = C
        cam.rotation_euler = (Vector(T) - C).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov); cd.shift_x = cd.shift_y = 0
        sc.render.resolution_x, sc.render.resolution_y = v.get('W', 1600), v.get('H', 1100)
    else:
        W, H, f = v['W'], v['H'], v['f']; s = v.get('scale', 1.0)
        if 'M' in v: M = Matrix(v['M'])
        else:
            R = v['R']; M = Matrix((Vector(R[0]), -Vector(R[1]), -Vector(R[2]))).transposed().to_4x4(); M.translation = Vector(v['C'])
        cam.matrix_world = M; cd.lens = f * 36.0 / W
        pp = v.get('pp', [W / 2, H / 2]); cd.shift_x = -(pp[0] - W / 2) / W; cd.shift_y = (pp[1] - H / 2) / W
        sc.render.resolution_x, sc.render.resolution_y = int(W * s), int(H * s)
    for mode in v.get('modes', ['mat']):
        sh.show_backface_culling = (mode == 'cull')
        if mode in ('mat', 'cull'):
            sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = False
            sh.cavity_ridge_factor = 0.6; sh.cavity_valley_factor = 0.9; sh.show_specular_highlight = True
        else:
            sh.light = 'FLAT'; sh.color_type = 'RANDOM'; sh.show_cavity = False; sh.show_shadows = False
        sc.render.filepath = os.path.join(OUT, '%s_%s_%s.png' % (TAG, name, mode)); bpy.ops.render.render(write_still=True)
    for o in hidden: o.hide_render = False
    done.append(name)
json.dump({'tag': TAG, 'done': done, 'file': D.filepath}, open(os.path.join(OUT, '%s_rend.json' % TAG), 'w'))
print('PST_REND_DONE', TAG, done)
