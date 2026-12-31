# DO328JET - cockpit audit fixes, pass 1 r4 (2026-10-29; r4 = A3 dropped, the author: "Go for the audit fixes and handle nice job").
# Findings: claude/cockpit_audit_p1_20261029.md (sheet cockpit_audit_p1.jpg).  Geometry only, no new objects, no anim / node change.
#   A2  NLG_Bay roof (+ NLG_BayPlumbing) showed 0.7-2 cm above the cockpit floor beside the pedestal (STA 2.86-3.79): the part of the
#       bay above WL 1.975 is squashed into 1.975..1.988 (under the floor top 1.992) aft of the footwell bulkhead (ramp STA 2.802-2.838,
#       hidden behind CKPT_FootwellFwd; the first roof station aft of it, 2.841, is fully down).  Nothing below WL 1.975 moves (gear clearances unchanged).  Exterior parts.
#   A1  pedestal rim notch (V at STA ~3.56 between the front face and the quadrant hump): the side-wall top edge and the rim tube
#       (CKPT_PedestalTrim) follow one smooth monotone curve over the groove (steep line -> concave fillet -> shelf -> convex fillet ->
#       quadrant slope).  The top surface is bisected 8 / 9 mm inside the outline so only the rim strip rises; the groove between the
#       front panels and the hump stays (a 0.5 mm channel wall just under the rim's inner edge).  Rim rings are re-oriented, not sheared.
#   A3  (r4: DROPPED - the author 2026-10-29: the pedestal / main panel gap stays, they are two separate parts and look that way in real life)
#   B1  (i) centre-post moulding (CKPT_WinMould, post end ring at STA 2.95) extended 218 mm down its axis to the coaming front edge, over the top of
#       the lower post lining (closes the band where the exterior skin showed); (ii) CKPT_GSCoaming front edge carried forward along
#       (ii) a dark sill seal ribbon from the coaming front edge to the glass over the skin sill (the white sill strip).
#   B2  glareshield / end-slab seam at BL +-0.47: both open ends capped (faces added to CKPT_GSEnd5_Slab_L/R; the glareshield keeps
#       its topology / sidedness).
#   B3  footwell bulkhead upper-outboard corners: closed filler prism (inside the bulkhead plate) up to the AirflowSide panel.
#   B4  RH walkway: CKPT_FloorWalkway edge at BL -0.310 moved under the riser wall (-0.3125).
#   blender -b <main copy> --factory-startup --python fix_audit1.py -- preview <out.npz> | save <out.blend> <report.json> | none
import bpy, bmesh, math, json, time, sys, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ARGS = globals().get('FX_ARGS') or (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['none'])
MODE = ARGS[0]; T0 = time.time(); R = {'warn': []}; TOUCH = []
scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0); vl.update()
OB = bpy.data.objects
def W(o): return o.matrix_world
def world_bvh(o, evaluated=True):
    if evaluated:
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    else: me = o.data
    V = [o.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
    if evaluated: oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
def smoothstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)
def closed_info(me):
    bm = bmesh.new(); bm.from_mesh(me); nb = sum(1 for e in bm.edges if len(e.link_faces) != 2); vol = bm.calc_volume(signed=True); bm.free()
    return nb, round(vol, 7)
def touch(n):
    if n not in TOUCH: TOUCH.append(n)

