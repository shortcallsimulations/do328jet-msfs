"""sq_gsweld.py (BACKGROUND): v1.53 step g - the navy glareshield end faces (CKPT_GSEnd5_Face_L/R) welded into ONE surface.
the author (2026-11-11): "it'd probably just be worth it to build as one surface".  The coaming r6 face is two triangle patches (inboard |x|
0.47-0.562, outboard 0.562-0.645 with the nose) meeting along |x| ~0.562 with T-junctions (most seam vertices lie ON the other patch's
edges) and a few 1-3 mm gaps -> crack + shading break = the vertical seam line in the sim.  (Tried first and rejected: grid re-sampling -
sawtooth where the face folds; chain zipper - the seam chains are broken by notches.)  Here, shape kept exactly:
  1. every seam vertex (boundary vertex within 3.5 mm of the other patch's boundary) is snapped onto the other patch's nearest boundary
     edge, which is split there (or onto its end vertex within 0.15 mm), and welded -> shared vertices along the seam;
  2. small leftover holes along the seam (loops of <= 12 boundary edges within 6 mm of |x| 0.562) are filled;
  3. faces with more than 3 corners triangulated, smooth shading.
usage: blender -b <in.blend> --factory-startup --python sq_gsweld.py -- <out.blend> <report.json>"""
import bpy, bmesh, sys, json, hashlib
from mathutils import Vector
from mathutils.geometry import intersect_point_line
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
    bm = bmesh.new(); bm.from_mesh(o.data)
    comp, nc = comps(bm)
    rep = {'components_before': nc, 'boundary_before': sum(1 for e in bm.edges if e.is_boundary)}
    if nc != 2: R[side] = rep | {'skip': True}; bm.free(); continue
    side_of = {}
    for f, c in comp.items():
        for v in f.verts: side_of.setdefault(v, set()).add(c)
    def bedges(c): return [e for e in bm.edges if e.is_boundary and all(side_of.get(v) == {c} for v in e.verts)]
    def nearest_edge(p, c):
        best = (9.0, None, None, None)
        for e in bedges(c):
            a_, b_ = e.verts[0].co, e.verts[1].co; q, t = intersect_point_line(p, a_, b_)
            t = min(max(t, 0.0), 1.0); q = a_.lerp(b_, t); d = (p - q).length
            if d < best[0]: best = (d, e, t, q)
        return best
    tmap = {}; nsplit = 0; nsnap = 0
    for c in (1, 0):
        cand = [v for e in bedges(c) for v in e.verts]
        cand = list(dict.fromkeys(cand))
        for v in cand:
            if v in tmap or not v.is_valid: continue
            d, e, t, q = nearest_edge(v.co, 1 - c)
            if e is None or d > 0.0035: continue
            a_, b_ = e.verts
            if (q - a_.co).length < 0.00015: tgt = a_
            elif (q - b_.co).length < 0.00015: tgt = b_
            else:
                ne, tgt = bmesh.utils.edge_split(e, a_, t); tgt.co = q; side_of[tgt] = {1 - c}; nsplit += 1
            if tgt in tmap or tgt is v: continue
            tmap[v] = tgt; nsnap += 1
    bmesh.ops.weld_verts(bm, targetmap=tmap)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00002)
    # small holes along the seam
    seam_b = [e for e in bm.edges if e.is_boundary and all(abs(abs(v.co.x) - 0.562) < 0.006 for v in e.verts)]
    filled = bmesh.ops.holes_fill(bm, edges=seam_b, sides=12)['faces']
    big = [f for f in bm.faces if len(f.verts) > 3]
    if big: bmesh.ops.triangulate(bm, faces=big)
    bmesh.ops.dissolve_degenerate(bm, dist=0.000001, edges=bm.edges[:])
    bm.normal_update()
    # keep the original facing (aft): flip any face whose normal disagrees with its neighbours' average
    nflip = 0
    for f in bm.faces:
        nb = Vector()
        for e in f.edges:
            for g in e.link_faces:
                if g is not f: nb += g.normal
        if nb.length > 0 and f.normal.dot(nb) < -0.3 * nb.length: f.normal_flip(); nflip += 1
    comp2, nc2 = comps(bm)
    rep.update({'splits': nsplit, 'welded': nsnap, 'holes_filled': len(filled), 'flipped': nflip, 'components_after': nc2,
                'boundary_after': sum(1 for e in bm.edges if e.is_boundary), 'nonmanifold_after': sum(1 for e in bm.edges if len(e.link_faces) > 2), 'faces_after': len(bm.faces)})
    bm.to_mesh(o.data); bm.free(); o.data.update()
    for p in o.data.polygons: p.use_smooth = True
    o['detail_v153g'] = 'v1.53 (2026-11-11) step g: the two patches welded along |x| ~0.562 into one surface (no seam line); shape unchanged'
    R[side] = rep
vl.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = md5(OUT)
json.dump(R, open(REP, 'w'), indent=1); print('SQ_GSWELD', json.dumps(R))
