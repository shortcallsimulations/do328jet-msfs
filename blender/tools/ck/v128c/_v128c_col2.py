# DO328JET v1.28c - lower A-post rebuilt as a straight column (the author 2026-10-26: "Deploy and go ahead and rebuild the lower part" + his
# traced photo: the post comes straight down past the glareshield, a flat closeout box under the brow ends against it).
# BACKGROUND on the v1.28 file:  blender -b <IN> --factory-startup --python _v128c_col.py -- <NEW.blend> <IN>
#  Per side (RH = mirror):
#  - CKPT_APost_<s>: bisected at WL 3.02 (lower part removed); each cut edge loop extruded down in 0.02 steps to WL 2.76 along the
#    post's own trend - per vertex slope interpolated across the section between the photo windshield-lip line (dBL, dSTA) = (0.362,
#    -0.770) per -1 WL and the side-window lip (0.470, -0.690).  The lip seal strip continues as seal.  One connected mesh, smooth.
#  - CKPT_WinSill_<s>: the marching-cubes post foot removed (faces with centroid STA < 3.54, or WL > 2.835 and STA < 3.60, |BL| < 0.90);
#    the remaining faces keep their custom normals.
#  - CKPT_PostFootCap_<s>: retired (hide_render, prop 'v128c_retired') - its seat on the foot is gone.
#  Then: candidate saved COMPRESSED (copy), <NEW>.json = {base_md5, new_md5, ok, report}.
import bpy, bmesh, sys, os, json, hashlib, time, traceback
import numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; NEW, IN = a[0], a[1]
CUT, BOT, STEP = 3.02, 2.76, 0.02
SL_WS = np.array([0.362, -0.770]); SL_SD = np.array([0.470, -0.690]); WS_REF = np.array([0.674, 3.529])   # LH, WS lip at WL 3.02
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def chains(edges):
    """order boundary edges (BMEdge list) into vertex chains"""
    adj = {}
    for e in edges:
        a_, b_ = e.verts; adj.setdefault(a_, []).append(b_); adj.setdefault(b_, []).append(a_)
    seen = set(); out = []
    for v0 in adj:
        if v0 in seen or len(adj[v0]) != 1: continue
        ch = [v0]; seen.add(v0); prev = None; cur = v0
        while True:
            nx = [w for w in adj[cur] if w is not prev and w not in seen]
            if not nx: break
            prev, cur = cur, nx[0]; ch.append(cur); seen.add(cur)
        out.append(ch)
    return out