# ======================================================================== A2  NLG bay roof squash
Z0, ZT = 1.975, 1.988
bay = OB.get('NLG_Bay'); plb = OB.get('NLG_BayPlumbing')
if bay and plb:
    BV = np.array([W(bay) @ v.co for v in bay.data.vertices])
    m = (np.abs(BV[:, 0]) < 0.30) & (BV[:, 1] > 2.80) & (BV[:, 1] < 3.82)
    ys = np.arange(2.800, 3.822, 0.004); prof = np.full(len(ys), np.nan)
    for i, y in enumerate(ys):
        s = m & (np.abs(BV[:, 1] - y) <= 0.004)
        if s.any(): prof[i] = BV[s, 2].max()
    ok = ~np.isnan(prof); prof = np.interp(ys, ys[ok], prof[ok])
    prof = np.maximum.reduce([prof, np.roll(prof, 1), np.roll(prof, -1)])         # never below a neighbour bin (covers vertices between bins)
    def zroof(y): return float(np.interp(y, ys, prof))
    st = {}
    for o in (bay, plb):
        M = W(o); Mi = M.inverted(); n = 0; zmax_before = -9; zmax_after = -9
        for v in o.data.vertices:
            p = M @ v.co
            if p.y < 2.802 or p.z <= Z0: continue
            zr = max(zroof(p.y), p.z + 1e-6)
            sf = min(1.0, (ZT - Z0) / (zr - Z0)); s = 1.0 - smoothstep(2.802, 2.838, p.y) * (1.0 - sf)
            zn = Z0 + (p.z - Z0) * s
            if p.y >= 2.862: zmax_before = max(zmax_before, p.z); zmax_after = max(zmax_after, zn)
            v.co = Mi @ Vector((p.x, p.y, zn)); n += 1
        o.data.update(); touch(o.name)
        o['fix_audit1'] = 'A2 2026-10-29: part above WL %.3f squashed into %.3f..%.3f aft of STA 2.86 (under the cockpit floor top 1.992)' % (Z0, Z0, ZT)
        st[o.name] = dict(moved=n, zmax_aft_2862_before=round(zmax_before, 4), zmax_aft_2862_after=round(zmax_after, 4), closed=closed_info(o.data))
    R['A2'] = st
else: R['warn'].append('A2 objects missing')

