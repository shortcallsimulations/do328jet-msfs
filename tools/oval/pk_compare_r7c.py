# Wing-underside pass: BEFORE / AFTER textured Cycles renders on the paint-kit model r2 (= deployed LOD00 shell + shipped maps).
# Same lighting and cameras as pk_views.py (views in MAIN coordinates; PK = main + (0, -9.885, -2.5)).  Read-only on the PK file.
#   before: the PK file as it is (deployed look)
#   after : WNG/NAC NORM + COMP images re-pointed to the candidate maps dir, and the new objects of the candidate .blend appended
#           (moved by OFF, given the PK's WINGS / NACELLES material (PK_Wings / PK_Nacelles; image nodes may sit in node groups),
#           UV layer renamed to the one that material reads - UV_Livery on the PK hosts)
#   blender -b --factory-startup <pk.blend> --python pk_compare_r7.py -- <views.json> <out dir> <samples> <before|after> [<maps dir> <cand.blend> [<oval cand.blend>]]
# r7 (v1.98 ovals): with <oval cand.blend> the PK's old oval panels (PYL_Details islands inside the old panel boxes of DO328JET_Nacelles) are
# deleted and the candidate's PYL_Details_L / _R appended (M_NacPaint slot -> the PK nacelles material, M_Alu / M_Dark -> plain stand-ins).
import bpy, sys, json, os, math
from mathutils import Vector, Matrix, Quaternion
a = sys.argv[sys.argv.index('--') + 1:]; VJ, OUT, SAMP, MODE = a[0], a[1], int(a[2]), a[3]
MAPS = a[4] if len(a) > 4 else None; CAND = a[5] if len(a) > 5 else None; OVC = a[6] if len(a) > 6 else None
os.makedirs(OUT, exist_ok=True)
OFF = Vector((0.0, -9.885, -2.5))
R = {'mode': MODE, 'swapped': [], 'appended': [], 'problems': []}
sc = bpy.data.scenes[0]
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name not in sc.collection.objects and 'Glass' not in o.name:
        sc.collection.objects.link(o)
def tree_nodes(nt, seen=None):
    seen = seen if seen is not None else set()
    if nt is None or nt.name in seen: return []
    seen.add(nt.name); out = []
    for n in nt.nodes:
        out.append(n)
        if n.type == 'GROUP' and n.node_tree: out += tree_nodes(n.node_tree, seen)
    return out
def mat_images(m):
    if not m or not m.node_tree: return []
    return [n.image for n in tree_nodes(m.node_tree) if n.type == 'TEX_IMAGE' and n.image]
def mat_uvmap(m):
    for n in tree_nodes(m.node_tree):
        if n.type == 'UVMAP' and n.uv_map: return n.uv_map
        if n.type == 'NORMAL_MAP' and n.uv_map: return n.uv_map
    return None
import re
def bname(i): return re.split(r'[\\/]', i.filepath or i.name)[-1]   # NOT os.path.basename: '//textures\x.png' parses as a UNC share on Windows
R['materials'] = {m.name: [bname(i) for i in mat_images(m)] for m in bpy.data.materials}
# MSFS emulation for the review renders (both modes, so before / after stay comparable): the PK preview material feeds the DirectX
# normal map straight into an (OpenGL) Normal Map node and ignores the AO channel.  Here: green flipped (1 - G) before the Normal Map
# node, and Base Color multiplied by COMP R (AO) - under the wing nearly all light is ambient, which is what MSFS darkens with AO.
R['emu'] = []
for m in bpy.data.materials:
    if not m.name.startswith('PK_') or not m.node_tree: continue
    nt = m.node_tree; L = nt.links
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); nm = next((n for n in nt.nodes if n.type == 'NORMAL_MAP'), None)
    sep = next((n for n in nt.nodes if n.type == 'SEPARATE_COLOR'), None)
    if not (bsdf and nm and sep): continue
    lk = next((l for l in L if l.to_node == nm and l.to_socket.name == 'Color'), None)
    if lk:
        src = lk.from_socket; L.remove(lk)
        s2 = nt.nodes.new('ShaderNodeSeparateColor'); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        c2 = nt.nodes.new('ShaderNodeCombineColor')
        L.new(src, s2.inputs['Color']); L.new(s2.outputs['Red'], c2.inputs['Red']); L.new(s2.outputs['Green'], inv.inputs[1]); L.new(inv.outputs[0], c2.inputs['Green'])
        L.new(s2.outputs['Blue'], c2.inputs['Blue']); L.new(c2.outputs['Color'], nm.inputs['Color'])
    lb = next((l for l in L if l.to_node == bsdf and l.to_socket.name == 'Base Color'), None)
    if lb:
        src = lb.from_socket; L.remove(lb)
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
        sock = lambda col, ident: next(s for s in col if s.identifier == ident)   # Mix has float / vector / colour sockets of the same name
        L.new(src, sock(mul.inputs, 'A_Color')); L.new(sep.outputs['Red'], sock(mul.inputs, 'B_Color'))
        L.new(sock(mul.outputs, 'Result_Color'), bsdf.inputs['Base Color'])
    R['emu'].append(m.name)
