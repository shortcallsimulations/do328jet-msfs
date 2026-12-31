
"""sw5 diagnostic renders: workbench, flat colour per object (key pieces), outlines.  Read-only.
usage: blender -b <file.blend> --factory-startup --python sw5_diag.py -- <out_dir> <tag> <views.json> <view,...|all> [noskin]"""
import bpy, sys, os, json, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG, VJ, ONLY = a[0], a[1], a[2], a[3]; NOSKIN = len(a) > 4 and 'noskin' in a[4]
os.makedirs(OUT, exist_ok=True); D = bpy.data; sc = bpy.context.scene
COL = [('CKPT_PanelWing_', (0.10, 0.16, 0.45)), ('CKPT_Panel', (0.16, 0.22, 0.50)), ('CKPT_StowWall_', (0.85, 0.70, 0.45)), ('CKPT_StowDoor_', (0.95, 0.55, 0.15)),
       ('CKPT_WinMould', (0.55, 0.80, 0.95)), ('CKPT_Liner_SideFwd_', (0.95, 0.55, 0.75)), ('CKPT_SidePanel_', (0.55, 0.85, 0.50)), ('CKPT_AccessCover', (0.95, 0.90, 0.30)),
       ('CKPT_SideReturn_', (0.9, 0.1, 0.1)), ('CKPT_GSEnd5_Slab', (0.55, 0.30, 0.65)), ('CKPT_GSEnd5_Face', (0.75, 0.45, 0.85)), ('CKPT_Glareshield', (0.40, 0.25, 0.55)),
       ('CKPT_GSCoaming', (0.30, 0.15, 0.40)), ('CKPT_SideConsole_', (0.30, 0.50, 0.50)), ('CKPT_WingLower_', (0.20, 0.35, 0.70)), ('CKPT_ConsoleFwd_', (0.15, 0.45, 0.60)),
       ('CKPT_SW5_', (0.95, 0.20, 0.20)), ('CKPT_SillBand', (0.20, 0.85, 0.75)), ('FUS_', (0.30, 0.30, 0.30)), ('GLASS', (0.6, 0.8, 0.9))]
for o in D.objects:
    if o.type != 'MESH': continue
    c = (0.80, 0.80, 0.80)
    for p, cc in COL:
        if o.name.startswith(p): c = cc; break
    o.color = (*c, 1.0)
    if o.name.startswith(('GLASS', 'CUT', 'REF_', 'BP_', 'BAKE_', 'LIVE_')) or o.get('msfs_env_occluder'): o.hide_render = True
    if NOSKIN and o.name.startswith('FUS_'): o.hide_render = True
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = False
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True; sh.cavity_type = 'WORLD'; sh.show_object_outline = True
sh.show_backface_culling = False; sc.render.film_transparent = False
try: sh.background_type = 'VIEWPORT'
except Exception: pass
sc.world = sc.world or D.worlds.new('W'); sc.world.color = (1.0, 0.0, 1.0)
cd = D.cameras.new('DGC'); cam = D.objects.new('DGC', cd); sc.collection.objects.link(cam); sc.camera = cam
for vn, v in json.load(open(VJ)).items():
    if ONLY != 'all' and vn not in ONLY.split(','): continue
    C, T, fov = v[0], v[1], v[2]; res = v[5] if len(v) > 5 and v[5] else (1400, 1000)
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    cam.location = C
    from mathutils import Euler
    cam.rotation_euler = Euler(v[4], 'XYZ') if len(v) > 4 and v[4] else (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 0.02
    cd.shift_x, cd.shift_y = (tuple(v[6]) if len(v) > 6 and v[6] else (0.0, 0.0))
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (TAG, vn)); bpy.ops.render.render(write_still=True)
print('SW5_DIAG done')