# ======================================================================== A1  pedestal rim / side-wall profile over the groove
ped = OB.get('CKPT_Pedestal'); trim = OB.get('CKPT_PedestalTrim')
if ped and trim:
    M = W(ped); Mi = M.inverted()
    PV = [M @ v.co for v in ped.data.vertices]
    # top-outline vertices (side-wall top edge) on the L side: largest |x| among the z > 2.30 vertices of each station
    cand = [(i, p) for i, p in enumerate(PV) if p.x > 0.14 and p.z > 2.30 and 3.48 < p.y < 3.66]
    OUT_L = []
    for i, p in cand:                               # keep a point only if no candidate within +-3 mm in y lies > 2 mm further out
        xm = max(q.x for j, q in cand if abs(q.y - p.y) <= 0.003)
        if p.x >= xm - 0.002: OUT_L.append(p)
    OUT_L.sort(key=lambda p: p.y)
    _u = []
    for p in OUT_L:
        if not _u or abs(p.y - _u[-1].y) > 1e-5: _u.append(p)
    OUT_L = _u
    oy = np.array([p.y for p in OUT_L]); oz = np.array([p.z for p in OUT_L]); ox = np.array([p.x for p in OUT_L])
    def zold(y): return float(np.interp(y, oy, oz))
    def xout(y): return float(np.interp(y, oy, ox))
    def fit(y0, y1):
        s = (oy >= y0) & (oy <= y1); A = np.vstack([oy[s], np.ones(s.sum())]).T; return np.linalg.lstsq(A, oz[s], rcond=None)[0]
    b1, a1 = fit(3.515, 3.546)                     # steep front face   z = a1 + b1 y
    b2, a2 = fit(3.586, 3.602)                     # quadrant slope     z = a2 + b2 y
    sb = (oy > 3.562) & (oy < 3.590); yb = float(oy[sb][np.argmax(oz[sb])]); zb = float(oz[sb].max())
    b0 = -0.05; a0 = (zb - 0.0008) - b0 * yb          # shelf              z = a0 + b0 y  (passes 0.8 mm under the bump top)
    def inter(aa, bb, cc, dd): y = (cc - aa) / (bb - dd); return Vector((y, aa + bb * y))
    C1 = inter(a1, b1, a0, b0); C2 = inter(a0, b0, a2, b2)
    def unit(b): v = Vector((1.0, b)); return v / v.length
    r1, r2 = 0.006, 0.008
    F1 = (C1 - unit(b1) * r1, C1, C1 + unit(b0) * r1); F2 = (C2 - unit(b0) * r2, C2, C2 + unit(b2) * r2)
    def bez_z(F, y):                                # quadratic Bezier (y monotone): solve y(t) = y
        P0, P1, P2 = F; A_ = P0.x - 2 * P1.x + P2.x; B_ = 2 * (P1.x - P0.x); C_ = P0.x - y
        if abs(A_) < 1e-12: t = -C_ / B_
        else:
            d = math.sqrt(max(B_ * B_ - 4 * A_ * C_, 0.0)); t = (-B_ + d) / (2 * A_)
            if not (-1e-6 <= t <= 1 + 1e-6): t = (-B_ - d) / (2 * A_)
        t = min(max(t, 0.0), 1.0); return (1 - t) ** 2 * P0.y + 2 * (1 - t) * t * P1.y + t * t * P2.y
    YA, YB = F1[0].x, F2[2].x
    def znew(y):
        if y <= YA or y >= YB: return zold(y)
        if y <= F1[2].x: return bez_z(F1, y)
        if y < F2[0].x: return a0 + b0 * y
        return bez_z(F2, y)
    def dz(y): return 0.0 if (y <= YA or y >= YB) else znew(y) - zold(y)
    prof_chk = [[round(y, 4), round(zold(y), 4), round(znew(y), 4)] for y in np.linspace(YA - 0.004, YB + 0.004, 23)]
    mono = all(prof_chk[i + 1][2] <= prof_chk[i][2] + 1e-5 for i in range(len(prof_chk) - 1))
    R['A1_profile'] = dict(steep=[round(a1, 4), round(b1, 4)], quad=[round(a2, 4), round(b2, 4)], bump=[round(yb, 4), round(zb, 4)], C1=[round(C1.x, 4), round(C1.y, 4)],
                           C2=[round(C2.x, 4), round(C2.y, 4)], band=[round(YA, 4), round(YB, 4)], monotone=mono, max_raise_mm=round(max(dz(y) for y in np.linspace(YA, YB, 200)) * 1000, 2),
                           max_lower_mm=round(min(dz(y) for y in np.linspace(YA, YB, 200)) * 1000, 2), table=prof_chk)
    # --- pedestal: bisect the top faces 8 and 9 mm inside the outline, then raise the outline strip
    yl, yh = YA - 0.003, YB + 0.003
    ysel = np.linspace(yl, yh, 9); xs_ = np.array([xout(y) for y in ysel]); kx = np.polyfit(ysel, xs_, 1)   # outline in plan: x = kx0 y + kx1
    dirL = Vector((kx[0], 1.0, 0.0)).normalized(); nL = Vector((1.0, -kx[0], 0.0)).normalized()          # nL points outboard (L side)
    def inward(p):                                  # distance inside the (local straight) outline, both sides
        q = Vector((abs(p.x), p.y, 0.0)); x0 = kx[0] * p.y + kx[1]; return (Vector((x0, p.y, 0)) - q).dot(nL)
    bm = bmesh.new(); bm.from_mesh(ped.data); bm.verts.ensure_lookup_table()
    n_before = len(bm.verts)
    def band_faces():
        out = []
        for f in bm.faces:
            ws = [M @ v.co for v in f.verts]
            if max(p.y for p in ws) < yl or min(p.y for p in ws) > yh: continue
            nw = (M.to_3x3().inverted().transposed() @ f.normal).normalized()
            if nw.z < 0.3 or min(p.z for p in ws) < 2.28: continue
            out.append(f)
        return out
    cuts = 0
    for side in (1, -1):
        for dd in (0.008, 0.009):
            fs = band_faces(); geom = list(set([e for f in fs for e in f.edges])) + fs + list(set([v for f in fs for v in f.verts]))
            y0 = (yl + yh) / 2; x0 = (kx[0] * y0 + kx[1]) - dd / nL.x
            pw = Vector((side * x0, y0, 2.35)); nw = Vector((side * nL.x, nL.y, 0.0))
            pl = Mi @ pw; nl = (M.to_3x3().transposed() @ nw).normalized()
            res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-7, plane_co=pl, plane_no=nl, clear_outer=False, clear_inner=False)
            cuts += len([g for g in res['geom_cut'] if isinstance(g, bmesh.types.BMVert)])
    bm.verts.ensure_lookup_table(); raised = 0; maxr = 0.0
    for v in bm.verts:
        p = M @ v.co
        if not (YA < p.y < YB) or abs(p.x) < 0.10: continue
        if p.z < zold(p.y) - 0.003: continue          # side-wall bottom rows / anything under the top edge
        if inward(p) > 0.0085: continue
        d = dz(p.y)
        if abs(d) < 1e-7: continue
        v.co = Mi @ Vector((p.x, p.y, p.z + d)); raised += 1; maxr = max(maxr, d)
    bm.to_mesh(ped.data); bm.free(); ped.data.update(); touch(ped.name)
    R['A1_pedestal'] = dict(verts_before=n_before, verts_after=len(ped.data.vertices), bisect_new_verts=cuts, raised=raised, max_raise_mm=round(maxr * 1000, 2),
                            outline_fit=[round(kx[0], 4), round(kx[1], 4)], boundary_edges=closed_info(ped.data)[0])
    # --- rim tube rings (two 102 x 10 + 2 cap-centre tubes): move each ring centre by dz(y), re-orient the ring to the new path
    Mt = W(trim); Mti = Mt.inverted(); bm = bmesh.new(); bm.from_mesh(trim.data); bm.verts.ensure_lookup_table()
    seen = set(); comps = []
    for v0 in bm.verts:
        if v0.index in seen: continue
        stack = [v0]; comp = []
        while stack:
            v = stack.pop()
            if v.index in seen: continue
            seen.add(v.index); comp.append(v.index)
            for e in v.link_edges: stack.append(e.other_vert(v))
        comps.append(sorted(comp))
    tubes = [c for c in comps if len(c) > 500]; trs = {}
    for c in tubes:
        ring_idx = c[:1020]; extra = c[1020:]
        Pw = [Mt @ bm.verts[i].co for i in ring_idx]
        rings = [Pw[k * 10:(k + 1) * 10] for k in range(102)]
        spread = max(max((p - sum(r, Vector()) / 10).length for p in r) for r in rings)
        if spread > 0.009 or len(c) != 1022: R['warn'].append('trim tube layout unexpected (%d verts, spread %.4f)' % (len(c), spread)); continue
        Cs = [sum(r, Vector()) / 10 for r in rings]; Cn = [cc + Vector((0, 0, dz(cc.y))) for cc in Cs]
        def tang(L, k): a = L[max(k - 1, 0)]; b = L[min(k + 1, len(L) - 1)]; return (b - a).normalized()
        moved = 0
        for k in range(102):
            if abs(dz(Cs[k].y)) < 1e-7 and (k == 0 or abs(dz(Cs[k - 1].y)) < 1e-7) and (k == 101 or abs(dz(Cs[k + 1].y)) < 1e-7): continue
            t0 = tang(Cs, k); t1 = tang(Cn, k)
            a0_ = Vector((0, 0, 1)).cross(t0).normalized(); b0_ = t0.cross(a0_)
            a1_ = Vector((0, 0, 1)).cross(t1).normalized(); b1_ = t1.cross(a1_)
            for j in range(10):
                d = rings[k][j] - Cs[k]
                pn = Cn[k] + t1 * d.dot(t0) + a1_ * d.dot(a0_) + b1_ * d.dot(b0_)
                bm.verts[ring_idx[k * 10 + j]].co = Mti @ pn
            moved += 1
        trs['tube_%.3f' % Cs[0].x] = dict(rings_moved=moved, spread_mm=round(spread * 1000, 2))
    bm.to_mesh(trim.data); bm.free(); trim.data.update(); touch(trim.name)
    R['A1_trim'] = dict(tubes=trs, closed=closed_info(trim.data))
    ped['fix_audit1'] = 'A1 2026-10-29: side-wall top edge smoothed over the front-face / quadrant groove (band STA %.3f-%.3f, max +%.1f mm), top bisected 8/9 mm inside the outline' % (YA, YB, R['A1_profile']['max_raise_mm'])
    trim['fix_audit1'] = 'A1 2026-10-29: rim rings follow the smoothed side-wall profile (re-oriented, not sheared)'
