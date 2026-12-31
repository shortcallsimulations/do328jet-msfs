# Exterior audit r1 (2026-11-12, the author: "do an exterior audit and clean up any stray geometry"), BACKGROUND, read-only (never saves).
# Per rendered exterior object (collections EXT*), evaluated mesh at frame 0, world space:
#   islands (by topology): crumbs (<= 6 faces and < 1 cm2) and floaters (> 5 cm from the object's largest island, < 5 % of its area),
#   loose verts / edges, degenerate faces, duplicate faces (same corner positions), z-fight pairs between objects (coplanar overlap).
#   blender -b <main> --python ext_audit_bl.py -- <out.json>
import bpy, bmesh, sys, json, time
import numpy as np
from mathutils.kdtree import KDTree
OUT = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
def ext(o):
    return any(c.name.startswith('EXT') for c in o.users_collection)
R = {'t0': time.strftime('%H:%M:%S'), 'file': bpy.data.filepath, 'objects': 0, 'crumbs': [], 'floaters': [], 'loose': [], 'degenerate': [], 'dup_faces': [], 'zfight': []}
CEN = []; NRM = []; AR = []; OWN = []; names = []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or not ext(o): continue
    try: me = o.evaluated_get(dg).to_mesh()
    except Exception: continue
    if me is None: continue
    M = o.matrix_world; R['objects'] += 1; oi = len(names); names.append(o.name)
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(M); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    lv = [v for v in bm.verts if not v.link_edges]; le = [e for e in bm.edges if not e.link_faces]
    if lv or le: R['loose'].append([o.name, len(lv), len(le)])
    if not bm.faces: bm.free(); o.evaluated_get(dg).to_mesh_clear(); continue
    fa = np.array([f.calc_area() for f in bm.faces]); fc = np.array([tuple(f.calc_center_median()) for f in bm.faces]); fn = np.array([tuple(f.normal) for f in bm.faces])
    deg = int((fa < 1e-8).sum())
    if deg: R['degenerate'].append([o.name, deg])
    # duplicate faces
    keys = {}
    for f in bm.faces:
        k = tuple(sorted(tuple(round(c * 1e4) for c in v.co) for v in f.verts)); keys[k] = keys.get(k, 0) + 1
    nd = sum(c - 1 for c in keys.values() if c > 1)
    if nd: R['dup_faces'].append([o.name, nd])
    # islands
    lab = np.full(len(bm.faces), -1); nl = 0
    for f in bm.faces:
        if lab[f.index] >= 0: continue
        st = [f]; lab[f.index] = nl
        while st:
            g = st.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if lab[h.index] < 0: lab[h.index] = nl; st.append(h)
        nl += 1
    if nl > 1:
        ia = np.bincount(lab, weights=fa, minlength=nl); ic = np.bincount(lab, minlength=nl); big = int(np.argmax(ia))
        kd = KDTree(int((lab == big).sum()))
        for k, i in enumerate(np.nonzero(lab == big)[0]): kd.insert(fc[i], k)
        kd.balance(); tot = ia.sum()
        for c in range(nl):
            if c == big: continue
            m = np.nonzero(lab == c)[0]; d = min(kd.find(fc[i])[2] for i in m[:200])
            row = [o.name, int(ic[c]), round(float(ia[c]) * 1e4, 3), round(float(d), 4), [round(x, 3) for x in fc[m].mean(0)]]
            if ic[c] <= 6 and ia[c] < 1e-4: R['crumbs'].append(row)
            elif d > 0.05 and ia[c] < 0.05 * tot: R['floaters'].append(row)
    CEN.append(fc); NRM.append(fn); AR.append(fa); OWN.append(np.full(len(fa), oi))
    bm.free(); o.evaluated_get(dg).to_mesh_clear()
C = np.concatenate(CEN); Nn = np.concatenate(NRM); A = np.concatenate(AR); W = np.concatenate(OWN)
kd = KDTree(len(C))
for i, c in enumerate(C): kd.insert(c, i)
kd.balance(); zf = {}
big = np.nonzero(A > 1e-6)[0]
for i in big:
    for (co, j, d) in kd.find_range(C[i], 0.0006):
        if j <= i or W[j] == W[i] or A[j] <= 1e-6: continue
        if abs(float(np.dot(Nn[i], Nn[j]))) < 0.98 or abs(float(np.dot(C[j] - C[i], Nn[i]))) > 3e-4: continue
        k = tuple(sorted((names[W[i]], names[W[j]]))); e = zf.setdefault(k, [0, 0.0, [round(x, 3) for x in C[i]]]); e[0] += 1; e[1] += float(A[i])
R['zfight'] = sorted([[k[0], k[1], v[0], round(v[1] * 1e4, 2), v[2]] for k, v in zf.items()], key=lambda r: -r[3])
R['crumbs'].sort(key=lambda r: r[0]); R['floaters'].sort(key=lambda r: -r[3])
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT, 'w'), indent=1); print('AUDIT_DONE', R['objects'])
