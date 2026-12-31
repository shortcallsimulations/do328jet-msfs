# v1.99SQ squawk candidate (the author 2026-11-29 in the sim): main is only READ, a candidate copy is saved (+ <out>.json for _v112_swap.py).
#   blender -b <main.blend> --python sq_build.py -- <out.blend>
# 1. "O2 door clips through fuselage": DOOR_O2Bottle_R / DOOR_O2Service_R hinge axes sat inside the skin (bottle ~48 mm, service ~30 mm under
#    the outer face), so the 165 / 170 deg fold-back sank the hinge edge 1-2.5 cm into the skin.  Axis moved to the door's outer face at the
#    hinge edge + 2 mm (same axis direction); the mesh is shifted by the inverse so the closed pose is identical; rotation keys unchanged.
# 2. "HP air connector door has odd animations" + the author: "Real recess": the connector hung 5-6 cm outside the skin (no cut in v1.99GH) and
#    was switched by Exterior.xml on the raw L:var while the door lags 2 s.  Now: an opening cut through the tail-cone skin (both 20 mm shell
#    layers) along the door outline - 3 mm, primer walls / roof, the connector moved in (poppet 15 mm inside the skin), the air-start
#    coupling / hose end with it.  Always drawn - Exterior.xml drops its hpair_recess_00 visibility (xml_sq.py).
# 3. "GPU port can use some fine tuning": the DC plug floated ~7 cm outboard of the receptacle face and 2.4 cm forward.  New plug on the
#    receptacle axis (FUS_ExtPwrRecess connector face): rounded body 125 x 85 x 89 mm, grip band, strain relief; the cable is regenerated with
#    gse_build.py's own spline / tube (same vertex count and order -> UV_TEX kept) with its last two control points moved so it leaves the
#    plug along the axis and drops away.  Plug faces M_GSE_Black, UVs on the old plug's black.
import bpy, bmesh, sys, os, json, time, hashlib, math, traceback
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras import anim_utils
OUT = sys.argv[sys.argv.index('--') + 1:][0]
D = bpy.data; sc = bpy.context.scene; O = D.objects
TAG = 'squawk sq 2026-11-29'
R = {'t0': time.strftime('%H:%M:%S'), 'src': D.filepath, 'problems': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    if o.type != 'MESH': return (o.type,)
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest())
def fcs(o):
    ad = o.animation_data; act = ad.action if ad else None
    if act is None: return []
    cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
    return list(cb.fcurves) if cb else []
def mat_at(o, f):
    loc = o.location.copy(); eu = o.rotation_euler.copy(); q = o.rotation_quaternion.copy(); s = o.scale.copy()
    for c in fcs(o):
        v = c.evaluate(f)
        if c.data_path == 'location': loc[c.array_index] = v
        elif c.data_path == 'rotation_euler': eu[c.array_index] = v
        elif c.data_path == 'rotation_quaternion': q[c.array_index] = v
        elif c.data_path == 'scale': s[c.array_index] = v
    rot = q.normalized().to_matrix().to_4x4() if o.rotation_mode == 'QUATERNION' else eu.to_matrix().to_4x4()
    return Matrix.Translation(loc) @ rot @ Matrix.Diagonal(s.to_4d())