else: R['warn'].append('A1 objects missing')

# ======================================================================== A3  pedestal top front edge into the panel lip
pnl = OB.get('CKPT_Panel')
DO_A3 = False                                       # r4: the author keeps the pedestal / panel gap
if DO_A3 and ped and pnl:
    M = W(ped); Mi = M.inverted(); bm = bmesh.new(); bm.from_mesh(ped.data); bm.verts.ensure_lookup_table()
    front = [v for v in bm.verts if (M @ v.co).y < 3.3250 and (M @ v.co).z > 2.505]
    bpan = world_bvh(pnl); out = []
    for v in front:
        p = M @ v.co; best = None
        for e in v.link_edges:
            w = e.other_vert(v); q = M @ w.co
            if q.y > p.y + 0.001 and abs(q.x - p.x) < 0.002 and q.z > 2.49:
                if best is None or q.y < best.y: best = q
        if best is None: R['warn'].append('A3: no next-row vertex for %s' % str(p)); continue
        d = (p - best).normalized(); pn = p + d * 0.009
        hits = 0; o_ = pn.copy()                     # inside the panel? (ray parity, +X)
        for _ in range(40):
            loc, nrm, idx, dist = bpan.ray_cast(o_ + Vector((1e-5, 0, 0)), Vector((1, 0, 0)), 3.0)
            if loc is None: break
            hits += 1; o_ = loc
        v.co = Mi @ pn; out.append(dict(old=[round(c, 4) for c in p], new=[round(c, 4) for c in pn], inside_panel=bool(hits % 2)))
    bm.to_mesh(ped.data); bm.free(); ped.data.update()
    R['A3'] = out
