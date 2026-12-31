# Exterior audit review renders (background, never saves): per view a normal render and a highlight render (object A orange,
# object B cyan, flat emissive) - for the z-fight pairs found by ext_audit_bl.py.
#   blender -b <main> --python audit_rend.py -- <views.json> <out dir>
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; V = json.load(open(a[0])); OUT = a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for c in D.collections:
    if not c.name.startswith('EXT') and c.name != 'Collection' and any(o.name.startswith(('CKPT_', 'CAB_', 'INT_')) for o in c.objects): c.hide_render = True
for o in D.objects:
    if o.type == 'LIGHT' or o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_')) or 'Click' in o.name: o.hide_render = True
for m in D.materials:
    if not m.use_nodes or not m.node_tree: continue
    for p in m.node_tree.nodes:
        if p.type == 'BSDF_PRINCIPLED' and not p.inputs['Base Color'].is_linked: p.inputs['Base Color'].default_value = tuple(m.diffuse_color)
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.62, 0.7, 0.8, 1); bg.inputs['Strength'].default_value = 0.9
sc.view_settings.view_transform = 'Standard'
sd = D.lights.new('VSUN', 'SUN'); sd.energy = 3.5; sun = D.objects.new('VSUN', sd); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(45), 0, math.radians(-30))
cd = D.cameras.new('VCAM'); cam = D.objects.new('VCAM', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005
def emat(name, col):
    m = D.materials.get(name) or D.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = col; e.inputs['Strength'].default_value = 1.0
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m
HA = emat('HL_A', (1.0, 0.45, 0.0, 1)); HB = emat('HL_B', (0.0, 0.85, 1.0, 1))
sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.eevee.taa_render_samples = 32
for vn, v in V.items():
    C, T = Vector(v['cam']), Vector(v['target']); d = (T - C).normalized(); r = d.cross(Vector((0, 0, 1))).normalized(); y = r.cross(d).normalized()
    cam.matrix_world = Matrix.Translation(C) @ Matrix((r, y, -d)).transposed().to_4x4(); cd.angle = math.radians(v['fov'])
    for o in D.objects:
        if any(o.name.startswith(p) for p in v.get('hide', [])): o.hide_render = True
    sc.render.filepath = os.path.join(OUT, vn + '_n.png'); bpy.ops.render.render(write_still=True)
    saved = {}
    for on, mm in ((v['a'], HA), (v['b'], HB)):
        o = D.objects[on]; saved[on] = [s.material for s in o.material_slots]
        for s in o.material_slots: s.link = 'OBJECT'; s.material = mm
    sc.render.filepath = os.path.join(OUT, vn + '_h.png'); bpy.ops.render.render(write_still=True)
    for on, mats in saved.items():
        o = D.objects[on]
        for s in o.material_slots: s.material = None; s.link = 'DATA'
    print('VIEW', vn)
print('AUDIT_REND_DONE')
