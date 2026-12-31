# Dead-front (unlit switch-light caps) look test - background, nothing saved.  Sets the cap / lens / legend materials to the values
# msfs_export writes (dark METAL, base x LEG_DIM, roughness) per variant and renders overhead close-ups under a bright sky-like world
# (the sim's cockpit reflections come from the bright windshield / sky).
# blender -b <file> --factory-startup --python deadfront_rend.py -- <out_dir>
import bpy, sys, os, math, json
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for c in D.collections:
    if c.name.startswith('EXT'): c.hide_render = True
for o in D.objects:
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_')) or o.name.endswith('_Lit') or '_Lit_' in o.name or o.type == 'LIGHT' or 'Click' in o.name: o.hide_render = True
def P(m):
    if not m or not m.use_nodes: return None
    return next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
for m in D.materials:
    p = P(m)
    if p and not p.inputs['Base Color'].is_linked: p.inputs['Base Color'].default_value = tuple(m.diffuse_color)
LEGS = ['M_OH_LegW', 'M_OH_LegA', 'M_OH_LegG', 'M_OH_LegR', 'M_OH_LegB']
BASE = {n: tuple(D.materials[n].diffuse_color) for n in LEGS + ['M_OH_Lens', 'M_OH_CapBody'] if n in D.materials}
VAR = {'A_now':      dict(leg_dim=0.40, leg_rough=0.70, body_rough=0.70, lens_rough=0.70),
       'B_legs_third': dict(leg_dim=0.13, leg_rough=0.70, body_rough=0.70, lens_rough=0.70),
       'C_third_rough': dict(leg_dim=0.13, leg_rough=0.90, body_rough=0.92, lens_rough=0.70)}
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True; bg = sc.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.75, 0.85, 1.0, 1.0); bg.inputs['Strength'].default_value = 1.6     # bright sky (reflections)
sc.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
sd = D.lights.new('S', 'SUN'); sd.energy = 3.0; sun = D.objects.new('S', sd); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(40), 0, math.radians(20))
cd = D.cameras.new('C'); cam = D.objects.new('C', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01
VIEWS = {'elec': ([0.0, 3.56, 2.98], [0.0, 3.60, 3.29], 40), 'icefuel': ([0.25, 3.72, 3.02], [0.223, 3.67, 3.33], 34),
         'eye': ([0.466, 3.94, 3.128], [0.0, 3.62, 3.31], 50)}
sc.render.resolution_x, sc.render.resolution_y = 1400, 900; sc.eevee.taa_render_samples = 48
for vn_, v in VAR.items():
    for n, c in BASE.items():
        m = D.materials[n]; p = P(m)
        if not p: continue
        f = v['leg_dim'] if n in LEGS else 1.0
        p.inputs['Base Color'].default_value = (c[0] * f, c[1] * f, c[2] * f, 1.0); p.inputs['Metallic'].default_value = 1.0
        p.inputs['Roughness'].default_value = v['leg_rough'] if n in LEGS else v['body_rough'] if n == 'M_OH_CapBody' else v['lens_rough']
    for k, (C, T, fov) in VIEWS.items():
        cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fov)
        sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (vn_, k)); bpy.ops.render.render(write_still=True)
json.dump({'variants': VAR, 'base': BASE}, open(os.path.join(OUT, 'variants.json'), 'w'), indent=1); print('DEADFRONT_DONE')
