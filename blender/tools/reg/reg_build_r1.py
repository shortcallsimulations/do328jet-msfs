# Exterior sim-painted registration r1 (2026-11-13; the author: rear fuselage both sides, "Option A"; Memphis gets a fixed painted N328SC, TEST stays
# dynamic).  Background on the main file, saves a REVIEW COPY (+ .json with base / new md5 for tools\ck\v112\_v112_swap.py).  Main never saved.
#   blender -b <main.blend> --python reg_build_r1.py -- <out.blend> <plates json> <variant>
# Adds REG_Ext_L / REG_Ext_R to EXT_Fuselage: one plate per side on the rear fuselage (variant A: STA 16.6-19.0, WL 2.56-3.16 = 2.4 x 0.6 m),
# a grid on (STA, WL) whose vertices sit on FUS_Fuselage (BVH ray along -/+X at frame 0) + 4 mm along the skin normal.  Rows are constant WL
# (SDK: fuselage registrations level in flight attitude).  UV 'UVMap' 0..1: u nose -> tail on LH, tail -> nose on RH, so the sim's text reads
# from outside on both sides.  Material DO328_Registration_Ext (white; the exporter turns it into the geometry decal, REG_MAT) = the panel.cfg
# [VPainting02] texture name.  Nothing else changes (checked: object / material counts +2 / +1, every other mesh's vertex count).
import bpy, sys, os, json, hashlib, time, traceback
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, PJ, VAR = a[0], a[1], a[2]; os.makedirs(os.path.dirname(OUT), exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'src': D.filepath, 't0': time.strftime('%H:%M:%S'), 'variant': VAR}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['base_md5'] = md5(D.filepath)
MAT = 'DO328_Registration_Ext'; OFF = 0.004
try:
    pv = json.load(open(PJ))['variants'][VAR]; y0, y1, z0, z1 = pv['y0'], pv['y1'], pv['z0'], pv['z1']; nu, nv = pv.get('nu', 48), pv.get('nv', 8)
    R['plate'] = {'y0': y0, 'y1': y1, 'z0': z0, 'z1': z1, 'nu': nu, 'nv': nv, 'offset_m': OFF}
    if MAT in D.materials or any(n in D.objects for n in ('REG_Ext_L', 'REG_Ext_R')): raise RuntimeError('registration plates exist already')
    n_obj0, n_mat0 = len(D.objects), len(D.materials); vc0 = {o.name: len(o.data.vertices) for o in D.objects if o.type == 'MESH'}
    sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    fus = D.objects['FUS_Fuselage']; fe = fus.evaluated_get(dg); me_e = fe.to_mesh()
    mw = fus.matrix_world; bvh = BVHTree.FromPolygons([mw @ v.co for v in me_e.vertices], [tuple(p.vertices) for p in me_e.polygons])
    fe.to_mesh_clear()
    m = D.materials.new(MAT); m.diffuse_color = (1, 1, 1, 1); m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs: bs.inputs['Base Color'].default_value = (1, 1, 1, 1); bs.inputs['Metallic'].default_value = 0.0; bs.inputs['Roughness'].default_value = 0.1
    col = D.collections['EXT_Fuselage']; R['plates'] = {}
    for side, sx in (('L', 1), ('R', -1)):
        verts, uvs, nrm_x, dist = [], [], [], []
        for j in range(nv + 1):
            for i in range(nu + 1):
                y = y0 + (y1 - y0) * i / nu; z = z0 + (z1 - z0) * j / nv
                loc, nrm, idx, d = bvh.ray_cast(Vector((sx * 4.0, y, z)), Vector((-sx, 0, 0)))
                if loc is None: raise RuntimeError('ray missed FUS_Fuselage at %s y %.3f z %.3f' % (side, y, z))
                nrm = nrm.normalized()
                if nrm.x * sx < 0: nrm = -nrm
                verts.append(tuple(loc + nrm * OFF)); nrm_x.append(nrm.x * sx); dist.append(4.0 - d)
                u = i / nu; uvs.append((u if sx > 0 else 1 - u, j / nv))
        faces = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
        if sx < 0: faces = [f[::-1] for f in faces]
        me = D.meshes.new('REG_Ext_' + side); me.from_pydata(verts, [], faces); me.update()
        ul = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices: ul.data[li].uv = uvs[me.loops[li].vertex_index]
        me.materials.append(m)
        for p in me.polygons: p.use_smooth = True
        ob = D.objects.new('REG_Ext_' + side, me); col.objects.link(ob)
        ob['msfs_registration'] = 'exterior'; ob['reg_ext'] = 'r1 2026-11-13: sim-painted registration plate (reg_build_r1.py, variant %s)' % VAR
        fn = [p.normal for p in me.polygons]
        R['plates'][side] = {'verts': len(verts), 'faces': len(faces), 'skin_x_range': [round(min(v[0] for v in verts), 4), round(max(v[0] for v in verts), 4)],
                             'min_normal_side': round(min(nrm_x), 3), 'outward_faces': sum(1 for n in fn if n.x * sx > 0), 'uv_in_range': all(0 <= c <= 1 for uv in uvs for c in uv)}
        if R['plates'][side]['outward_faces'] != len(faces): raise RuntimeError('plate %s: faces not all facing outward' % side)
    vc1 = {o.name: len(o.data.vertices) for o in D.objects if o.type == 'MESH' and o.name in vc0}
    R['checks'] = {'objects': [n_obj0, len(D.objects)], 'materials': [n_mat0, len(D.materials)], 'other_meshes_identical': vc0 == vc1}
    if len(D.objects) != n_obj0 + 2 or len(D.materials) != n_mat0 + 1 or vc0 != vc1: raise RuntimeError('unexpected changes: %s' % R['checks'])
    sc.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['new_md5'] = md5(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1)
print('REG_BUILD_DONE', R.get('ok'))
