# Generic review render v2 (background, nothing saved) = _view_rend.py + optional per-view extras:
#   "point": [[x,y,z], W, [r,g,b], radius]   extra point light (e.g. a lamp switched on)
#   "show":  [object names]                   un-hide objects the base pass hides (e.g. *_Lit twins)
#   "emit":  {material: strength}            emission = viewport colour x strength on that material for this view
#   "samples": EEVEE samples
#   blender -b <file.blend> --python _view_rend2.py -- <views.json> <out_dir>
import bpy, sys, os, math, json
from mathutils import Vector, Matrix, Euler
a = sys.argv[sys.argv.index('--') + 1:]; V = json.load(open(a[0])); OUT = a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for m in D.materials:
    if not m.use_nodes or not m.node_tree: continue
    for p in m.node_tree.nodes:
        if p.type == 'BSDF_PRINCIPLED' and not p.inputs['Base Color'].is_linked: p.inputs['Base Color'].default_value = tuple(m.diffuse_color)
for c in D.collections:
    if c.name.startswith('EXT'): c.hide_render = True
base_hidden = set()
for o in D.objects:
    if o.type == 'LIGHT' or o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'INT_EnvOccluder')) or o.name.endswith('_Lit') or '_Lit_' in o.name or 'Click' in o.name:
        o.hide_render = True; base_hidden.add(o.name)
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.world = sc.world or D.worlds.new('W'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0.75, 0.8, 0.88, 1.0)
sc.view_settings.view_transform = 'Standard'
sd = D.lights.new('VSUN', 'SUN'); sun = D.objects.new('VSUN', sd); sc.collection.objects.link(sun)
ad = D.lights.new('VAREA', 'AREA'); ad.size = 0.8; area = D.objects.new('VAREA', ad); sc.collection.objects.link(area)
pd = D.lights.new('VPOINT', 'POINT'); pt = D.objects.new('VPOINT', pd); sc.collection.objects.link(pt)
cd = D.cameras.new('VCAM'); cam = D.objects.new('VCAM', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.005; cd.sensor_fit = 'HORIZONTAL'
def principled(m):
    if not m or not m.use_nodes or not m.node_tree: return None
    for p in m.node_tree.nodes:
        if p.type == 'BSDF_PRINCIPLED': return p
for vn, v in V.items():
    hid = []
    for o in D.objects:
        if o.name in base_hidden: continue
        if any(o.name.startswith(p) for p in v.get('hide', [])): o.hide_render = True; hid.append(o.name)
    shown = []
    for n in v.get('show', []):
        o = D.objects.get(n)
        if o and o.hide_render: o.hide_render = False; shown.append(n)
    emitted = {}
    for mn, st in v.get('emit', {}).items():
        p = principled(D.materials.get(mn))
        if p is None: continue
        ec = p.inputs.get('Emission Color') or p.inputs.get('Emission'); es = p.inputs.get('Emission Strength')
        emitted[mn] = (tuple(ec.default_value), es.default_value if es else None)
        ec.default_value = tuple(D.materials[mn].diffuse_color)
        if es: es.default_value = float(st)
    saved = {}
    for on, deg in v.get('set_rz', {}).items():
        ob = D.objects[on]; saved[on] = ob.rotation_euler.z; ob.rotation_euler.z = math.radians(deg)
    bpy.context.view_layer.update()
    C, T, U = Vector(v['cam']), Vector(v['target']), Vector(v.get('up', (0, 0, 1)))
    d = (T - C).normalized(); r = d.cross(U).normalized(); y = r.cross(d).normalized()
    cam.matrix_world = Matrix.Translation(C) @ Matrix((r, y, -d)).transposed().to_4x4()
    cd.angle = math.radians(v.get('fov', 60))
    az, el = v.get('sun', (200, 45)); sd.energy = float(v.get('sun_w', 3.0)); sun.hide_render = sd.energy <= 0
    sun.rotation_euler = Euler((math.radians(90 - el), 0.0, math.radians(az + 90)), 'XYZ')
    if v.get('area'):
        (p, t, w) = v['area']; area.location = p; area.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); ad.energy = float(w); area.hide_render = False
    else: area.hide_render = True
    if v.get('point'):
        p, w, col, rad = v['point']; pt.location = p; pd.energy = float(w); pd.color = col; pd.shadow_soft_size = float(rad); pt.hide_render = False
    else: pt.hide_render = True
    if bg: bg.inputs['Strength'].default_value = float(v.get('world', 0.6))
    sc.render.resolution_x, sc.render.resolution_y = v.get('W', 2000), v.get('H', 1100)
    sc.eevee.taa_render_samples = int(v.get('samples', 64))
    sc.render.filepath = os.path.join(OUT, vn + '.png'); bpy.ops.render.render(write_still=True)
    for n in hid: D.objects[n].hide_render = False
    for n in shown: D.objects[n].hide_render = True
    for mn, (c0, s0) in emitted.items():
        p = principled(D.materials[mn]); ec = p.inputs.get('Emission Color') or p.inputs.get('Emission'); ec.default_value = c0
        if s0 is not None: p.inputs['Emission Strength'].default_value = s0
    for on, z in saved.items(): D.objects[on].rotation_euler.z = z
    print('VIEW', vn, 'hidden', len(hid), 'shown', len(shown))
print('VIEW_REND_DONE')
