"""sq_ext.py (BACKGROUND): v1.53 step c - two exterior fixes.
 1. Wing-body fairing lip ("black line above the windows"): FUS_DorsalQuad is a closed shell straddling the fuselage skin; along its lower
    edge (STA 4.1-13.9, WL 3.2-3.6, both sides) the outer surface ends 4-9 mm proud of the skin, so its downward-facing rim shows as a dark
    line.  The outer surface's last row (vertices s > 0.3 mm outside the skin with an edge to a vertex inside it) is moved along the skin
    normal to 1.5 mm INSIDE the skin -> the fairing now meets the fuselage on a clean intersection line, the rim is hidden.
 2. Hydraulic / O2 / LP-air service doors (dotted outlines): the doors' inner faces lie on their bay jambs (same-facing, < 0.2 mm) and
    z-fight in the door seams.  Jamb vertices within 0.6 mm of their door's surface (parallel normals) are moved 1.0 mm along the jamb
    normal (deeper into the bay).
usage: blender -b <in.blend> --factory-startup --python sq_ext.py -- <out.blend> <report.json>"""
import bpy, bmesh, sys, json, hashlib
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]; NOFAIR = len(a) > 2 and a[2] == 'nofairing'
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'src': D.filepath, 'src_md5': md5(D.filepath)}
def wbm(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); oe.to_mesh_clear(); bm.normal_update(); return bm
fus = wbm(D.objects['FUS_Fuselage']); TF = BVHTree.FromBMesh(fus)
# ---- 1. fairing lip (skipped with 'nofairing': the dark line is the painted lower-edge joint in the fuselage textures) ----
o = D.objects['FUS_DorsalQuad']
if o.modifiers: R['warn_mods'] = [m.type for m in o.modifiers]
if o.data.users > 1: o.data = o.data.copy()
M = o.matrix_world; Mi = M.inverted()
bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
S = {}; NRM = {}
for v in bm.verts:
    p = M @ v.co
    if abs(p.x) < 0.4: continue
    loc, n, i, d = TF.find_nearest(p, 0.05)
    if loc is None: continue
    S[v.index] = (p - loc).dot(n); NRM[v.index] = (loc, n)
mv = []
for v in bm.verts:
    s = S.get(v.index)
    if s is None or not (0.0003 < s < 0.025): continue
    if any(S.get(e.other_vert(v).index, 1.0) < 0 for e in v.link_edges): mv.append((v, s))
if NOFAIR: mv = []
for v, s in mv:
    p = M @ v.co; loc, n = NRM[v.index]
    v.co = Mi @ (p - (s + 0.0015) * n)
bm.to_mesh(o.data); bm.free(); o.data.update()
if not NOFAIR: o['detail_v153c'] = 'v1.53 (2026-11-11) step c: lower-edge row of the outer surface pulled 1.5 mm inside the fuselage (no dark lip line above the windows)'
sv = np.array([s for v, s in mv]) if mv else np.zeros(1)
R['fairing'] = {'verts_moved': len(mv), 's_mm_before_pct': [round(float(np.percentile(sv, q)) * 1000, 1) for q in (5, 50, 95)]}
# ---- 2. door jambs ----
PAIRS = [('DOOR_HydA_L', 'BAY_HydA_Jamb'), ('DOOR_HydB_R', 'BAY_HydB_Jamb'), ('DOOR_O2Bottle_R', 'BAY_O2_Jamb'), ('DOOR_O2Service_R', 'BAY_O2_Jamb'), ('DOOR_LPAir_R', 'BAY_LPAir_Jamb')]
R['jambs'] = {}
done = {}
for dn, jn in PAIRS:
    do, jo = D.objects.get(dn), D.objects.get(jn)
    if do is None or jo is None: R['jambs'][dn] = 'missing'; continue
    dbm = wbm(do); TD = BVHTree.FromBMesh(dbm); dbm.free()
    if jo.data.users > 1: jo.data = jo.data.copy()
    Mj = jo.matrix_world; Mji = Mj.inverted(); N3 = Mj.inverted().transposed().to_3x3()
    bm = bmesh.new(); bm.from_mesh(jo.data); bm.normal_update(); n = 0
    for v in bm.verts:
        if done.get((jn, v.index)): continue
        p = Mj @ v.co; nv = (N3 @ v.normal).normalized()
        loc, nb, i, d = TD.find_nearest(p, 0.0006)
        if loc is None or abs(nv.dot(nb)) < 0.9: continue
        v.co = Mji @ (p + nv * 0.0010); done[(jn, v.index)] = True; n += 1
    bm.to_mesh(jo.data); bm.free(); jo.data.update()
    jo['detail_v153c'] = 'v1.53 (2026-11-11) step c: faces under the closed door moved 1 mm into the bay (no z-fighting in the door seam)'
    R['jambs'][dn] = n
vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = md5(OUT)
json.dump(R, open(REP, 'w'), indent=1); print('SQ_EXT', json.dumps(R))
