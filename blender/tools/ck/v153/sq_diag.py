"""sq_diag.py (BACKGROUND, read-only): squawk diagnostic renders.  Workbench.
blender -b <file> --factory-startup --python sq_diag.py -- <out_dir> <tag> <views.json> <view,...|all> <modes: id,idns,look,lookns>
id   : flat object-ID colours (16 levels / channel, decoded with <tag>_ids.json), exterior + interior as exported, glass hidden
idns : same without the exterior skin objects (FUS_*, EXT_ collections) when the camera is inside, or without INT_ when outside -> holes
look : studio light, cavity, outline, object colours by family (for the eye)."""
import bpy, sys, os, json, math, re
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG, VJ, ONLY, MODES = a[0], a[1], a[2], a[3], a[4].split(',')
os.makedirs(OUT, exist_ok=True); D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
EXCL = re.compile(r'^(CUT|BAKE_|REF_|BP_|PrevCam|CmpCam|GLASS|INT_EnvOccluder)')
for c in D.collections:
    if c.name.startswith(('INT_', 'EXT')): c.hide_render = False
objs = [o for o in D.objects if o.type == 'MESH']
vis0 = {o.name: (o.hide_render or bool(EXCL.match(o.name))) for o in objs}
ids = {}; k = 0
def lvl(i): return (i % 16, (i // 16) % 16, (i // 256) % 16)
for o in sorted(objs, key=lambda o: o.name):
    while True:
        k += 1; r, g, b = lvl(k)
        if not ((r, g, b) == (15, 0, 15) or (r, g, b) == (0, 0, 0)): break
    o['_sqid'] = k; ids[k] = o.name
json.dump({'levels': 16, 'ids': ids}, open(os.path.join(OUT, '%s_ids.json' % TAG), 'w'))
FAM = [('SQ_CAPS', (1.0, 0.05, 0.05)), ('CKPT_PanelWing', (0.10, 0.16, 0.45)), ('CKPT_Panel', (0.16, 0.22, 0.50)), ('CKPT_StowWall', (0.85, 0.70, 0.45)), ('CKPT_StowDoor', (0.95, 0.55, 0.15)),
       ('CKPT_WinMould', (0.55, 0.80, 0.95)), ('CKPT_Liner_SideFwd', (0.95, 0.55, 0.75)), ('CKPT_Liner', (0.80, 0.80, 0.80)), ('CKPT_AccessCover', (0.95, 0.90, 0.30)),
       ('CKPT_SideWallFwd', (0.95, 0.20, 0.20)), ('CKPT_SillBand', (0.20, 0.85, 0.75)), ('CKPT_BandFill', (0.10, 0.60, 0.20)), ('CKPT_GSEnd5_Slab', (0.55, 0.30, 0.65)),
       ('CKPT_GSEnd5_Face', (0.75, 0.45, 0.85)), ('CKPT_Glareshield', (0.40, 0.25, 0.55)), ('CKPT_GSCoaming', (0.30, 0.15, 0.40)), ('CKPT_VisorRail', (0.95, 0.85, 0.10)),
       ('CKPT_WF', (0.35, 0.65, 0.95)), ('CKPT_APost', (0.10, 0.75, 0.95)), ('FUS_WinRetainer', (0.95, 0.40, 0.40)), ('FUS_Fuselage', (0.75, 0.75, 0.72)),
       ('DOOR_Hyd', (0.95, 0.60, 0.10)), ('FUS_', (0.55, 0.55, 0.55))]
def famcol(n):
    for p, c in FAM:
        if n.startswith(p): return c
    h = abs(hash(n)) % 997; return (0.35 + (h % 7) / 14.0, 0.35 + (h % 5) / 10.0, 0.35 + (h % 3) / 6.0)
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
sc.render.dither_intensity = 0; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
sc.world = sc.world or D.worlds.new('W'); sc.world.color = (1.0, 0.0, 1.0)
try: sh.background_type = 'WORLD'
except Exception: pass
sh.show_backface_culling = False
cd = D.cameras.new('SQC'); cam = D.objects.new('SQC', cd); sc.collection.objects.link(cam); sc.camera = cam
def is_ext(o): return o.name.startswith(('FUS_', 'WING_', 'EMP_', 'ENG_', 'NAC_', 'DOOR_', 'MLG_', 'NLG_', 'HATCH_')) or any(c.name.startswith('EXT') for c in o.users_collection)
def is_int(o): return any(c.name.startswith('INT_') for c in o.users_collection) or o.name.startswith(('CKPT_', 'CAB_', 'OH_', 'PED_', 'MP_'))
for vn, v in json.load(open(VJ)).items():
    if ONLY != 'all' and vn not in ONLY.split(','): continue
    C, T, fov, res = v
    inside = not vn.endswith(('_ext', '_ext_l', '_ext_r')) and '_ext' not in vn
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 0.01; cd.clip_end = 200
    for m in MODES:
        for o in objs:
            hide = vis0[o.name]
            if m.endswith('ns') and not hide:
                hide = (is_ext(o) and not is_int(o)) if inside else (is_int(o) and not is_ext(o))
            o.hide_render = hide
        if m.startswith('id'):
            sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.show_cavity = False; sh.show_object_outline = False; sh.show_specular_highlight = False
            sc.display.render_aa = 'OFF'
            for o in objs:
                r, g, b = lvl(o['_sqid']); o.color = (r / 15.0, g / 15.0, b / 15.0, 1.0)
        else:
            sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True; sh.cavity_type = 'WORLD'; sh.show_object_outline = True; sh.show_specular_highlight = True
            sc.display.render_aa = '8'
            for o in objs: o.color = (*famcol(o.name), 1.0)
        sc.render.filepath = os.path.join(OUT, '%s_%s_%s.png' % (TAG, vn, m)); bpy.ops.render.render(write_still=True)
print('SQ_DIAG done')