elif DO_A3: R['warn'].append('A3 objects missing')
else: R['A3'] = 'skipped (the author: keep the gap)'

# ======================================================================== B1 (i)  centre-post moulding down to the coaming
wm = OB.get('CKPT_WinMould')
if wm:
    M = W(wm); Mi = M.inverted(); AX = Vector((0.0, -0.747, -0.665)).normalized(); S = 0.218     # r3: end at STA 2.787 = coaming front edge
    ring = [v for v in wm.data.vertices if abs((M @ v.co).y - 2.95) < 0.0006 and abs((M @ v.co).x) < 0.056 and 2.92 < (M @ v.co).z < 3.005]
    if len(ring) != 32: R['warn'].append('B1i: post end ring has %d verts (expected 32) - skipped' % len(ring))
    else:
        for v in ring: v.co = Mi @ ((M @ v.co) + AX * S)
        wm.data.update(); touch(wm.name)
        wm['fix_audit1'] = 'B1 2026-10-29: centre-post moulding end ring moved %.0f mm down its axis (STA 2.95 -> %.3f) to meet the coaming' % (S * 1000, 2.95 + AX.y * S)
        R['B1i'] = dict(ring=len(ring), new_end_y=round(2.95 + AX.y * S, 4), aft_bottom_z=round(min((M @ v.co).z for v in ring), 4))
