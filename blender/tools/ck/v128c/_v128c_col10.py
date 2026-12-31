# DO328JET v1.28c (c10) - lower A-post rebuilt as a straight column of uniform width (no flare), and the side-window sill swept forward
# along its own run until it butts into the post (the author 2026-10-26 on the c7 sheet: "shouldn't it be one uniform width?").
# c10: the author on the c8 sheet: "Whats this artifact off to the side of the pillar?" - it is the exterior fuselage's window-post jamb
#      (FUS_Fuselage, the inside face of the skin opening between windshield and side window), standing ~5 mm proud of the side glass's
#      inner face and showing between the post lining and the glass.  Covered from inside: the FUS jamb faces that the pilot can see
#      directly (ray tests from 6 eye points per seat, not through glass) + 1 ring are copied 2.5 mm toward the cockpit as cockpit lining
#      (M_CkLiner, added to CKPT_APost_<s>, not connected).  + the v0.80 side-window frame's forward-lower corner bit that stuck out beside
#      the post (CKPT_WFSideWin_<s>, |BL| 0.80-0.845, STA < 3.56, WL < 2.915) removed.
# BACKGROUND on the v1.28 file:  blender -b <IN> --factory-startup --python _v128c_col10.py -- <NEW.blend> <IN> <gsend12.json>
#  + CKPT_GSEnd3_<s> <- gsend12.json (lip ends at the post's inboard corner, lipend 0.669); GSEnd3 + CKPT_GSCloseout_<s> clipped by the
#    plane through the post's inboard-corner line.
#  + CKPT_WFWindshield_<s>: the v0.80 frame's outboard-bottom corner block removed (|BL| > 0.70, WL < 2.93).
#  Per side (RH = mirror):
#  - CKPT_APost_<s>: bisected at WL 3.02; each cut edge loop extruded straight down in 0.02 steps to WL 2.72 along the post's own trend
#    (per vertex slope between the windshield-lip line (0.362, -0.770) and the side-window lip (0.470, -0.690) per -1 WL).  No flare.
#  - CKPT_WinSill_<s>: cut by the plane through (BL 0.905, STA 3.62) normal to the sill's run (0.229, 0.973) - everything forward of it
#    (the marching-cubes post foot) removed; the clean cut profile is then extruded forward along the run in 6 steps, each profile vertex
#    as far as its ray to the new post (+6 mm tuck); vertices whose ray misses the post take the distance of the nearest hit.
#    Custom normals: kept faces by (face centre, vertex); new / cut faces take the original corner normal at the same profile point.
#  - CKPT_PostFootCap_<s>: retired (hide_render, prop 'v128c_retired').
#  Then: candidate saved COMPRESSED (copy), <NEW>.json = {base_md5, new_md5, ok, report}.
import bpy, bmesh, sys, os, json, hashlib, time, traceback, math
import numpy as np
from mathutils import Matrix, Vector, kdtree
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; NEW, IN, GJ = a[0], a[1], a[2]
PL_C0 = np.array([0.6419484, 3.5717574, 3.02]); PL_N = np.array([0.8408256, 0.5359248, -0.0761375])   # LH post inboard-corner plane
CUT, BOT, STEP = 3.02, 2.72, 0.02
SP0 = np.array([0.905, 3.62]); SN = np.array([0.229, 0.973]); SN = SN / np.linalg.norm(SN); NSTEP = 6; TUCK = 0.006
ZL = [round(float(z), 4) for z in np.arange(CUT - STEP, BOT - 1e-6, -STEP)]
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
        o['detail_v128c'] = 'Lower A-post v1.28c: cut at WL 3.02 and extruded straight down to 2.72, uniform width (tools/ck/v128c/_v128c_col10.py)'
        # ---------------------------------------------------------------- sill: post foot removed, sill swept forward into the post
        pv = [tuple(v.co) for v in me.vertices]; pp = [tuple(p.vertices) for p in me.polygons]; bvh = BVHTree.FromPolygons(pv, pp)
        o = D.objects['CKPT_WinSill_' + s]; me = o.data
        if o.matrix_world != Matrix.Identity(4) or len(o.modifiers) or me.users != 1: raise RuntimeError(o.name + ': unexpected state')
        nl = len(me.loops); cn = np.empty(nl * 3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
        def k6(v): return (round(v[0], 6), round(v[1], 6), round(v[2], 6))
        key = {}; lpos = []; lnrm = []; lfn = []
        for p in me.polygons:
            c = k6(p.center)
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                key[(c, k6(co))] = cn[li]; lpos.append(tuple(co)); lnrm.append(cn[li]); lfn.append(tuple(p.normal))
        lpos = np.array(lpos); lnrm = np.array(lnrm); lfn = np.array(lfn)
        p0 = np.array([SP0[0] * sg, SP0[1], 0.0]); nn3 = np.array([SN[0] * sg, SN[1], 0.0]); dd = -nn3
        kd = kdtree.KDTree(len(lpos))
        for i, q in enumerate(lpos): kd.insert(q, i)
        kd.balance()
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=tuple(p0), plane_no=tuple(nn3))
        def sd(co): return (co[0] - p0[0]) * nn3[0] + (co[1] - p0[1]) * nn3[1]
        kill = [f for f in bm.faces if sd(f.calc_center_median()) < 0 and abs(f.calc_center_median().x) < 1.10 and 2.60 < f.calc_center_median().z < 3.00]
        nf0 = len(bm.faces); bmesh.ops.delete(bm, geom=kill, context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bnd = [e for e in bm.edges if e.is_boundary and all(abs(sd(v.co)) < 1e-5 for v in e.verts)]
        ring = list({v for e in bnd for v in e.verts})
        # distance of each profile vertex to the post along the run
        t = {}
        for v in ring:
            hit = bvh.ray_cast(Vector(v.co) + Vector(dd) * 1e-4, Vector(dd), 0.40)
            if hit[0] is not None: t[v] = hit[3] + 1e-4 + TUCK
        hv = [v for v in ring if v in t]
        if len(hv) < 0.3 * len(ring): raise RuntimeError('sill sweep: only %d of %d profile verts hit the post' % (len(hv), len(ring)))
        miss = [v for v in ring if v not in t]
        hk = kdtree.KDTree(len(hv))
        for i, v in enumerate(hv): hk.insert(v.co, i)
        hk.balance()
        for v in miss: t[v] = t[hv[hk.find(v.co)[1]]]
        tv = np.array([t[v] for v in ring])
        rep['sweep'] = {'profile_v': len(ring), 'hits': len(hv), 't_min': round(float(tv.min()), 4), 't_max': round(float(tv.max()), 4)}
        base = {v: Vector(v.co) for v in ring}; tt = {v: t[v] for v in ring}
        edges = bnd; cur = {v: v for v in ring}; newfaces = []
        old_face = {e: e.link_faces[0] for e in bnd}
        for k in range(1, NSTEP + 1):
            ex = bmesh.ops.extrude_edge_only(bm, edges=edges)
            nv = set(g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert))
            nxt = {}
            for v0, vc in cur.items():
                cand = [e.other_vert(vc) for e in vc.link_edges if e.other_vert(vc) in nv]
                nxt[v0] = cand[0]; cand[0].co = base[v0] + Vector(dd) * (tt[v0] * k / NSTEP)
            for g in ex['geom']:
                if isinstance(g, bmesh.types.BMFace): g.smooth = True; newfaces.append(g)
            edges = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMEdge) and all(x in nv for x in g.verts)]
            cur = nxt
        def dirn(f, e):
            vs = [l.vert for l in f.loops]; i = vs.index(e.verts[0]); return vs[(i + 1) % len(vs)] is e.verts[1]
        agree = disagree = 0
        for e in bnd:
            fo_ = old_face[e]; fn_ = [f for f in e.link_faces if f is not fo_]
            if not fn_: continue
            if dirn(fo_, e) == dirn(fn_[0], e): disagree += 1
            else: agree += 1
        if disagree > agree: bmesh.ops.reverse_faces(bm, faces=newfaces)
        rep['sweep']['winding'] = (agree, disagree)
        for f in newfaces: f.material_index = old_face[bnd[0]].material_index
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
        newn = []; miss_n = 0; back = 0
        for p in me.polygons:
            c = k6(p.center); fnv = np.array(p.normal)
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                n = key.get((c, k6(co)))
                if n is None:
                    miss_n += 1
                    q = np.array(co); q = q - nn3 * ((q - p0) @ nn3)          # same profile point on the cut plane
                    best = None; bd = 0.3
                    for (qq, idx, dist) in kd.find_n(Vector(q), 24):
                        if dist > 0.012: continue
                        dt = float(lfn[idx] @ fnv)
                        if dt > bd: bd = dt; best = lnrm[idx]
                    if best is None: n = fnv; back += 1
                    else: n = best
                newn.append(tuple(n))
        rep['sill'] = {'faces_removed': len(kill), 'f_before': nf0, 'f': len(me.polygons), 'normal_key_miss': miss_n, 'normal_fallback': back}
        R['sides'][s] = rep
        me.normals_split_custom_set(newn); me.update()
        # ---------------------------------------------------------------- c10: cover the visible fuselage window-post jamb
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
        fus = D.objects['FUS_Fuselage']; fme = fus.data
        if fus.matrix_world != Matrix.Identity(4) or len(fus.modifiers): raise RuntimeError('FUS_Fuselage: unexpected state')
        EYES = [Vector((x * sg, y, z)) for (x, y, z) in ((0.466, 4.15, 3.163), (0.42, 4.02, 3.02), (0.40, 4.25, 3.20), (0.55, 4.05, 3.10), (0.30, 4.20, 3.15), (0.50, 3.90, 2.98))]
        cand = []
        for p in fme.polygons:
            c = p.center
            if 0.55 < c.x * sg < 1.0 and 3.35 < c.y < 3.85 and 2.82 < c.z < 3.35: cand.append(p.index)
        vis = set(); thru = 0
        for pi in cand:
            p = fme.polygons[pi]; c = p.center; n = p.normal
            for e in EYES:
                d = c - e
                if d.normalized().dot(n) > -0.1: continue                  # back side from this eye
                d.normalize(); o = e.copy(); seen_ = False
                for _ in range(8):
                    hit, loc, nor, idx, ob, mw = sc.ray_cast(dg, o, d)
                    if not hit: break
                    if ob.name == 'GLASS_Cockpit': thru += 1; break
                    if 'EFB' in ob.name.upper() or ob.hide_render: o = loc + d * 1e-4; continue
                    seen_ = ob.name == 'FUS_Fuselage' and (loc - c).length < 0.003
                    break
                if seen_: vis.add(pi); break
        # + one ring of neighbours facing the main eye
        ek = {}
        for pi in cand:
            for k_ in fme.polygons[pi].edge_keys: ek.setdefault(k_, []).append(pi)
        sel = set(vis)
        for pi in vis:
            for k_ in fme.polygons[pi].edge_keys:
                for q in ek.get(k_, []):
                    if (EYES[0] - fme.polygons[q].center).dot(fme.polygons[q].normal) > 0: sel.add(q)
        vn = {}
        for pi in sel:
            p = fme.polygons[pi]
            for vi in p.vertices: vn[vi] = vn.get(vi, Vector((0, 0, 0))) + p.normal * p.area
        o = D.objects['CKPT_APost_' + s]; me = o.data
        mi_lin = [m.name if m else '' for m in me.materials].index('M_CkLiner')
        bm = bmesh.new(); bm.from_mesh(me)
        nv_ = {vi: bm.verts.new(tuple(fme.vertices[vi].co + vn[vi].normalized() * 0.0025)) for vi in vn}
        nf_ = 0
        for pi in sel:
            try:
                f = bm.faces.new([nv_[vi] for vi in fme.polygons[pi].vertices]); f.material_index = mi_lin; f.smooth = True; nf_ += 1
            except ValueError: pass
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
        rep['jamb'] = {'cand': len(cand), 'visible': len(vis), 'through_glass': thru, 'cover_faces': nf_}
        # ---------------------------------------------------------------- c10: side-window frame corner bit beside the post
        wo = D.objects['CKPT_WFSideWin_' + s]; wm = wo.data
        if wo.matrix_world != Matrix.Identity(4) or len(wo.modifiers) or wm.users != 1 or wm.has_custom_normals: raise RuntimeError(wo.name + ': unexpected state')
        bm = bmesh.new(); bm.from_mesh(wm)
        kill = [f for f in bm.faces if 0.80 < f.calc_center_median().x * sg < 0.845 and f.calc_center_median().y < 3.56 and f.calc_center_median().z < 2.915]
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(wm); bm.free(); wm.update()
        rep['wfsw_corner_removed'] = len(kill)
        R['sides'][s] = rep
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
    ok = all(r['post']['zmin'] < BOT + 1e-3 and r['sill']['faces_removed'] > 1000 and r['sweep']['hits'] > 50 and 20 <= r['jamb']['cover_faces'] <= 3000 and 5 <= r['wfsw_corner_removed'] <= 150 and 0.05 < r['sweep']['t_max'] < 0.30 and len(r['cut_chains']) >= 1 and 50 <= r['wfws_corner_removed'] <= 150 for r in R['sides'].values())
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(IN); R['new_md5'] = md5(NEW); R['ok'] = bool(ok)
    if not ok: R['err'] = 'check failed'
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V128C', R.get('ok'))
