# Cockpit LH side-wall look (2026-10-21) for the author's photo comparison: main file in background (NOT saved), cockpit seats hidden,
# Eevee, interior fill light; cameras from above / inboard of the captain's seat looking out-forward-down at the side console, tiller,
# doc alcove, cup holder and side CB panel.
#   usage: blender -b <main.blend> --python _ck_shot.py -- <out_dir>
import bpy, sys, os, math
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
hidden = []
for o in D.objects:
    cols = [c.name for c in o.users_collection]
    if any(c.startswith('INT_') for c in cols) and o.name.startswith('CKPT_') and 'Seat' in o.name and 'Track' not in o.name:
        o.hide_render = True; hidden.append(o.name)
    elif 'INT_EFB' in cols and ('_L' in o.name):                                # captain's EFB + mount sit right in this view
        o.hide_render = True; hidden.append(o.name)
print('hidden', hidden)
# the model keeps its colours in the viewport colour (diffuse_color, used by the exporter) -> Workbench, material colours, studio light
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = True
sh.cavity_type = 'BOTH'; sh.cavity_ridge_factor = 0.6; sh.cavity_valley_factor = 0.9; sh.show_specular_highlight = True
sc.display.shadow_focus = 0.2; sc.view_settings.view_transform = 'Standard'
sc.render.film_transparent = False
sc.render.resolution_x, sc.render.resolution_y = 1600, 1112
cd = D.cameras.new('CKC'); cd.clip_start = 0.02; cam = D.objects.new('CKC', cd); sc.collection.objects.link(cam); sc.camera = cam
VIEWS = {'A': ((0.10, 4.30, 3.30), (0.95, 3.72, 2.42), 74), 'B': ((-0.05, 4.45, 3.40), (0.95, 3.70, 2.38), 70), 'C': ((0.20, 4.15, 3.15), (0.98, 3.70, 2.45), 78)}
for vn, (C, T, fov) in VIEWS.items():
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sc.render.filepath = os.path.join(OUT, 'ck_side_%s.png' % vn); bpy.ops.render.render(write_still=True)
print('CK_SHOT_DONE', OUT)
