# Review renders for the LH side-wall detail pass (swd_build.py): Workbench, material colours, cockpit seats + captain EFB hidden.
#   blender -b <file.blend> --python swd_rend.py -- <out_dir> <tag> [views,comma,separated]
# views: photo (the author's photo camera, pinhole - the k1 warp is done afterwards), eye (captain's eye point), close, alcove, cb, elev (ortho
# elevation from inboard, everything inboard of BL 0.70 clipped).
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
WANT = a[2].split(',') if len(a) > 2 and a[2] != 'all' else None
CULL = len(a) > 3 and a[3] == 'cull'
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for o in D.objects:
    cols = [c.name for c in o.users_collection]
    if any(c.startswith('INT_') for c in cols) and o.name.startswith('CKPT_') and 'Seat' in o.name and 'Track' not in o.name: o.hide_render = True
    elif 'INT_EFB' in cols and '_L' in o.name: o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = True
sh.cavity_type = 'BOTH'; sh.cavity_ridge_factor = 0.6; sh.cavity_valley_factor = 0.9; sh.show_specular_highlight = True
sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
sh.show_backface_culling = CULL                      # MSFS draws one side: flipped faces vanish here
cd = D.cameras.new('SWDC'); cam = D.objects.new('SWDC', cd); sc.collection.objects.link(cam); sc.camera = cam
def axes(yaw, pitch, roll):
    F = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    R0 = F.cross(Vector((0, 0, 1))).normalized(); U0 = R0.cross(F)
    return F, R0 * math.cos(roll) + U0 * math.sin(roll), -R0 * math.sin(roll) + U0 * math.cos(roll)
def set_geo(p, W, H, scale=1):
    F, Rr, U = axes(p[3], p[4], p[5]); M = Matrix((Rr, U, -F)).transposed().to_4x4(); M.translation = Vector(p[:3])
    cam.matrix_world = M; cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0
    cd.lens = p[6] * 36.0 / W; cd.shift_x = -p[7] / W; cd.shift_y = p[8] / W; cd.clip_start = 0.02; cd.clip_end = 50
    sc.render.resolution_x, sc.render.resolution_y = W * scale, H * scale
def look(C, T, fov, W, H, clip=0.02):
    C = Vector(C); cam.location = C; cam.rotation_euler = (Vector(T) - C).to_track_quat('-Z', 'Y').to_euler()
    cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.shift_x = cd.shift_y = 0; cd.clip_start = clip; cd.clip_end = 50
    sc.render.resolution_x, sc.render.resolution_y = W, H
def ortho(C, T, scale, W, H, clip):
    look(C, T, 50, W, H, clip); cd.type = 'ORTHO'; cd.ortho_scale = scale
CAM2B = [0.110575, 4.302856, 3.075982, 2.080479, -0.576155, -0.002780, 822.374139, 1.750197, 2.281014]
VIEWS = {
    'photo': lambda: set_geo(CAM2B, 1086, 755, 2),
    'eye': lambda: look((0.466, 4.15, 3.163), (1.00, 3.78, 2.55), 72, 1600, 1100),
    'close': lambda: look((0.40, 4.30, 3.00), (1.02, 3.80, 2.55), 62, 1600, 1100),
    'alcove': lambda: look((0.50, 4.02, 2.86), (1.00, 3.70, 2.62), 48, 1400, 1000),
    'cb': lambda: look((0.52, 3.98, 2.78), (1.07, 4.13, 2.56), 54, 1400, 1000),
    'tiller': lambda: look((0.60, 3.84, 2.72), (0.885, 3.62, 2.52), 38, 1400, 1000),
    'tiller2': lambda: look((0.62, 3.40, 2.66), (0.885, 3.63, 2.52), 40, 1400, 1000),
    'fin': lambda: look((0.52, 4.06, 2.70), (0.97, 3.83, 2.75), 30, 1400, 1000),
    'fin2': lambda: look((0.60, 3.93, 2.58), (0.96, 3.83, 2.74), 30, 1400, 1000),
    'button': lambda: look((0.70, 3.44, 2.60), (0.853, 3.561, 2.547), 26, 1400, 1000),
    'elev': lambda: ortho((0.20, 3.85, 2.55), (1.20, 3.85, 2.55), 1.40, 1600, 1000, 0.50),
}
done = []
for k, fn in VIEWS.items():
    if WANT and k not in WANT: continue
    fn(); sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, k)); bpy.ops.render.render(write_still=True); done.append(k)
json.dump({'tag': TAG, 'done': done, 'file': D.filepath}, open(os.path.join(OUT, '%s_rend.json' % TAG), 'w'))
print('SWD_REND_DONE', TAG, done)
