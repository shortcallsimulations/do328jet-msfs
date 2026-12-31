"""sq_gsstitch.py (BACKGROUND): v1.53 step g - the navy glareshield end faces (CKPT_GSEnd5_Face_L/R) made ONE surface.
the author (2026-11-11): "it'd probably just be worth it to build as one surface".  The coaming r6 face is two triangle patches (inboard |x|
0.47-0.562, outboard 0.562-0.645 with the rounded nose) whose edges along |x| ~0.562 do not share vertices (T-gaps up to 2.7 mm) -> a
crack + a shading break = the vertical seam line in the sim.  (A grid re-sampling, sq_gsrebuild.py, was tried first and rejected:
sawtooth where the face folds.)  Here the shape is kept exactly: the two seam boundary chains are zipped with thin triangles, near-
coincident seam vertices (< 0.1 mm) merged, degenerate faces dissolved -> one connected surface, continuous smooth normals.
usage: blender -b <in.blend> --factory-startup --python sq_gsstitch.py -- <out.blend> <report.json>"""
import bpy, bmesh, sys, json, hashlib
from mathutils import Vector, kdtree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
D = bpy.data; vl = bpy.context.view_layer
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'src': D.filepath, 'src_md5': md5(D.filepath)}
def comps(bm):
    comp = {}; cid = 0
    for f in bm.faces:
        if f in comp: continue
        st = [f]; comp[f] = cid
        while st:
            g = st.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if h not in comp: comp[h] = cid; st.append(h)
        cid += 1
    return comp, cid
for side in 'LR':
    o = D.objects['CKPT_GSEnd5_Face_' + side]
    if o.data.users > 1: o.data = o.data.copy()
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    comp, nc = comps(bm)
    if nc != 2: R[side] = {'skip': 'components %d' % nc}; bm.free(); continue
    vc = {}
    for f, c in comp.items():
        for v in f.verts: vc.setdefault(v, set()).add(c)
    bnd = {c: [v for v in bm.verts if vc.get(v) == {c} and any(e.is_boundary for e in v.link_edges)] for c in (0, 1)}
    kds = {}
    for c in (0, 1):
        kd = kdtree.KDTree(len(bnd[c]))
        for i, v in enumerate(bnd[c]): kd.insert(v.co, i)
        kd.balance(); kds[c] = kd
    from mathutils.geometry import intersect_point_line
    bedges = {c: [e for e in bm.edges if e.is_boundary and all(vc.get(v) == {c} for v in e.verts)] for c in (0, 1)}
    def dseg(p, c):
        best = 9.0
        for e in bedges[c]:
            a_, b_ = e.verts[0].co, e.verts[1].co; q, t = intersect_point_line(p, a_, b_)
            if t < 0: q = a_
            elif t > 1: q = b_
            best = min(best, (p - q).length)
        return best
    seam = {c: set(v for v in bnd[c] if dseg(v.co, 1 - c) < 0.0035) for c in (0, 1)}
    def chain(c):
        S_ = seam[c]; adj = {v: [e.other_vert(v) for e in v.link_edges if e.is_boundary and e.other_vert(v) in S_] for v in S_}
        seen = set(); best = []
        for v0 in S_:
            if v0 in seen: continue
            # component of the seam subgraph
            compv = []; st = [v0]; seen.add(v0)
            while st:
                u = st.pop(); compv.append(u)
                for w in adj[u]:
                    if w not in seen: seen.add(w); st.append(w)
            ends = [u for u in compv if len(adj[u]) <= 1] or [compv[0]]
            start = min(ends, key=lambda u: u.co.z)
            path = [start]; prev = None; cur = start
            while True:
                nxt = [w for w in adj[cur] if w is not prev and w not in path]
                if not nxt: break
                prev, cur = cur, nxt[0]; path.append(cur)
            if len(path) > len(best): best = path
        return best
    A = chain(0); B = chain(1)
    rep = {'seam_verts': [len(seam[0]), len(seam[1])], 'chains': [len(A), len(B)]}
    if len(A) < 3 or len(B) < 3: R[side] = rep | {'skip': 'short chains'}; bm.free(); continue
    if (A[0].co - B[0].co).length + (A[-1].co - B[-1].co).length > (A[0].co - B[-1].co).length + (A[-1].co - B[0].co).length: B = B[::-1]
    # zipper
    i = j = 0; tris = []
    while i < len(A) - 1 or j < len(B) - 1:
        if i == len(A) - 1: tris.append((A[i], B[j], B[j + 1])); j += 1; continue
        if j == len(B) - 1: tris.append((A[i], B[j], A[i + 1])); i += 1; continue
        if (A[i + 1].co - B[j].co).length < (A[i].co - B[j + 1].co).length: tris.append((A[i], B[j], A[i + 1])); i += 1
        else: tris.append((A[i], B[j], B[j + 1])); j += 1
    made = 0
    for t in tris:
        if len({t[0], t[1], t[2]}) < 3: continue
        try:
            f = bm.faces.new(t)
        except ValueError:
            continue
        f.normal_update()
        ref = (sum((g.normal for v in t for g in v.link_faces if g is not f), Vector()))
        if ref.length > 0 and f.normal.dot(ref) < 0: f.normal_flip()
        f.smooth = True; f.material_index = t[0].link_faces[0].material_index if t[0].link_faces else 0
        made += 1
    rep['zipper_tris'] = made
    sv = [v for v in A + B if v.is_valid]
    bmesh.ops.remove_doubles(bm, verts=sv, dist=0.0001)
    bmesh.ops.dissolve_degenerate(bm, dist=0.000001, edges=bm.edges[:])
    bm.normal_update()
    comp2, nc2 = comps(bm)
    rep['components_after'] = nc2; rep['boundary_edges_after'] = sum(1 for e in bm.edges if e.is_boundary)
    rep['nonmanifold_after'] = sum(1 for e in bm.edges if len(e.link_faces) > 2); rep['faces_after'] = len(bm.faces)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    for p in o.data.polygons: p.use_smooth = True
    o['detail_v153g'] = 'v1.53 (2026-11-11) step g: the two patches zipped along |x| ~0.562 into one surface (no seam line); shape unchanged'
    R[side] = rep
vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = md5(OUT)
json.dump(R, open(REP, 'w'), indent=1); print('SQ_GSSTITCH', json.dumps(R))