R = {'t0': time.strftime('%H:%M:%S'), 'cand_from': bpy.data.filepath, 'sides': {}}
try:
    D = bpy.data
    for s, sg in (('L', 1.0), ('R', -1.0)):
        rep = {}
        # ---------------------------------------------------------------- post column
        o = D.objects['CKPT_APost_' + s]; me = o.data
        if o.matrix_world != Matrix.Identity(4) or len(o.modifiers) or me.users != 1 or me.has_custom_normals: raise RuntimeError(o.name + ': unexpected state')
        mi_seal = [m.name if m else '' for m in me.materials].index('M_SealRubber')
        bm = bmesh.new(); bm.from_mesh(me)
        res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=(0, 0, CUT), plane_no=(0, 0, 1), clear_inner=True)
        bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
        bnd = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - CUT) < 1e-5 for v in e.verts)]
        chs = chains(bnd); rep['cut_chains'] = [len(c) for c in chs]
        for ch in chs:
            P = np.array([v.co[:] for v in ch]); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]; u = seg / max(seg[-1], 1e-9)
            ref = WS_REF * [sg, 1]
            if np.linalg.norm(P[0, :2] - ref) > np.linalg.norm(P[-1, :2] - ref): ch = ch[::-1]; P = P[::-1]; u = 1 - u[::-1]
            # face material of the cut faces along this chain
            fm = [f.material_index for v in ch for f in v.link_faces]; is_seal = (max(set(fm), key=fm.count) == mi_seal)
            if is_seal: u = np.zeros_like(u)
            slope = (1 - u)[:, None] * SL_WS[None, :] + u[:, None] * SL_SD[None, :]; slope[:, 0] *= sg
            ring = list(ch); base = P.copy(); z = CUT; nsteps = int(round((CUT - BOT) / STEP)); newfaces = []
            ring0_edges = [bm.edges.get((ring[i], ring[i + 1])) for i in range(len(ring) - 1)]
            old_face = {e: [f for f in e.link_faces][0] for e in ring0_edges}
            for k in range(1, nsteps + 1):
                z = CUT - k * STEP
                edges = [bm.edges.get((ring[i], ring[i + 1])) for i in range(len(ring) - 1)]
                ex = bmesh.ops.extrude_edge_only(bm, edges=edges)
                nv = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)]
                # map new verts to ring order via their single link edge to the old ring vert
                newring = []
                for v in ring:
                    cand = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in nv]
                    newring.append(cand[0])
                for i, v in enumerate(newring):
                    v.co = Vector((base[i, 0] + slope[i, 0] * (CUT - z), base[i, 1] + slope[i, 1] * (CUT - z), z))
                for g in ex['geom']:
                    if isinstance(g, bmesh.types.BMFace): g.material_index = mi_seal if is_seal else 0; g.smooth = True; newfaces.append(g)
                ring = newring
            # winding: the first strip must traverse each cut edge opposite to the original face above it
            def dirn(f, e):
                vs = [l.vert for l in f.loops]; i = vs.index(e.verts[0]); return vs[(i + 1) % len(vs)] is e.verts[1]
            agree = 0; disagree = 0
            for e in ring0_edges:
                fo_ = old_face[e]; fn_ = [f for f in e.link_faces if f is not fo_]
                if not fn_: continue
                if dirn(fo_, e) == dirn(fn_[0], e): disagree += 1
                else: agree += 1
            if disagree > agree: bmesh.ops.reverse_faces(bm, faces=newfaces)
            rep.setdefault('winding', []).append((agree, disagree))
        bm.normal_update()
        bm.to_mesh(me); bm.free(); me.update()
        rep['post'] = {'v': len(me.vertices), 'f': len(me.polygons), 'zmin': round(min(v.co.z for v in me.vertices), 4)}
        o['detail_v128c'] = 'Lower A-post v1.28c: cut at WL 3.02 and extruded straight down to 2.76 (tools/ck/v128c/_v128c_col.py)'
        # ---------------------------------------------------------------- sill: post foot removed
        o = D.objects['CKPT_WinSill_' + s]; me = o.data
        if o.matrix_world != Matrix.Identity(4) or len(o.modifiers) or me.users != 1: raise RuntimeError(o.name + ': unexpected state')
        nl = len(me.loops); cn = np.empty(nl * 3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
        def k6(v): return (round(v[0], 6), round(v[1], 6), round(v[2], 6))
        key = {}
        for p in me.polygons:
            c = k6(p.center)
            for li in p.loop_indices: key[(c, k6(me.vertices[me.loops[li].vertex_index].co))] = cn[li]
        bm = bmesh.new(); bm.from_mesh(me)
        kill = []
        for f in bm.faces:
            c = f.calc_center_median(); b = abs(c.x)
            if b < 0.90 and (c.y < 3.54 or (c.z > 2.835 and c.y < 3.60)): kill.append(f)
        nf0 = len(bm.faces); bmesh.ops.delete(bm, geom=kill, context='FACES')
        loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(me); bm.free(); me.update()
        newn = []; miss = 0
        for p in me.polygons:
            c = k6(p.center)
            for li in p.loop_indices:
                n = key.get((c, k6(me.vertices[me.loops[li].vertex_index].co)))
                if n is None: miss += 1; n = p.normal
                newn.append(tuple(n))
        rep['sill'] = {'faces_removed': len(kill), 'f_before': nf0, 'f': len(me.polygons), 'normal_key_miss': miss}
        R['sides'][s] = rep
        if miss > 0.001 * len(newn): raise RuntimeError('custom normal map: %d misses' % miss)
        me.normals_split_custom_set(newn); me.update()
        # ---------------------------------------------------------------- foot cap retired
        c = D.objects.get('CKPT_PostFootCap_' + s)
        if c is not None: c.hide_render = True; c.hide_set(True); c['v128c_retired'] = 'post foot removed in v1.28c'
    ok = all(r['post']['zmin'] < BOT + 1e-3 and r['sill']['faces_removed'] > 1000 and len(r['cut_chains']) >= 1 for r in R['sides'].values())
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(IN); R['new_md5'] = md5(NEW); R['ok'] = bool(ok)
    if not ok: R['err'] = 'check failed'
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V128C', R.get('ok'))