def world_bvh(names, frame_mats=None):
    dg = bpy.context.evaluated_depsgraph_get(); V, F = [], []
    for n in names:
        o = O[n]; oe = o.evaluated_get(dg); m = oe.to_mesh(); M = (frame_mats or {}).get(n, o.matrix_world); b = len(V)
        V += [M @ v.co for v in m.vertices]; F += [tuple(b + i for i in p.vertices) for p in m.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
def pen_count(tree, pts, tol=0.002):
    n = 0; mx = 0.0
    for p in pts:
        loc, nrm, i, d = tree.find_nearest(p, 0.3)
        if loc is None: continue
        s = (p - loc).dot(nrm)
        if s < -tol: n += 1; mx = max(mx, -s)
    return n, round(mx * 1000, 1)

try:
    R['base_md5'] = md5f(D.filepath)
    sc.frame_set(0)
    FP0 = {o.name: fp(o) for o in O if o.library is None}
    n_obj0, n_mat0, n_act0 = len(O), len(D.materials), len(D.actions)
    if any(o.get('sq') for o in O): raise RuntimeError('main already has v1.99SQ parts')
    CHG = set()
    SKIN = world_bvh(['FUS_Fuselage', 'FUS_BellyQuad'])

    def spline(ctrl, n=10):
        C = [np.asarray(p, float) for p in ctrl]; C = [C[0]] + C + [C[-1]]; out = []
        for i in range(1, len(C) - 2):
            p0, p1, p2, p3 = C[i - 1], C[i], C[i + 1], C[i + 2]
            for k in range(n):
                t = k / n
                out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        out.append(C[-2]); return out
    def tube_pts(pts, r_, seg):
        P = np.asarray(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        n0 = np.cross(T[0], [0, 0, 1.0])
        if np.linalg.norm(n0) < 1e-6: n0 = np.cross(T[0], [1.0, 0, 0])
        n0 /= np.linalg.norm(n0); N = [n0]
        for i in range(1, len(P)):
            v = N[-1] - (N[-1] @ T[i]) * T[i]; N.append(v / np.linalg.norm(v))
        out = []
        for p, t, nn in zip(P, T, N):
            bb = np.cross(t, nn); out += [p + r_ * (math.cos(2 * math.pi * k / seg) * nn + math.sin(2 * math.pi * k / seg) * bb) for k in range(seg)]
        return np.array(out)
    GZ = 0.523
    # ------------------------------------------------------------------------------------------------ 1. O2 door hinge axes
    R['o2'] = {}
    for name in ('DOOR_O2Bottle_R', 'DOOR_O2Service_R'):
        o = O[name]
        assert o.parent is None and not o.children and o.data.users == 1 and not o.data.shape_keys and o.rotation_mode == 'XYZ', name
        assert max(abs(s - 1) for s in o.scale) < 1e-6 and not any(c.data_path == 'location' for c in fcs(o)), name
        M0 = o.matrix_world.copy(); a_ = (M0.to_3x3() @ Vector((1, 0, 0))).normalized(); c0 = M0.translation.copy()
        W0 = [M0 @ v.co for v in o.data.vertices]; cen = sum(W0, Vector()) / len(W0)
        X = np.array([tuple(w - cen) for w in W0]); ev, evec = np.linalg.eigh(X.T @ X); n_ = Vector(evec[:, 0])
        if n_.dot(Vector((cen.x, 0, cen.z - 2.5))) < 0: n_ = -n_
        n_ = (n_ - a_ * n_.dot(a_)).normalized(); v_ = a_.cross(n_).normalized()
        if v_.dot(cen - c0) < 0: v_ = -v_
        L = [((w - c0).dot(a_), (w - c0).dot(v_), (w - c0).dot(n_)) for w in W0]
        vmin = min(l[1] for l in L); nedge = max(l[2] for l in L if l[1] < vmin + 0.015)
        c1 = c0 + v_ * vmin + n_ * (nedge + 0.002)
        before = {f: pen_count(SKIN, [mat_at(o, f) @ v.co for v in o.data.vertices]) for f in (40, 60, 80, 100)}
        dl = M0.to_3x3().inverted() @ (c0 - c1)
        o.data.transform(Matrix.Translation(dl)); o.location = c1
        bpy.context.view_layer.update(); M1 = o.matrix_world
        dclosed = max((M1 @ v.co - w).length for v, w in zip(o.data.vertices, W0))
        after = {f: pen_count(SKIN, [mat_at(o, f) @ v.co for v in o.data.vertices]) for f in range(20, 101, 5)}
        R['o2'][name] = dict(axis=[round(x, 4) for x in a_], hinge_depth_mm=round((nedge - 0) * 1000, 1), shift_mm=[round(x * 1000, 1) for x in (c1 - c0)],
                             pivot_old=[round(x, 4) for x in c0], pivot_new=[round(x, 4) for x in c1], closed_max_move_mm=round(dclosed * 1000, 4),
                             pen_before=before, pen_after={f: v for f, v in after.items() if v[0]})
        if dclosed > 1e-4: R['problems'].append('%s closed pose moved %.3f mm' % (name, dclosed * 1000))
        # below frame 50 the door is still in its opening, where nearest-skin tests read the empty hole as 'inside' (closed: thousands)
        if any(v[1] > 2.0 for f, v in after.items() if f >= 50): R['problems'].append('%s still penetrates %r' % (name, {f: v for f, v in after.items() if v[1] > 2}))
        o['sq_pivot'] = '%s: hinge axis moved to the outer face at the hinge edge + 2 mm (was %.0f mm inside); closed pose identical' % (TAG, nedge * 1000)
        CHG.add(name)

    # ------------------------------------------------------------------------------------------------ 2. HP air: a real recess
    # (the author: "Real recess".)  Outline = the door's own rounded rectangle (asu_build.py: XC 0, YC 20.245, HA 0.105, HB 0.115, RR 0.030,
    # vertical projection onto the keel) inset 3 mm, cut through both layers of the 20 mm FUS_Fuselage shell along the connector axis RN;
    # walls + roof (M_BayPrimer) along -RN; the connector (same parts) moved in so its poppet face is 15 mm inside the skin; the air-start
    # hose coupling / hose end follow it (same vertex order -> GSE UV_TEX kept).
    sk = O['FUS_Fuselage']; assert not sk.modifiers and sk.parent is None and sk.matrix_world.is_identity
    me = sk.data
    try: me.calc_loop_triangles()
    except AttributeError: pass
    VW = [v.co.copy() for v in me.vertices]; LT = [(tuple(x.vertices), tuple(x.loops), x.polygon_index) for x in me.loop_triangles]
    bvh = BVHTree.FromPolygons(VW, [x[0] for x in LT], all_triangles=True); CN = me.corner_normals
    def hit(x, y):
        loc, nrm, idx, dist = bvh.ray_cast(Vector((x, y, 0.6)), Vector((0, 0, 1)))
        if loc is None: raise RuntimeError('no skin at %.3f %.3f' % (x, y))
        vs, ls, pi = LT[idx]; A, Bv, C = (VW[k] for k in vs)
        v0, v1, v2 = Bv - A, C - A, loc - A; d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
        den = d00 * d11 - d01 * d01; wb = (d11 * d20 - d01 * d21) / den; wc = (d00 * d21 - d01 * d20) / den; w = (1 - wb - wc, wb, wc)
        n = sum((Vector(CN[l].vector) * wk for l, wk in zip(ls, w)), Vector((0, 0, 0))).normalized()
        return loc, n
    XC, YC, HA, HB, RR = 0.0, 20.245, 0.105, 0.115, 0.030
    def rrect(s_, t_, ha, hb, r_):
        p = Vector((s_ * ha, t_ * hb)); m = max(abs(s_), abs(t_))
        if m < 1e-9: return p
        q = p / m; cy, cz = ha - r_, hb - r_
        if abs(q.x) > cy and abs(q.y) > cz:
            c = Vector((math.copysign(cy, q.x), math.copysign(cz, q.y)))
            A_ = q.dot(q); B_ = -2 * q.dot(c); C_ = c.dot(c) - r_ * r_; lam = (-B_ + math.sqrt(max(B_ * B_ - 4 * A_ * C_, 0))) / (2 * A_)
            if lam < 1: p = p * lam
        return p
    RL, RN = hit(XC, YC)
    tx = Vector((1, 0, 0)); tx = (tx - RN * tx.dot(RN)).normalized(); ty = RN.cross(tx)
    MR = Matrix.Translation(RL + RN * 0.0015) @ Matrix((tx, ty, RN)).transposed().to_4x4()
    hose = O['GSE_ASU_Hose']; hme = hose.data; assert hose.matrix_world.is_identity and len(hme.vertices) == 980
    ASU_M = Matrix.Translation(Vector((0.0, 25.95, GZ))) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    WA = lambda p: ASU_M @ Vector(p)
    def hose_pts(E0):
        pts = spline([tuple(E0), tuple(E0 + RN * 0.14), (0.0, E0.y + 0.02, 1.60), (0.0, 20.30, GZ + 0.35), (-0.04, 20.80, GZ + 0.052), (-0.15, 21.90, GZ + 0.052),
                      (-0.30, 22.95, GZ + 0.052), (-0.35, 23.35, GZ + 0.30), tuple(WA((-2.45, 0.35, 0.95)) + Vector((0, 0, -0.05))), tuple(WA((-2.33, 0.35, 0.95)))], 8)
        return [(p[0], p[1], max(p[2], GZ + 0.052)) for p in pts]
    hco = np.array([tuple(v.co) for v in hme.vertices])
    E0o = MR @ Vector((0, 0, 0.170)); oldh = tube_pts(hose_pts(E0o), 0.052, 12)
    R['hp'] = {'hose_regen_max_err_mm': round(float(np.abs(oldh - hco[104:]).max()) * 1000, 4)}
    if R['hp']['hose_regen_max_err_mm'] > 0.1: raise RuntimeError('air-start hose does not match asu_build.py: %r' % R['hp'])
    DEPTH = 0.072                                                    # connector origin (flange on the roof) below the skin point
    DL = -RN * (DEPTH + 0.0015)                                      # old origin was 1.5 mm proud
    Rf = RL - RN * DEPTH                                             # roof plane point (normal RN)
    NSg = 12
    ringk = [(i, 0) for i in range(NSg)] + [(NSg, j) for j in range(NSg)] + [(i, NSg) for i in range(NSg, 0, -1)] + [(0, j) for j in range(NSg, 0, -1)]
    INSET = 0.006                                                    # hinge side: the door's 4 mm shell swings 4 mm into the outline
    def to2(p): d = p - RL; return Vector((d.dot(tx), d.dot(ty)))
    # the door outline (vertical projection, as asu_build) seen along RN -> a convex rounded rectangle in the plane normal to RN
    DR = [to2(hit(XC + q.x, YC + q.y)[0]) for q in (rrect(-1 + 2 * i / NSg, -1 + 2 * j / NSg, HA, HB, RR) for i, j in ringk)]
    cx2 = (max(d.x for d in DR) + min(d.x for d in DR)) / 2; cy2 = (max(d.y for d in DR) + min(d.y for d in DR)) / 2
    HA2 = (max(d.x for d in DR) - min(d.x for d in DR)) / 2; HB2 = (max(d.y for d in DR) - min(d.y for d in DR)) / 2
    Q = [Vector((cx2, cy2)) + rrect(-1 + 2 * i / NSg, -1 + 2 * j / NSg, HA2 - INSET, HB2 - INSET, RR - INSET) for i, j in ringk]
    def on_skin(q):
        o_ = RL + tx * q.x + ty * q.y + RN * 0.3; loc, nrm, idx, dist = bvh.ray_cast(o_, -RN, 0.6)
        if loc is None: raise RuntimeError('no skin along RN at %r' % (tuple(q),))
        return loc
    S = [on_skin(q) for q in Q]; K = len(S)
    R['hp']['outline_2d'] = dict(centre=[round(cx2, 4), round(cy2, 4)], half=[round(HA2, 4), round(HB2, 4)], inset=INSET)
    area2 = sum(Q[m].x * Q[(m + 1) % K].y - Q[(m + 1) % K].x * Q[m].y for m in range(K)); SGN = 1 if area2 > 0 else -1
    EDG = [(Q[k], Q[(k + 1) % K], (Q[(k + 1) % K] - Q[k]).length) for k in range(K) if (Q[(k + 1) % K] - Q[k]).length > 1e-9]
    def inside(pt, tol=0.0):
        # convex rounded rectangle: inside if on the inner side of every edge (with tolerance)
        for a_, b_, L_ in EDG:
            if ((b_ - a_).x * (pt - a_).y - (b_ - a_).y * (pt - a_).x) / L_ * SGN < -tol: return False
        return True
    cvx = all(((Q[(k + 1) % K] - Q[k]).x * (Q[(k + 2) % K] - Q[(k + 1) % K]).y - (Q[(k + 1) % K] - Q[k]).y * (Q[(k + 2) % K] - Q[(k + 1) % K]).x) * SGN >= -1e-12
              for k in range(K))
    if not cvx: raise RuntimeError('hole outline not convex')
    def bdist(pt):
        best = 9.0
        for k in range(K):
            a_, b_ = Q[k], Q[(k + 1) % K]; ab = b_ - a_; L2 = ab.dot(ab)
            u = 0 if L2 < 1e-12 else max(0, min(1, (pt - a_).dot(ab) / L2)); best = min(best, (pt - (a_ + ab * u)).length)
        return best
    # custom-normal fingerprint of every polygon before (key = rounded vertex positions)
    def poly_key(co_list): return tuple(sorted(tuple(round(c, 5) for c in v) for v in co_list))
    CN0 = {}
    for pg in me.polygons:
        CN0[poly_key([VW[i] for i in pg.vertices])] = [tuple(CN[l].vector) for l in pg.loop_indices]
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    def freg(f): return all(abs(v.co.x) < 0.25 and 19.95 < v.co.y < 20.55 and v.co.z < 2.75 for v in f.verts)
    nf0 = len(bm.faces); nbd0 = sum(1 for ed in bm.edges if len(ed.link_faces) == 1)
    REG = [f for f in bm.faces if freg(f)]; R['hp']['region_faces'] = len(REG)
    for k in range(K):
        a3, b3 = S[k], S[(k + 1) % K]
        if (b3 - a3).length < 1e-6: continue
        pn = (b3 - a3).cross(RN).normalized(); a2, b2 = Q[k], Q[(k + 1) % K]; ab = b2 - a2; L2 = ab.dot(ab)
        geo = []
        for f in REG:
            if not f.is_valid or not freg(f): continue
            P2 = [to2(v.co) for v in f.verts]
            ds = [(p_ - a3).dot(pn) for p_ in (v.co for v in f.verts)]
            if min(ds) > -1e-7 or max(ds) < 1e-7: continue                       # the plane does not cross this face
            us = [(p_ - a2).dot(ab) / L2 for p_ in P2]
            if max(us) < -0.05 or min(us) > 1.05: continue                         # far from this segment
            geo.append(f)
        if not geo: continue
        gl = list({x for f in geo for x in list(f.edges) + list(f.verts)}) + geo
        bmesh.ops.bisect_plane(bm, geom=gl, dist=1e-6, plane_co=a3, plane_no=pn)
        REG = [f for f in bm.faces if freg(f)]
    dele = [f for f in REG if f.is_valid and inside(to2(f.calc_center_median()), 0.0) and all(inside(to2(v.co), 0.0006) for v in f.verts)]
    R['hp']['skin_faces_deleted'] = len(dele)
    bmesh.ops.delete(bm, geom=dele, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bnd = [ed for ed in bm.edges if len(ed.link_faces) == 1]
    off = max(bdist(to2(v.co)) for ed in bnd for v in ed.verts) if bnd else 9
    R['hp'].update(skin_faces=[nf0, len(bm.faces)], boundary_edges=[nbd0, len(bnd)], boundary_off_outline_mm=round(off * 1000, 3))
    if not bnd or off > 0.0008: R['problems'].append('skin hole boundary off the outline (%.2f mm) or missing' % (off * 1000))
    R['hp']['boundary_offenders'] = sorted({tuple(round(c, 4) for c in v.co) for ed in bnd for v in ed.verts if bdist(to2(v.co)) > 0.0008})[:12]
    bm.to_mesh(me); bm.free(); me.update()
    # custom normals of the untouched polygons must be unchanged
    CN1 = me.corner_normals; worst = 0.0; nchk = 0
    for pg in me.polygons:
        k_ = poly_key([me.vertices[i].co for i in pg.vertices])
        if k_ in CN0:
            nchk += 1
            for l, n0 in zip(pg.loop_indices, CN0[k_]): worst = max(worst, (Vector(CN1[l].vector) - Vector(n0)).length)
    R['hp'].update(skin_polys_unchanged=nchk, skin_custom_normal_max_diff=round(worst, 6))
    if worst > 5e-3: R['problems'].append('skin custom normals changed (%.4f)' % worst)       # int16 encoding round trip ~0.002
    # recess: walls + roof (M_BayPrimer) + the connector parts moved in
    rec_ = O['FUS_HpAirRecess']; rme = rec_.data; assert rec_.matrix_world.is_identity and not rec_.animation_data
    rn_ = [m.name for m in rme.materials]
    bm = bmesh.new(); bm.from_mesh(rme)
    old_sheet = [f for f in bm.faces if rn_[f.material_index] == 'M_WellDark']
    R['hp']['old_sheet_faces'] = len(old_sheet)
    bmesh.ops.delete(bm, geom=old_sheet, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.translate(bm, vec=DL, verts=list(bm.verts))
    if 'M_BayPrimer' not in rn_: rme.materials.append(D.materials['M_BayPrimer']); rn_.append('M_BayPrimer')
    iP = rn_.index('M_BayPrimer')
    T_ = [bm.verts.new(p + RN * 0.0003) for p in S]
    Bw = [bm.verts.new(p - RN * (p - Rf).dot(RN)) for p in S]
    Br = [bm.verts.new(p - RN * (p - Rf).dot(RN)) for p in S]
    cen2 = sum(Q, Vector((0, 0))) / K
    wall = []
    for k in range(K):
        k1 = (k + 1) % K
        if (S[k1] - S[k]).length < 1e-6: continue
        f = bm.faces.new([T_[k], T_[k1], Bw[k1], Bw[k]]); f.material_index = iP; f.smooth = True; wall.append(f)
    roof = bm.faces.new(Br); roof.material_index = iP; roof.smooth = False
    bm.normal_update()
    for f in wall:
        if f.normal.dot((RL + tx * cen2.x + ty * cen2.y) - f.calc_center_median()) < 0: f.normal_flip()
    if roof.normal.dot(RN) < 0: roof.normal_flip()
    for L_ in bm.loops.layers.uv.values():
        for f in wall + [roof]:
            for l in f.loops: l[L_].uv = (0.5, 0.5)
    bm.normal_update(); bm.to_mesh(rme); bm.free(); rme.validate(); rme.update()
    # door shut / opening vs the new recess; skin around the hole vs the closed door
    door = O['FUS_HpAirDoor']; rt = BVHTree.FromPolygons([v.co.copy() for v in rme.vertices], [tuple(pg.vertices) for pg in rme.polygons])
    clr = {}
    for f in (0, 5, 10, 20, 40, 60, 80, 100):
        Md = mat_at(door, f); dt = BVHTree.FromPolygons([Md @ v.co for v in door.data.vertices], [tuple(pg.vertices) for pg in door.data.polygons])
        clr[f] = len(dt.overlap(rt))
    conn = [rme.vertices[i].co for pg in rme.polygons if rn_[pg.material_index] != 'M_BayPrimer' for i in pg.vertices]
    R['hp'].update(walls=len(wall), depth_mm=round(DEPTH * 1000, 1), connector_tip_inside_skin_mm=round(-max((c - RL).dot(RN) for c in conn) * 1000, 1),
                   door_overlap_faces=clr, axis=[round(x, 4) for x in RN], skin_point=[round(x, 4) for x in RL])
    if R['hp']['connector_tip_inside_skin_mm'] < 5: R['problems'].append('HP connector not inside the skin: %r' % R['hp']['connector_tip_inside_skin_mm'])
    # the door is hinged on its own aft edge 1.2 mm proud of the skin and the opening edge is 6 mm inside it: while the door swings through
    # 0-30 deg its 4 mm shell passes over the aft wall rim (transient, at the hinge, under 3 mm) - only the open pose must be clear
    if any(v for f, v in clr.items() if f >= 60): R['problems'].append('door touches the recess when open: %r' % clr)
    rec_['detail'] = ('Recess behind the HP ground-connection door (v1.99SQ: real opening cut through the tail-cone skin along the door outline - 3 mm, '
                      'primer walls / roof 72 mm deep) with the 3 in HP connector (flange, body, poppet, 3 bayonet lugs) on the APU bleed line (T-PN p9), '
                      'poppet face 15 mm inside the skin.  Always drawn (the door covers it).  ESTIMATED')
    rec_['sq'] = TAG
    # air-start hose: coupling (first 104 vertices) moved with the connector, hose regenerated from the new coupling end
    newh = tube_pts(hose_pts(E0o + DL), 0.052, 12)
    for i in range(104): hme.vertices[i].co = hme.vertices[i].co + DL
    for i in range(876): hme.vertices[104 + i].co = Vector(newh[i])
    hme.update()
    hose['sq'] = '%s: coupling / hose end moved %.1f mm in with the HP connector' % (TAG, DL.length * 1000)
    CHG |= {'FUS_Fuselage', 'FUS_HpAirRecess', 'GSE_ASU_Hose'}

    # ------------------------------------------------------------------------------------------------ 3. GPU plug + cable end
    GPU_M = Matrix.Translation(Vector((2.60, 2.00, GZ))) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
    o_ = tuple(GPU_M @ Vector((0.95, 0.76, 1.00)))
    CTRL0 = [o_, (o_[0] - 0.08, o_[1] + 0.20, 1.20), (1.55, 3.45, GZ + 0.03), (1.42, 3.80, GZ + 0.25), (1.34, 4.00, 1.55), (1.24, 4.03, 1.90), (1.18, 4.03, 1.92)]
    cab = O['GSE_GPU_Cable']; me = cab.data
    assert cab.matrix_world.is_identity
    mnames = [m.name for m in me.materials]; iB, iC = mnames.index('M_GSE_Black'), mnames.index('M_GSE_Cable')
    co = np.array([tuple(v.co) for v in me.vertices]); NC = 49 * 10
    old = tube_pts(spline(CTRL0, 8), 0.025, 10)
    R['gpu'] = {'cable_regen_max_err_mm': round(float(np.abs(old - co[:NC]).max()) * 1000, 4), 'verts_before': len(me.vertices)}
    if R['gpu']['cable_regen_max_err_mm'] > 0.1: raise RuntimeError('cable vertices do not match gse_build.py spline / tube: %r' % R['gpu'])
    rec = O['FUS_ExtPwrRecess']; Mr = rec.matrix_world; N3 = Mr.to_3x3().inverted().transposed(); nref = Vector((0.869, 0.007, -0.494)).normalized()
    cf = [(p.area, Mr @ p.center, (N3 @ p.normal).normalized()) for p in rec.data.polygons
          if rec.material_slots[p.material_index].name == 'M_ConnDark' and (N3 @ p.normal).normalized().dot(nref) > 0.99]
    area, F_, n_ = max(cf, key=lambda x: x[0])
    e3 = n_; e1 = (Vector((0, 1, 0)) - n_ * n_.y).normalized(); e2 = e3.cross(e1)
    Mp = Matrix(((e1.x, e2.x, e3.x, F_.x), (e1.y, e2.y, e3.y, F_.y), (e1.z, e2.z, e3.z, F_.z), (0, 0, 0, 1)))
    E_new = F_ + n_ * 0.145
    CTRL1 = CTRL0[:4] + [(1.31, 4.04, 1.45), tuple(E_new + n_ * 0.10), tuple(E_new)]
    new = tube_pts(spline(CTRL1, 8), 0.025, 10)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    plug = [v for v in bm.verts if v.link_faces and all(f.material_index == iB for f in v.link_faces)]
    cabv = [v for v in bm.verts if v.link_faces and all(f.material_index == iC for f in v.link_faces)]
    assert len(plug) == 32 and len(cabv) == NC and sorted(v.index for v in cabv) == list(range(NC)), (len(plug), len(cabv))
    uvl = list(bm.loops.layers.uv.values()); uvmean = {}
    for L_ in uvl:
        us = [l[L_].uv.copy() for v in plug for f in v.link_faces for l in f.loops if l.vert == v]
        uvmean[L_.name] = sum(us, Vector((0, 0))) / len(us)
    for i in range(NC): bm.verts[i].co = Vector(new[i])
    bmesh.ops.delete(bm, geom=plug, context='VERTS')
    before = set(bm.verts)
    def box(x0, x1, y0, y1, z0, z1, bev, seg=2):
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res['verts']: v.co = Vector((x0 + (v.co.x + .5) * (x1 - x0), y0 + (v.co.y + .5) * (y1 - y0), z0 + (v.co.z + .5) * (z1 - z0)))
        es = list({e for v in res['verts'] for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=es + res['verts'], offset=bev, offset_type='OFFSET', segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    box(-0.0625, 0.0625, -0.0425, 0.0425, 0.001, 0.090, 0.010)                      # plug body over the receptacle
    box(-0.0665, 0.0665, -0.0465, 0.0465, 0.050, 0.072, 0.006)                      # grip band
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.031, radius2=0.026, depth=0.062,
                          matrix=Matrix.Translation(Vector((0, 0, 0.119))))         # strain relief (e3 0.088 .. 0.150)
    newv = [v for v in bm.verts if v not in before]
    bmesh.ops.transform(bm, matrix=Mp, verts=newv)
    newf = list({f for v in newv for f in v.link_faces})
    bmesh.ops.recalc_face_normals(bm, faces=newf); bm.normal_update()
    for f in newf:
        f.material_index = iB; f.smooth = not any(abs(f.normal.dot(e)) > 0.999 for e in (e1, e2, e3))   # flat box faces / caps, smooth bevels + cone
        for l in f.loops:
            for L_ in uvl: l[L_].uv = uvmean[L_.name]
    bm.to_mesh(me); bm.free(); me.validate(); me.update()
    plugW = [Vector(Mp @ Vector(p)) for p in [(sx * 0.0665, sy * 0.0465, z) for sx in (-1, 1) for sy in (-1, 1) for z in (0.001, 0.090)]]
    loc_ = [((p - F_).dot(e1), (p - F_).dot(e2), (p - F_).dot(e3)) for p in plugW]
    # pocket walls (receptacle-local): sides from the recess faces whose normal is +-e1 / +-e2
    walls = {}
    for p in rec.data.polygons:
        if rec.material_slots[p.material_index].name != 'M_WellDark': continue
        c = Mr @ p.center; nn = (N3 @ p.normal).normalized()
        for k, e in (('e1', e1), ('e2', e2)):
            if abs(nn.dot(e)) > 0.99: walls.setdefault(k, []).append(round((c - F_).dot(e), 4))
    R['gpu'].update(receptacle_face=[round(x, 4) for x in F_], axis=[round(x, 3) for x in n_], face_cm2=round(area * 1e4, 1),
                    plug_local_box=[[round(min(l[i] for l in loc_), 4), round(max(l[i] for l in loc_), 4)] for i in range(3)],
                    pocket_walls=walls, cable_end=[round(x, 4) for x in E_new], verts_after=len(me.vertices), plug_new_verts=len(newv),
                    old_plug_offset_mm=round((Vector((1.135, 4.03, 1.92)) - (F_ + n_ * 0.05)).length * 1000, 1))
    for k, lim in (('e1', 0.0665), ('e2', 0.0465)):
        ws = walls.get(k, [])
        if ws and min(abs(x) for x in ws) < lim + 0.003: R['problems'].append('plug touches the pocket wall %s %r' % (k, ws))
    # cable centreline clearance (door open = frame 100) - the last 4 rows run into the strain relief by design
    sc.frame_set(100); bpy.context.view_layer.update()
    T_ = world_bvh(['FUS_Fuselage', 'FUS_ExtPwrDoor', 'FUS_ExtPwrRecess', 'GSE_GPU'])
    P1 = spline(CTRL1, 8); cl = [T_.find_nearest(Vector(p))[3] for p in P1[4:-4]]          # the ends touch the GPU outlet / plug by design
    sc.frame_set(0); bpy.context.view_layer.update()
    R['gpu']['cable_min_clear_mm'] = round((min(cl) - 0.025) * 1000, 1); R['gpu']['cable_min_row'] = 4 + int(np.argmin(cl)); R['gpu']['rows'] = len(P1)
    R['gpu']['cable_min_z'] = round(min(p[2] for p in P1) - 0.025, 4)
    if min(cl) < 0.025 + 0.003: R['problems'].append('cable clearance %.1f mm at row %d' % ((min(cl) - 0.025) * 1000, 4 + int(np.argmin(cl))))
    cab['sq_plug'] = '%s: plug seated on the receptacle axis (body / grip band / strain relief), cable end re-run (CTRL %r)' % (TAG, [tuple(round(x, 4) for x in p) for p in CTRL1[4:]])
    CHG.add('GSE_GPU_Cable')

    # ------------------------------------------------------------------------------------------------ checks + save
    FP1 = {o.name: fp(o) for o in O if o.library is None}
    R['changed_meshes'] = sorted(k for k in set(FP0) | set(FP1) if FP0.get(k) != FP1.get(k))
    if set(R['changed_meshes']) - CHG: R['problems'].append('unexpected mesh changes: %r' % sorted(set(R['changed_meshes']) - CHG))
    R['counts'] = dict(objects=[n_obj0, len(O)], materials=[n_mat0, len(D.materials)], actions=[n_act0, len(D.actions)])
    if len(O) != n_obj0 or len(D.materials) != n_mat0 or len(D.actions) != n_act0: R['problems'].append('counts %r' % R['counts'])
    sc.frame_set(0)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['src_unchanged'] = md5f(D.filepath) == R['base_md5']
    R['new_md5'] = md5f(OUT); R['ok'] = not R['problems'] and R['src_unchanged']
    R['chain'] = 'sq_build.py (main %s) -> %s' % (R['base_md5'][:8], os.path.basename(OUT))
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('SQ_BUILD', R.get('ok'))
