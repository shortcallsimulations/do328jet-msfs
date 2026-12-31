# Orthographic LH side elevation of the exterior at frame 0 for livery design (2026-10-21; background on main, nothing saved).
# Mapping (written to <out>_map.json): pixel x = (STA_m - Y0) / S, pixel y = (Z1 - WL_m) / S, S = 0.005 m/px.
# Images: <out>_id.png (flat object-group colours, transparent background) and <out>_shade.png (studio shading + outline).
#   usage: blender -b <main.blend> --python _side_elev.py -- <out_prefix>
import bpy, sys, json, math
OUT = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
Y0, Y1, Z0, Z1, S = 1.30, 23.50, 0.30, 8.30, 0.005
W = int(round((Y1 - Y0) / S)); H = int(round((Z1 - Z0) / S))
GROUPS = [('FUS_', (1, 1, 1)), ('DOOR_', (0.85, 0.95, 1.0)), ('HATCH_', (0.85, 0.95, 1.0)), ('GLASS_', (0.1, 0.15, 0.25)),
          ('EMP_', (0.55, 0.75, 1.0)), ('WING_', (0.7, 0.7, 0.7)), ('PYL_', (0.6, 0.6, 0.6)), ('NAC_', (0.45, 0.45, 0.5)), ('ENG_', (0.3, 0.3, 0.3)),
          ('MLG_', (0.15, 0.15, 0.15)), ('NLG_', (0.15, 0.15, 0.15)), ('ANT_', (1.0, 0.5, 0.0)), ('LIGHT_', (1.0, 1.0, 0.0)), ('PROBE_', (1.0, 0.3, 0.3))]
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
mats = {}
for o in D.objects:
    if o.type not in ('MESH', 'CURVE') or o.hide_render: continue
    cols = [c.name for c in o.users_collection]
    if not any(c.startswith('EXT_') for c in cols) or o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')): o.hide_render = True; continue
    col = next((c for p, c in GROUPS if o.name.startswith(p)), (0.8, 0.6, 0.9))
    if col not in mats:
        m = D.materials.new('ID_%d' % len(mats)); m.diffuse_color = col + (1,); mats[col] = m
    if o.type == 'MESH' and o.data.users > 1: o.data = o.data.copy()
    o.data.materials.clear(); o.data.materials.append(mats[col])
    if o.type == 'MESH':
        for p in o.data.polygons: p.material_index = 0
cd = D.cameras.new('ELEV'); cd.type = 'ORTHO'; cd.ortho_scale = max(Y1 - Y0, Z1 - Z0)
cam = D.objects.new('ELEV', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (40.0, 0.5 * (Y0 + Y1), 0.5 * (Z0 + Z1)); cam.rotation_euler = (math.radians(90), 0, math.radians(90))   # looks along -X, up +Z, right = +Y
cd.clip_start = 1; cd.clip_end = 100
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'
sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_object_outline = False; sh.show_cavity = False
sc.render.filepath = OUT + '_id.png'; bpy.ops.render.render(write_still=True)
sh.light = 'STUDIO'; sh.show_object_outline = True; sh.object_outline_color = (0.1, 0.1, 0.1); sh.show_cavity = True; sh.cavity_type = 'WORLD'
sc.render.filepath = OUT + '_shade.png'; bpy.ops.render.render(write_still=True)
json.dump({'Y0': Y0, 'Y1': Y1, 'Z0': Z0, 'Z1': Z1, 'S': S, 'W': W, 'H': H, 'note': 'x = (STA - Y0)/S, y = (Z1 - WL)/S'}, open(OUT + '_map.json', 'w'))
print('ELEV_DONE', W, H)