# ======================================================================== B1 (ii)  sill seal ribbon: coaming front edge -> windshield
# The skin's window-cut sill rises in front of the coaming (white strip between the coaming and the glass); a dark rubber ribbon
# (island in CKPT_Seal_Windshield_L/R, M_SealRubber) runs from just under the coaming front edge, 2 mm over the skin, to 2.5 mm
# short of the glass inner surface.  The coaming itself is not changed.
co_ = OB.get('CKPT_GSCoaming'); glass = OB.get('GLASS_Cockpit'); fus = OB.get('FUS_Fuselage')
if co_ and glass and fus:
    vl.update()
    M = W(co_); bg = world_bvh(glass); bf = world_bvh(fus)
    bm = bmesh.new(); bm.from_mesh(co_.data); bm.verts.ensure_lookup_table()
    FR = []
    for v in bm.verts:
        if not v.is_boundary: continue
        p = M @ v.co
        if abs(p.x) > 0.468 or abs(p.x) < 0.062: continue
        inner = [e.other_vert(v) for e in v.link_edges if not e.is_boundary]
        if not inner: continue
        w = max(inner, key=lambda u: (M @ u.co).y - p.y); q = M @ w.co
        if q.y - p.y < 0.01: continue
        dh = Vector((p.x - q.x, p.y - q.y, 0.0)).normalized()
        T = None; sk = None; found = False
        for k in range(0, 26):                         # walk forward in 1 mm steps (2 mm over the skin) until 2.5 mm from the glass
            c = p + dh * (k * 0.001)
            hit = bf.ray_cast(Vector((c.x, c.y, c.z + 0.02)), Vector((0, 0, -1)), 0.05)
            if hit[0] is None:
                if T is None: continue                  # not over the skin's sill return yet
                break
            sk = hit[0].z; pt = Vector((c.x, c.y, sk + 0.002))
            g = bg.find_nearest(pt, 0.05)
            if g[0] is not None and g[3] <= 0.0025: T = pt; found = True; break      # 2.5 mm from the glass (also stops before running under it)
            T = pt
        if not found or T is None or (T - p).length < 0.003: continue       # glass not reached within 25 mm: no ribbon at this point
        FR.append((p, T, dh))
    bm.free()
    for sd, sn in ((1, 'CKPT_Seal_Windshield_L'), (-1, 'CKPT_Seal_Windshield_R')):
        so = OB.get(sn)
        if not so: R['warn'].append('B1ii missing ' + sn); continue
        pts = sorted([f for f in FR if f[0].x * sd > 0], key=lambda f: abs(f[0].x))
        Msi = W(so).inverted(); sbm = bmesh.new(); sbm.from_mesh(so.data)
        A = [sbm.verts.new(Msi @ (f[0] - Vector((0, 0, 0.0005)))) for f in pts]; B = [sbm.verts.new(Msi @ f[1]) for f in pts]
        nf = 0
        for i in range(len(pts) - 1):
            if (pts[i + 1][0] - pts[i][0]).length > 0.05: continue
            sbm.faces.new((A[i], A[i + 1], B[i + 1], B[i])); nf += 1
        for fc in sbm.faces: pass
        sbm.to_mesh(so.data); sbm.free(); so.data.update(); touch(so.name)
        so['fix_audit1'] = 'B1 2026-10-29: sill seal ribbon (island) from the coaming front edge to the glass (covers the skin sill strip)'
        wid = [round((f[1] - f[0]).length * 1000, 1) for f in pts]
        R.setdefault('B1ii', {})[sn] = dict(points=len(pts), faces=nf, width_mm=[min(wid) if wid else None, max(wid) if wid else None])

# ======================================================================== B2  glareshield / end-slab seam caps
gs = OB.get('CKPT_Glareshield')
for sd, sn in ((1, 'CKPT_GSEnd5_Slab_L'), (-1, 'CKPT_GSEnd5_Slab_R')):
    sl = OB.get(sn)
    if not (gs and sl): R['warn'].append('B2 missing ' + sn); continue
    Ms = W(sl); Msi = Ms.inverted(); X = sd * 0.47
    bm = bmesh.new(); bm.from_mesh(sl.data); bm.verts.ensure_lookup_table()
    ends = [e for e in bm.edges if e.is_boundary and all(abs((Ms @ v.co).x - X) < 3e-4 for v in e.verts)]
    deg = {}
    for e in ends:
        for v in e.verts: deg[v] = deg.get(v, 0) + 1
    tips = [v for v, k in deg.items() if k == 1]; added = 0
    while len(tips) >= 2:                           # open chains: join the nearest pair of chain ends (front / aft)
        best = None
        for i in range(len(tips)):
            for j in range(i + 1, len(tips)):
                d_ = (tips[i].co - tips[j].co).length
                if best is None or d_ < best[0]: best = (d_, i, j)
        _, i, j = best; ends.append(bm.edges.new((tips[i], tips[j]))); added += 1
        tips = [t_ for k_, t_ in enumerate(tips) if k_ not in (i, j)]
    f0 = len(bm.faces); rs = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=ends)
    nf_slab = len(bm.faces) - f0
    newf = [g for g in rs['geom'] if isinstance(g, bmesh.types.BMFace)]
    # glareshield end loop (base mesh, world) -> island faces in the slab object
    Mg = W(gs); gbm = bmesh.new(); gbm.from_mesh(gs.data)
    gends = [e for e in gbm.edges if e.is_boundary and all(abs((Mg @ v.co).x - X) < 4e-4 for v in e.verts)]
    vmap = {}
    for e in gends:
        for v in e.verts:
            if v.index not in vmap: vmap[v.index] = bm.verts.new(Msi @ (Mg @ v.co))
    new_edges = [bm.edges.new((vmap[e.verts[0].index], vmap[e.verts[1].index])) for e in gends]
    gbm.free(); f1 = len(bm.faces)
    rg = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=new_edges)
    nf_gs = len(bm.faces) - f1
    for f in newf + [g for g in rg['geom'] if isinstance(g, bmesh.types.BMFace)]: f.material_index = 0
    bm.to_mesh(sl.data); bm.free(); sl.data.update(); touch(sl.name)
    sl['fix_audit1'] = 'B2 2026-10-29: inboard end capped + the glareshield end outline capped (island) at BL %+.2f' % X
    R.setdefault('B2', {})[sn] = dict(slab_end_edges=len(ends), joined=added, slab_cap_faces=nf_slab, gs_end_edges=len(gends), gs_cap_faces=nf_gs)

