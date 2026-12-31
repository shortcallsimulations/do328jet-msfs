# Exterior audit r2 (2026-11-12): floating islands = islands (by topology, per rendered exterior object, frame 0, world) whose
# vertices are all > 15 mm from any vertex of any OTHER island / object. Plus per-island details for the r1 crumbs on WING_Main.
#   blender -b <main> --python ext_audit_r2.py -- <out.json>
import bpy, bmesh, sys, json, time
import numpy as np
from mathutils.kdtree import KDTree
OUT = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
def ext(o): return any(c.name.startswith('EXT') for c in o.users_collection)
V = []; LAB = []; ISL = []; t0 = time.time()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or not ext(o): continue
    me = o.evaluated_get(dg).to_mesh()
    if me is None or not len(me.polygons): o.evaluated_get(dg).to_mesh_clear(); continue
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); bm.verts.ensure_lookup_table()
    lab = [-1] * len(bm.verts); nl = 0
    for v in bm.verts:
        if lab[v.index] >= 0 or not v.link_faces: continue
        st = [v]; lab[v.index] = nl
        while st:
            w = st.pop()
            for e in w.link_edges:
                u = e.other_vert(w)
                if lab[u.index] < 0: lab[u.index] = nl; st.append(u)
        nl += 1
    fa = {}
    for f in bm.faces: fa[lab[f.verts[0].index]] = fa.get(lab[f.verts[0].index], 0.0) + f.calc_area()
    tot = sum(fa.values()) or 1.0
    for i in range(nl):
        ISL.append((o.name, i, fa.get(i, 0.0), tot))
    base = len(ISL) - nl
    for v in bm.verts:
        if lab[v.index] >= 0: V.append(tuple(v.co)); LAB.append(base + lab[v.index])
    bm.free(); o.evaluated_get(dg).to_mesh_clear()
V = np.array(V); LAB = np.array(LAB)
kd = KDTree(len(V))
for i, c in enumerate(V): kd.insert(c, i)
kd.balance()
R = {'t_build': round(time.time() - t0, 1), 'islands': len(ISL), 'verts': len(V), 'floating': []}
order = np.argsort(LAB, kind='stable'); starts = np.searchsorted(LAB[order], np.arange(len(ISL)))
ends = np.r_[starts[1:], len(V)]
for k, (on, i, a, tot) in enumerate(ISL):
    idx = order[starts[k]:ends[k]]
    if len(idx) == 0: continue
    smp = idx if len(idx) <= 40 else idx[np.linspace(0, len(idx) - 1, 40).astype(int)]
    dmin = 9.0
    for j in smp:
        for (co, jj, d) in kd.find_n(V[j], 24):
            if LAB[jj] != k: dmin = min(dmin, d); break
        else:
            r = kd.find_range(V[j], 0.015)
            if any(LAB[jj] != k for (_, jj, _) in r): dmin = min(dmin, 0.0)
        if dmin < 0.015: break
    if dmin >= 0.015:
        R['floating'].append([on, int(i), round(a * 1e4, 2), round(a / tot, 4), round(float(dmin), 3), [round(x, 3) for x in V[idx].mean(0)], int(len(idx))])
R['floating'].sort(key=lambda r: -r[4]); R['t'] = round(time.time() - t0, 1)
json.dump(R, open(OUT, 'w'), indent=1); print('AUDIT2_DONE', len(R['floating']))
