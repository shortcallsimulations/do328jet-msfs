# DO328JET v0.85s: CDU key coverage by the power levers (background, REVIEW COPY, read-only - nothing saved).
# For each eye / lever angle: fraction of each CDU key face (5x5 samples on the face toward the eye) hidden behind
#   'whole'  = the lever and every child mesh except the new _Click box (= the old mouse area, CKPT_PED_PWR_<s> node + children)
#   'box'    = the new knob-only CKPT_PED_PWR_<s>_Click boxes
import bpy, bmesh, math, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T = r"C:\dev\do328jet\blender\tools\ck\v085s"
D = bpy.data; dg = bpy.context.evaluated_depsgraph_get
def ob(n): return D.objects.get(n)
def bvh(objs):
    bm = bmesh.new(); d = dg()
    for o in objs:
        oe = o.evaluated_get(d); me = oe.to_mesh(); t = bmesh.new(); t.from_mesh(me); t.transform(o.matrix_world)
        me2 = D.meshes.new('_tmpcov'); t.to_mesh(me2); t.free(); bm.from_mesh(me2); D.meshes.remove(me2); oe.to_mesh_clear()
    b = BVHTree.FromBMesh(bm); bm.free(); return b
def desc(o):
    out = []
    for c in o.children:
        out.append(c); out += desc(c)
    return out
keys = sorted(o.name for o in D.objects if o.name.startswith('CKPT_PED_CDU_') and o.type == 'MESH' and o.get('msfs_node')
              and not o.name.endswith(('_Lit', '_Leg')))
def samples(k, eye):
    bb = [Vector(c) for c in k.bound_box]; lo = Vector([min(c[i] for c in bb) for i in range(3)]); hi = Vector([max(c[i] for c in bb) for i in range(3)])
    ext = hi - lo; ax = min(range(3), key=lambda i: ext[i]); o1, o2 = [i for i in range(3) if i != ax]
    best = None
    for side in (lo[ax], hi[ax]):
        c = (lo + hi) / 2; c[ax] = side; dw = (k.matrix_world @ c - eye).length
        if best is None or dw < best[0]: best = (dw, side)
    pts = []
    for a in range(5):
        for b in range(5):
            p = Vector(lo); p[ax] = best[1]
            p[o1] = lo[o1] + ext[o1] * (0.1 + 0.2 * a); p[o2] = lo[o2] + ext[o2] * (0.1 + 0.2 * b)
            pts.append(k.matrix_world @ p)
    return pts
EYES = {'default_new': Vector((0.466, 4.150, 3.163)), 'default_old': Vector((0.436, 4.150, 3.163)),
        'lean_new': Vector((0.466 - 0.03, 4.150 - 0.15, 3.163 - 0.05)), 'lean_old': Vector((0.436 - 0.03, 4.150 - 0.15, 3.163 - 0.05))}
ANG = [-30.8, -25.0, -20.0, -15.2, -9.2, -5.0, 1.1, 10.0, 20.0, 30.0, 41.3]
R = {'keys': len(keys), 'eyes': {k: list(v) for k, v in EYES.items()}, 'res': {}, 'rec_1841': {}}
LEV = {s: ob('CKPT_PED_PWR_' + s) for s in 'LR'}
r0 = {s: LEV[s].rotation_euler.x for s in 'LR'}
def run(aL, aR):
    LEV['L'].rotation_euler.x = math.radians(aL); LEV['R'].rotation_euler.x = math.radians(aR); bpy.context.view_layer.update()
    whole = [LEV[s] for s in 'LR'] + [c for s in 'LR' for c in desc(LEV[s]) if c.type == 'MESH' and not c.name.endswith('_Click')]
    bw = bvh(whole); bb = bvh([ob('CKPT_PED_PWR_%s_Click' % s) for s in 'LR'])
    out = {}
    for en, eye in EYES.items():
        rw = {}; rb = {}
        for kn in keys:
            pts = samples(ob(kn), eye); nw = nb = 0
            for p in pts:
                d = p - eye; L = d.length; d.normalize()
                if bw.ray_cast(eye, d, L - 0.001)[0] is not None: nw += 1
                if bb.ray_cast(eye, d, L - 0.001)[0] is not None: nb += 1
            if nw: rw[kn.replace('CKPT_PED_CDU_', '')] = round(nw / len(pts), 2)
            if nb: rb[kn.replace('CKPT_PED_CDU_', '')] = round(nb / len(pts), 2)
        out[en] = {'whole': rw, 'box': rb}
    return out
for a in ANG: R['res'][str(a)] = run(a, a)
R['rec_1841'] = run(-15.2, -13.6)      # recorder 18:41: lever 1 79 %, lever 2 77 % (TLA 57 / 56 deg)
for s in 'LR': LEV[s].rotation_euler.x = r0[s]
R['whole_parts'] = sorted(c.name for s in 'LR' for c in desc(LEV[s]))
json.dump(R, open(os.path.join(T, '_v085s_cover.json'), 'w'), indent=1)
print('V085S_COVER_DONE')