# ======================================================================== B3  footwell bulkhead corner fillers
fw = OB.get('CKPT_FootwellFwd')
if fw:
    M = W(fw); Mi = M.inverted(); bm = bmesh.new(); bm.from_mesh(fw.data)
    PR = [(0.7745, 2.090), (0.7745, 2.500), (0.6840, 2.500)]; Y0, Y1 = 2.8525, 2.8615
    for sd in (1, -1):
        vs = [bm.verts.new(Mi @ Vector((sd * x, y, z))) for y in (Y0, Y1) for (x, z) in PR]
        f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
        for idx in f: bm.faces.new([vs[i] for i in idx])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for fc in bm.faces: fc.material_index = 0
    bm.to_mesh(fw.data); bm.free(); fw.data.update(); touch(fw.name)
    fw['fix_audit1'] = 'B3 2026-10-29: closed filler prisms in the upper-outboard corners (inside the bulkhead plate, up to the AirflowSide panels)'
    R['B3'] = dict(closed=closed_info(fw.data), verts=len(fw.data.vertices))

# ======================================================================== B4  RH walkway edge under the riser wall
ww = OB.get('CKPT_FloorWalkway')
if ww:
    M = W(ww); Mi = M.inverted(); n = 0; yr = []
    for v in ww.data.vertices:
        p = M @ v.co
        if abs(p.x + 0.310) < 0.0006: v.co = Mi @ Vector((-0.3125, p.y, p.z)); n += 1; yr.append(p.y)
    ww.data.update(); touch(ww.name)
    ww['fix_audit1'] = 'B4 2026-10-29: RH edge at BL -0.310 moved to -0.3125 (under the riser wall; closed the slit to the fuselage)'
    R['B4'] = dict(moved=n, y=[round(min(yr), 3), round(max(yr), 3)] if yr else None)

# ======================================================================== checks + output
vl.update()
R['touched'] = TOUCH
R['tris'] = {n: sum(len(p.vertices) - 2 for p in OB[n].data.polygons) for n in TOUCH}
# A2 check: highest bay / plumbing point aft of STA 2.862 (evaluated)
if bay:
    mx = -9
    for o in (bay, plb):
        for v in o.data.vertices:
            p = W(o) @ v.co
            if p.y >= 2.862: mx = max(mx, p.z)
    R['A2_check_zmax'] = round(mx, 4)
R['t'] = round(time.time() - T0, 1)
def dump(path, names):
    arr = {}; meta = {}; dg = bpy.context.evaluated_depsgraph_get()
    for n in names:
        o = OB.get(n)
        if o is None: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles(); Mw = o.matrix_world
        T = [[tuple(Mw @ me.vertices[i].co) for i in t.vertices] for t in me.loop_triangles]
        arr[n + '__T'] = np.array(T, np.float32).reshape(-1, 3, 3); meta[n] = len(T); oe.to_mesh_clear()
    np.savez(path, **arr); json.dump(meta, open(path + '.json', 'w'))
if MODE == 'preview':
    dump(ARGS[1], TOUCH); json.dump(dict(ok=True, R=R), open(ARGS[1] + '.report.json', 'w'), indent=1, default=str)
elif MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=ARGS[1], compress=True)
    json.dump(dict(ok=True, R=R), open(ARGS[2], 'w'), indent=1, default=str)
print('FIX1_DONE', json.dumps(R, default=str)[:4000])
