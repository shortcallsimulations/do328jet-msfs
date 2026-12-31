# Orthographic top (plan) silhouette of the exterior at frame 0 for the livery concept (2026-10-21; background on main, nothing saved).
# x = (BL_m - X0)/S (BL + = LH, so the LH wing is on the RIGHT of the image when the nose points up), y = (Y1 - STA_m)/S? -> nose UP:
# pixel y = (STA_m - Y0)/S from the top.  Writes <out>_top.png (white silhouette, transparent) + <out>_top_map.json.
#   usage: blender -b <main.blend> --python _top_sil.py -- <out_prefix>
import bpy, sys, json, math
OUT = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
X0, X1, Y0, Y1, S = -11.5, 11.5, 1.0, 24.0, 0.01
W = int(round((X1 - X0) / S)); H = int(round((Y1 - Y0) / S))
for c in D.collections:
    if c.name.startswith('INT_'): c.hide_render = True
m = D.materials.new('SIL'); m.diffuse_color = (1, 1, 1, 1)
for o in D.objects:
    if o.type not in ('MESH', 'CURVE') or o.hide_render: continue
    cols = [c.name for c in o.users_collection]
    if not any(c.startswith('EXT_') for c in cols) or o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_', 'MLG_', 'NLG_')): o.hide_render = True; continue
    if o.type == 'MESH' and o.data.users > 1: o.data = o.data.copy()
    o.data.materials.clear(); o.data.materials.append(m)
    if o.type == 'MESH':
        for p in o.data.polygons: p.material_index = 0
cd = D.cameras.new('TOP'); cd.type = 'ORTHO'; cd.ortho_scale = max(X1 - X0, Y1 - Y0); cd.clip_start = 1; cd.clip_end = 100
cam = D.objects.new('TOP', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0.5 * (X0 + X1), 0.5 * (Y0 + Y1), 40.0); cam.rotation_euler = (0, 0, math.radians(180))   # looks down -Z; image up = -Y (nose up), image right = -X
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
sc.render.filepath = OUT + '_top.png'; bpy.ops.render.render(write_still=True)
json.dump({'X0': X0, 'X1': X1, 'Y0': Y0, 'Y1': Y1, 'S': S, 'W': W, 'H': H, 'note': 'image up = nose (-Y), image right = -X (RH wing)'}, open(OUT + '_top_map.json', 'w'))
print('TOP_DONE', W, H)