if MODE == 'after':
    for im in bpy.data.images:
        b = bname(im).upper()
        for k in ('DO328_WNG_NORM', 'DO328_WNG_COMP', 'DO328_NAC_NORM', 'DO328_NAC_COMP', 'DO328_NAC_ALBD'):
            if b.startswith(k):
                np_ = os.path.join(MAPS, k + '.PNG') if k != 'DO328_NAC_ALBD' else os.path.join(MAPS, 'albd_base', k + '.PNG')
                if k == 'DO328_NAC_ALBD' and not os.path.exists(np_): continue
                if not os.path.exists(np_): R['problems'].append('missing ' + np_); continue
                cs = im.colorspace_settings.name; im.filepath = np_; im.reload(); im.colorspace_settings.name = cs
                R['swapped'].append((im.name, np_, im.colorspace_settings.name, list(im.size)))
    def set_mat(key, host):
        for m in bpy.data.materials:
            if any(key in bname(i).upper() for i in mat_images(m)): return m
        h = bpy.data.objects.get(host)   # fallback: the PK host object's material (PK_Wings / PK_Nacelles)
        return h.material_slots[0].material if h and h.material_slots else None
    mw, mn = set_mat('DO328_WNG_ALBD', 'DO328JET_Wings'), set_mat('DO328_NAC_ALBD', 'DO328JET_Nacelles')
    R['set_mats'] = [mw.name if mw else None, mn.name if mn else None]
    if not (mw and mn): raise RuntimeError('PK set materials not found')
    want = ['WING_LowerFittings_L', 'WING_LowerFittings_R', 'PYL_DrainMast_L', 'PYL_DrainMast_R']
    with bpy.data.libraries.load(CAND, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in want]
    for o in dst.objects:
        if o is None: continue
        sc.collection.objects.link(o)
        o.parent = None; o.matrix_world = Matrix.Translation(OFF) @ o.matrix_world
        m = mw if o.name.startswith('WING_') else mn
        o.data.materials.clear(); o.data.materials.append(m)
        uvn = mat_uvmap(m)
        if not uvn:   # the material reads the active render UV: use the PK host's name
            host = next((h for h in bpy.data.objects if h.type == 'MESH' and h.data.uv_layers and m.name in [s.material.name for s in h.material_slots if s.material]), None)
            uvn = next((u.name for u in host.data.uv_layers if u.active_render), host.data.uv_layers[0].name) if host else None
        if uvn and o.data.uv_layers: o.data.uv_layers[0].name = uvn
        R['appended'].append({'n': o.name, 'mat': m.name if m else None, 'uv': uvn})
    if len(R['appended']) != 4: R['problems'].append('appended %d of 4' % len(R['appended']))
    if OVC:
        import bmesh
        host = bpy.data.objects['DO328JET_Nacelles']; mwh = host.matrix_world; inv = mwh.inverted()
        BOX = [(8.425, 8.68), (9.245, 9.50), (9.555, 9.805)]
        def inbox(w): return 3.385 <= abs(w.x) <= 3.725 and 3.44 <= w.z - OFF.z <= 3.69 and any(lo <= w.y - OFF.y <= hi for lo, hi in BOX)
        bm = bmesh.new(); bm.from_mesh(host.data); bm.verts.ensure_lookup_table()
        cand = {v.index for v in bm.verts if inbox(mwh @ v.co)}
        seen = set(); kill = []
        for i in cand:
            if i in seen: continue
            st = [bm.verts[i]]; comp = []; seen.add(i); outside = False
            while st:
                x = st.pop(); comp.append(x)
                for e in x.link_edges:
                    y = e.other_vert(x)
                    if y.index not in cand: outside = True; continue
                    if y.index not in seen: seen.add(y.index); st.append(y)
            if not outside: kill += comp
        R['oval_old_removed_verts'] = len(kill)
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(host.data); bm.free()
        with bpy.data.libraries.load(OVC, link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n in ('PYL_Details_L', 'PYL_Details_R')]
        alu = bpy.data.materials.new('r7_alu'); alu.use_nodes = True; b = alu.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (0.62, 0.63, 0.65, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.35
        drk = bpy.data.materials.new('r7_dark'); drk.use_nodes = True; b = drk.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (0.025, 0.025, 0.028, 1); b.inputs['Roughness'].default_value = 0.6
        uvn = mat_uvmap(mn)
        if not uvn:
            hh = next((h for h in bpy.data.objects if h.type == 'MESH' and h.data.uv_layers and mn.name in [s.material.name for s in h.material_slots if s.material]), None)
            uvn = next((u.name for u in hh.data.uv_layers if u.active_render), hh.data.uv_layers[0].name) if hh else None
        for o in dst.objects:
            if o is None: continue
            sc.collection.objects.link(o); o.parent = None; o.matrix_world = Matrix.Translation(OFF) @ o.matrix_world
            names = [m.name if m else '' for m in o.data.materials]
            for i, nm in enumerate(names):
                o.data.materials[i] = mn          # r7b: every slot on the PK nacelles material, as the PK's own old panels (template UVs)
            if uvn and o.data.uv_layers: o.data.uv_layers[0].name = uvn
            R['appended'].append({'n': o.name, 'mats': [m.name for m in o.data.materials], 'uv': uvn})
    if len(R['swapped']) not in (4, 5): raise RuntimeError('swapped %d maps: %r' % (len(R['swapped']), R['swapped']))
# scene: ground, sky, sun, camera (identical to pk_views.py)
me = bpy.data.meshes.new('wu_ground'); s = 200.0; z = 0.56 - 2.5
me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)])
g = bpy.data.objects.new('wu_ground', me); sc.collection.objects.link(g)
gm = bpy.data.materials.new('wu_ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.10, 0.10, 0.10, 1); gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
me.materials.append(gm)
V = json.load(open(VJ))
w = bpy.data.worlds.new('wu_world'); sc.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); bg = nt.nodes['Background']; nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.22
try: sky.sky_type = 'NISHITA'
except Exception: pass
sun = bpy.data.lights.new('wu_sun', 'SUN'); sun.energy = 2.2; sun.angle = math.radians(1.0)
so = bpy.data.objects.new('wu_sun', sun); sc.collection.objects.link(so)
cam = bpy.data.cameras.new('wu_cam'); co = bpy.data.objects.new('wu_cam', cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.seed = 7
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'HIP'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: R['problems'].append('GPU setup %s' % e)
sc.view_settings.exposure = -0.3
sc.view_settings.view_transform = 'AgX' if 'AgX' in [x.identifier for x in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
done = []
for v in V:
    eye = Vector(v['eye']) + OFF; tgt = Vector(v['tgt']) + OFF
    co.location = eye; d = (tgt - eye).normalized()
    co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    if v.get('roll'): co.rotation_quaternion = co.rotation_quaternion @ Quaternion((0, 0, 1), math.radians(v['roll']))
    cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36.0; cam.lens = 18.0 / math.tan(math.radians(v.get('hfov', 70)) / 2)
    cam.clip_start = 0.05; cam.clip_end = 500
    sc.render.resolution_x, sc.render.resolution_y = v.get('res', [1600, 1200]); sc.render.resolution_percentage = 100
    el, az = v.get('sun', [35, 120]); so.rotation_euler = (math.radians(90 - el), 0, math.radians(az))
    sc.render.filepath = os.path.join(OUT, v['name'] + '.png'); sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True); done.append(v['name']); print('VIEW', v['name'], flush=True)
    R['done'] = done; json.dump(R, open(os.path.join(OUT, '_compare.json'), 'w'), indent=1)
R['done'] = done; R['finished'] = True
json.dump(R, open(os.path.join(OUT, '_compare.json'), 'w'), indent=1)
