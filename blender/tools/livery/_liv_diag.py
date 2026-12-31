# Livery r2 diagnostic (2026-11-12): which material / texture set covers the gear doors, the pylon area and the inlet lips.
# Factory Blender, imports the deployed exterior glTF (no textures needed), colours every material by its texture set, Workbench renders.
# usage: blender -b --factory-startup --python _liv_diag.py -- <gltf> <out_dir>
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; GLTF, OUT = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLTF)
D = bpy.data; sc = bpy.context.scene
for o in [o for o in sc.objects if o.parent is None]: o.location = o.location + Vector((0.0, 9.887, 2.5))
sc.frame_set(0)
COL = {'NACELLES': (0.85, 0.15, 0.85), 'WINGS': (0.15, 0.35, 0.95), 'FUSELAGE': (0.20, 0.80, 0.30), 'TAIL': (0.10, 0.85, 0.85),
       'Blockout': (1.0, 0.85, 0.10), 'BayWhite': (1.0, 0.50, 0.10), 'GearPaint': (0.55, 0.30, 0.15)}
used = {}
for m in D.materials:
    c = (0.6, 0.6, 0.6)
    for k, v in COL.items():
        if k in m.name: c = v
    m.diffuse_color = c + (1.0,); used[m.name] = c
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.show_object_outline = True; sh.show_backface_culling = False
sc.display.render_aa = '8'; sc.world = sc.world or D.worlds.new('W'); sc.world.color = (0.12, 0.13, 0.15)
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
cd = D.cameras.new('C'); cam = D.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.05; cd.clip_end = 200
V = {'pylon_rh': ((-7.6, 5.4, 1.6), (-3.4, 9.6, 3.6), 48), 'pylon_rh_aft': ((-6.8, 13.8, 1.8), (-3.4, 10.0, 3.6), 50),
     'pylon_top_lh': ((5.5, 12.5, 6.5), (3.5, 9.5, 3.8), 50), 'gear_lh': ((5.2, 8.6, 0.9), (1.3, 12.4, 1.2), 52),
     'nlg': ((1.6, -0.2, 0.6), (0.0, 2.6, 1.0), 55), 'lip_lh': ((3.7, 4.6, 3.0), (3.55, 7.4, 3.0), 40), 'belly': ((-6.0, 12.0, -3.0), (0.0, 11.5, 1.5), 55)}
for vn, (C, T, fov) in V.items():
    cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
    sc.render.filepath = os.path.join(OUT, 'diag_%s.png' % vn); bpy.ops.render.render(write_still=True); print('RENDERED', vn, flush=True)
# gear door / lip / undercowl objects: material list + rest-pose world bbox
info = {}
for o in sc.objects:
    if o.type == 'MESH' and any(k in o.name for k in ('Door', 'undercowl', 'engine_', 'Flap', 'nlg', 'mlg')):
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        info[o.name] = {'mats': sorted({s.material.name for s in o.material_slots if s.material}),
                        'min': [round(min(v[i] for v in bb), 3) for i in range(3)], 'max': [round(max(v[i] for v in bb), 3) for i in range(3)],
                        'anim': bool(o.animation_data and o.animation_data.action)}
json.dump({'colours': {k: v for k, v in COL.items()}, 'objects': info}, open(os.path.join(OUT, '_diag.json'), 'w'), indent=1)
print('DIAG_DONE')
