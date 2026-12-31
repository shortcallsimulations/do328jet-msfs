# DO328JET v1.28c (c7: c6 + fine 5 mm rings through the flare, flare eased over WL 2.875-2.815 so the bend shades as a moulded radius) - lower A-post rebuilt as a straight column (flared aft onto the sill nose below the side glass; sill cut at STA 3.54) (the author 2026-10-26: "Deploy and go ahead and rebuild the lower part" + his
# traced photo: the post comes straight down past the glareshield, a flat closeout box under the brow ends against it).
# BACKGROUND on the v1.28 file:  blender -b <IN> --factory-startup --python _v128c_col3.py -- <NEW.blend> <IN> <gsend12.json>
#  + CKPT_GSEnd3_<s> <- gsend12.json (lip ends at the post's inboard corner, lipend 0.669); GSEnd3 + CKPT_GSCloseout_<s> clipped by the
#    plane through the post's inboard-corner line (normal ~ along the post face) - nothing sits in front of the post face any more.
#  + CKPT_WFWindshield_<s>: the v0.80 frame's outboard-bottom corner block (85 faces, |BL| > 0.70, WL < 2.93) removed - it was inside
#    the old foot and poked through the new post (also the light 'tab' seen through the windshield from outside).
#  Per side (RH = mirror):
#  - CKPT_APost_<s>: bisected at WL 3.02 (lower part removed); each cut edge loop extruded down in 0.02 steps to WL 2.76 along the
#    post's own trend - per vertex slope interpolated across the section between the photo windshield-lip line (dBL, dSTA) = (0.362,
#    -0.770) per -1 WL and the side-window lip (0.470, -0.690).  The lip seal strip continues as seal.  One connected mesh, smooth.
#  - CKPT_WinSill_<s>: the marching-cubes post foot removed (faces with centroid STA < 3.54, or WL > 2.835 and STA < 3.60, |BL| < 0.90);
#    the remaining faces keep their custom normals.
#  - CKPT_PostFootCap_<s>: retired (hide_render, prop 'v128c_retired') - its seat on the foot is gone.
#  Then: candidate saved COMPRESSED (copy), <NEW>.json = {base_md5, new_md5, ok, report}.
import bpy, bmesh, sys, os, json, hashlib, time, traceback, math
import numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; NEW, IN, GJ = a[0], a[1], a[2]
PL_C0 = np.array([0.6419484, 3.5717574, 3.02]); PL_N = np.array([0.8408256, 0.5359248, -0.0761375])   # LH post inboard-corner plane
CUT, BOT, STEP = 3.02, 2.72, 0.02
FZ0, FZ1 = 2.875, 2.815
ZL = [round(z, 4) for z in np.r_[np.arange(CUT - STEP, 2.90 - 1e-6, -STEP), np.arange(2.895, 2.80 - 1e-6, -0.005), np.arange(2.78, BOT - 1e-6, -STEP)]]
def smoothstep(a, b, x): t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)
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
            ring = list(ch); base = P.copy(); z = CUT; newfaces = []
            ring0_edges = [bm.edges.get((ring[i], ring[i + 1])) for i in range(len(ring) - 1)]
            old_face = {e: [f for f in e.link_faces][0] for e in ring0_edges}
            for z in ZL:
                edges = [bm.edges.get((ring[i], ring[i + 1])) for i in range(len(ring) - 1)]
                ex = bmesh.ops.extrude_edge_only(bm, edges=edges)
                nv = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)]
                # map new verts to ring order via their single link edge to the old ring vert
                newring = []
                for v in ring:
                    cand = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in nv]
                    newring.append(cand[0])
                fz = smoothstep(FZ0, FZ1, z)                     # c7: below the side glass the outboard face / side wall flare aft onto the sill nose (eased, fine rings)
                for i, v in enumerate(newring):
                    fl = 0.065 * fz * smoothstep(0.40, 0.80, u[i])
                    v.co = Vector((base[i, 0] + slope[i, 0] * (CUT - z), base[i, 1] + slope[i, 1] * (CUT - z) + fl, z))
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
        o['detail_v128c'] = 'Lower A-post v1.28c: cut at WL 3.02 and extruded straight down to 2.76 (tools/ck/v128c/_v128c_col7.py)'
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
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=(0, 3.54, 0), plane_no=(0, 1, 0))   # c6: clean cut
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
        if miss > 0.03 * len(newn): raise RuntimeError('custom normal map: %d misses' % miss)
        me.normals_split_custom_set(newn); me.update()
        # ---------------------------------------------------------------- glareshield end v12 (lip ends at the post's inboard corner)
        G = json.load(open(GJ)); ob = G['objects']['CKPT_GSEnd3_' + s]
        order = ['M_GS_Top', 'M_GS_Under', 'M_CkGlare', 'M_CkLiner']; mats = {k: D.materials[k] for k in order}
        go = D.objects['CKPT_GSEnd3_' + s]; old = go.data
        if go.matrix_world != Matrix.Identity(4): raise RuntimeError(go.name + ' is not at the identity transform')
        gm = D.meshes.new(go.name + '_v12'); gm.from_pydata([tuple(v) for v in ob['v']], [], [tuple(f) for f in ob['f']])
        for k in order: gm.materials.append(mats[k])
        gm.polygons.foreach_set('material_index', [order.index(m) for m in ob['m']]); gm.validate(clean_customdata=False); gm.update()
        go.data = gm; oldname = old.name
        if old.users == 0: D.meshes.remove(old)
        gm.name = oldname
        go['detail'] = 'Glareshield end v12 (v1.28c): v10 with the lip ending at the A-post inboard corner (lipend 0.669) + clipped by the corner plane'
        # ---------------------------------------------------------------- clip end + closeout at the post's inboard-corner plane
        c0 = PL_C0 * [sg, 1, 1]; nn = PL_N * [sg, 1, 1]
        for cn_ in ('CKPT_GSEnd3_' + s, 'CKPT_GSCloseout_' + s):
            co_ = D.objects[cn_]; cm = co_.data
            if co_.matrix_world != Matrix.Identity(4) or len(co_.modifiers) or cm.users != 1 or cm.has_custom_normals: raise RuntimeError(cn_ + ': unexpected state')
            bm = bmesh.new(); bm.from_mesh(cm); f0 = len(bm.faces)
            if 'GSEnd3' in cn_: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=tuple(c0), plane_no=tuple(nn), clear_outer=True)
            for f in bm.faces: f.smooth = True
            for e in bm.edges:
                if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(35): e.smooth = False
            bm.to_mesh(cm); bm.free(); cm.update()
            rep['clip_' + cn_] = {'f_before': f0, 'f': len(cm.polygons)}
        # ---------------------------------------------------------------- old windshield-frame corner block (was inside the foot blob)
        wo = D.objects['CKPT_WFWindshield_' + s]; wm = wo.data
        if wo.matrix_world != Matrix.Identity(4) or len(wo.modifiers) or wm.users != 1: raise RuntimeError(wo.name + ': unexpected state')
        hadcn = wm.has_custom_normals
        if hadcn:
            def k6(v): return (round(v[0], 6), round(v[1], 6), round(v[2], 6))
            wcn = np.empty(len(wm.loops) * 3); wm.corner_normals.foreach_get('vector', wcn); wcn = wcn.reshape(-1, 3)
            wkey = {(k6(p.center), k6(wm.vertices[wm.loops[li].vertex_index].co)): wcn[li] for p in wm.polygons for li in p.loop_indices}
        bm = bmesh.new(); bm.from_mesh(wm)
        kill = [f for f in bm.faces if abs(f.calc_center_median().x) > 0.70 and f.calc_center_median().z < 2.93]
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(wm); bm.free(); wm.update()
        if hadcn:
            nl_ = [tuple(wkey.get((k6(p.center), k6(wm.vertices[wm.loops[li].vertex_index].co)), p.normal)) for p in wm.polygons for li in p.loop_indices]
            wm.normals_split_custom_set(nl_); wm.update()
        rep['wfws_corner_removed'] = len(kill)
        # ---------------------------------------------------------------- foot cap retired
        c = D.objects.get('CKPT_PostFootCap_' + s)
        if c is not None: c.hide_render = True; c.hide_set(True); c['v128c_retired'] = 'post foot removed in v1.28c'
    ok = all(r['post']['zmin'] < BOT + 1e-3 and r['sill']['faces_removed'] > 1000 and len(r['cut_chains']) >= 1 and 50 <= r['wfws_corner_removed'] <= 150 for r in R['sides'].values())
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(IN); R['new_md5'] = md5(NEW); R['ok'] = bool(ok)
    if not ok: R['err'] = 'check failed'
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V128C', R.get('ok'))
