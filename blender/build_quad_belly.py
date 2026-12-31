# DO328JET - EXTERIOR PASS step 4b (2026-10-16): belly / main-gear fairing FUS_BellyFairing (STA 7.70-13.75) as a clean quad shell.
# Same method as build_quad_dorsal.py / build_fusquad_aft.py:
#   * every vertex sampled from FUS_BellyFairing's own loft (fairing_geom.belly_ring: 78 rings x 124 points = 121 outer points from
#     the LH top attachment (u 0) round the keel (u 60) to the RH top attachment (u 120) + 3 INNER points that close the section
#     through the cabin and are removed today by CabinClear), so the shape is today's; open shell (no skin thickness, as today);
#   * columns = the loft's own 121 point lines plus the opening block lines; rings = the loft's rings plus the block bounds;
#   * openings as blocks of cells with quad frames (1:3 refinement in the first band) ending on the cutter outlines:
#       x-prisms on the flanks: HydA (L), HydB (R), O2Door (R), O2Service (R), LandLight L / R;
#       z-prisms on the bottom: LPAir (R), BrakeBay (keel);  O2Discharge (R, small tilted cylinder): its outer end projected
#       along its axis;  MLG bays L / R: bay (y-prism) + tyre well (z-prism) union - the outline is taken from today's evaluated
#       mesh (where today's bay walls meet the skin), with a 25 mm return lip along the cutter walls (M_BayPrimer) that backs the
#       well liners (MLG_WellLiner sits 2 mm in front of today's walls; the rest of today's walls is hidden behind the liners);
#   * today's other bays keep no walls (BaysClean deletes them) - jambs, liners, doors and the landing-light wells are separate;
#   * frames: block edge -> outline along rays to the outline's centroid (every outline is star-shaped except the brake bay, whose
#     beacon tab is reached by rays from the block edge, first hit from outside, with the frame lines fanned round the tab's two
#     corners); folded cells, if any, are relaxed (untangle); block bounds closer than MERGE_U share one column line;
#   * margins between neighbouring openings shrink to half the gap (HydA/B - MLG 20 mm, O2 door - O2 discharge 25 mm).
# Review: builds into the hidden collection QUAD_Belly; nothing existing is changed.  Objects: BELQ_Belly (shell),
# BELQ_Cur (today's evaluated fairing, comparison), wire twins.  INSTALL=True (the author 2026-10-16) parks it in EXT_Fuselage as FUS_BellyQuad (hidden).  exec() with optional REMOVE=True, KEEP_VISIBLE=True.
# Result in the global BELQ.
import bpy, bmesh, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); TAG = "quad_belly_v1"
COLL = "QUAD_Belly"; NAME = "BELQ_Belly"; SRC = "FUS_BellyFairing"
LP = 124; NO = 121; NU = NO-1; UK = NU/2.0       # loft points per ring (121 outer + 3 inner); u 0 = LH attachment, 60 keel, 120 RH
MARGIN = 0.035; MARGIN_MIN = 0.010; SNAP_U = 0.30; MERGE_U = 0.35
STEP_IN_Y = globals().get('STEP_IN_Y', 0.060); RING_MIN = 0.015
FRAME_STEP = globals().get('FRAME_STEP', 0.060); RELAX = 80; W_ARC = 2.5
LIP = 0.025
SIDE_CUTS = ['CUT_HydA', 'CUT_HydB', 'CUT_O2Door', 'CUT_O2Service', 'CUT_LandLight_L', 'CUT_LandLight_R']
BOT_CUTS = ['CUT_LPAir', 'CUT_BrakeBay']
RAY_CUTS = ['CUT_O2Discharge']
MLG = [('MLG_L', 1), ('MLG_R', -1)]
WEDGE_OPS = set(globals().get('WEDGE_OPS', []))
FAN_OPS = set(globals().get('FAN_OPS', ['CUT_BrakeBay']))
OUTIN_OPS = set(globals().get('OUTIN_OPS', ['CUT_BrakeBay']))
FSTEP = dict(globals().get('FSTEP', {'CUT_BrakeBay': 0.025}))   # per-opening frame step
CORNERS = set(globals().get('CORNERS', []))     # openings mapped corner-to-corner (+ Laplace relax); all others: radial frames
# (radial = block-edge points mapped along rays from the outline's centroid: every outline here is star-shaped, so no fold)
MIRROR = [('CUT_HydA', 'CUT_HydB'), ('CUT_LandLight_L', 'CUT_LandLight_R'), ('MLG_L', 'MLG_R')]
R = {'warn': []}

def kill_coll(name):
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(c)

def poly_area(P):
    return 0.5*sum(P[k][0]*P[(k+1) % len(P)][1]-P[(k+1) % len(P)][0]*P[k][1] for k in range(len(P)))

def main():
    SO = bpy.data.objects[SRC]; M = SO.matrix_world
    co = np.array([(M @ v.co)[:] for v in SO.data.vertices]); NR = len(co)//LP
    if NR*LP != len(co): raise RuntimeError('FUS_BellyFairing is not the 124-point loft')
    RB = co.reshape(NR, LP, 3)[:, :NO, :].copy()
    RYB = RB[:, 0, 1]
    if float(np.max(np.ptp(RB[:, :, 1], axis=1))) > 1e-6 or np.any(np.diff(RYB) <= 0): raise RuntimeError('loft rings not planar / ordered')
    asym = float(np.max(np.abs(RB[:, :, 0]+RB[:, ::-1, 0]))+np.max(np.abs(RB[:, :, 2]-RB[:, ::-1, 2])))
    if asym > 1e-5: raise RuntimeError('loft not symmetric (%.6f)' % asym)
    if not (RB[0, 0, 0] > 0.9 and abs(RB[0, NU//2, 0]) < 1e-6): raise RuntimeError('unexpected point order')
    _RC = {}
    def ring(y):
        key = round(float(y), 7)
        if key not in _RC:
            k = int(np.clip(np.searchsorted(RYB, y)-1, 0, NR-2)); t = (y-RYB[k])/(RYB[k+1]-RYB[k]); t = min(max(t, 0.0), 1.0)
            _RC[key] = RB[k]*(1-t)+RB[k+1]*t
        return _RC[key]
    def pu(y, u):
        r = ring(y); u = min(max(u, 0.0), float(NU)); i = min(int(u), NU-1); t = u-i; q = r[i]*(1-t)+r[i+1]*t
        return Vector((q[0], y, q[2]))
    def proj_u(y, x, z, side):                      # nearest point of ring(y) (xz polyline) on the given half -> u
        r = ring(y)[:, [0, 2]]
        lo, hi = (0, int(UK)) if side > 0 else (int(UK), NU)
        a = r[lo:hi]; b = r[lo+1:hi+1]; p = np.array([x, z]); e = b-a
        t = np.clip(((p-a)*e).sum(1)/np.maximum((e*e).sum(1), 1e-12), 0, 1); d = np.linalg.norm(a+e*t[:, None]-p, axis=1)
        k = int(np.argmin(d)); return lo+k+float(t[k]), float(d[k])
    def u_z(y, z, side):                            # flank: z falls monotonically from the attachment to the keel
        r = ring(y); zs = r[0:int(UK)+1, 2]; u = float(np.interp(-z, -zs, np.arange(int(UK)+1.0)))
        return u if side > 0 else NU-u
    def u_x(y, x):                                  # bottom: |x| falls from the widest point to the keel
        r = ring(y); xs = r[0:int(UK)+1, 0]; k0 = int(np.argmax(xs)); seg = xs[k0:]
        u = float(np.interp(-abs(x), -seg, np.arange(k0, int(UK)+1.0)))
        return u if x >= 0 else NU-u
    def radial(p): return Vector((p.x, 0.0, p.z-2.5))

    # source surface (for deviation checks and ray projection)
    VB = [Vector(p) for p in RB.reshape(-1, 3)]; FB = []
    for k in range(NR-1):
        for j in range(NU):
            a = k*NO+j; FB.append((a, a+1, a+NO+1, a+NO))
    TB = BVHTree.FromPolygons(VB, FB)

    # ---------------------------------------------------------------- opening outlines in (y, u)
    def prism(o):
        Mw = o.matrix_world; V = [Mw @ v.co for v in o.data.vertices]
        for ax in range(3):
            vals = sorted(set(round(p[ax], 5) for p in V))
            if len(vals) == 2: break
        else: raise RuntimeError('not a prism: '+o.name)
        oth = [a for a in range(3) if a != ax]; lo, hi = vals
        f = next(p for p in o.data.polygons if len(p.vertices) > 4 and abs((Mw @ o.data.vertices[p.vertices[0]].co)[ax]-hi) < 1e-4)
        poly = [((Mw @ o.data.vertices[i].co)[oth[0]], (Mw @ o.data.vertices[i].co)[oth[1]]) for i in f.vertices]
        return dict(ax=ax, lo=lo, hi=hi, oth=oth, poly=poly)
    def densify(poly, step=0.004):
        D = []; W = []
        for k in range(len(poly)):
            a = poly[k]; b = poly[(k+1) % len(poly)]; Ls = math.dist(a, b); m = max(1, int(math.ceil(Ls/step)))
            for i in range(m):
                t = i/m; D.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)); W.append(W_ARC if Ls < 0.06 else 1.0)
        return D, W
    OPS = []
    for cut in SIDE_CUTS:
        pr = prism(bpy.data.objects[cut])
        if pr['ax'] != 0: raise RuntimeError(cut+' is not an x-prism')
        side = 1 if pr['lo'] > 0 else -1; D, W = densify(pr['poly'])
        pts = [(y, u_z(y, z, side)) for y, z in D]
        OPS.append(dict(name=cut, label=cut, kind='side', side=side, pts=pts, w=W, fit=('yz', pr['poly'])))
    for cut in BOT_CUTS:
        pr = prism(bpy.data.objects[cut])
        if pr['ax'] != 2: raise RuntimeError(cut+' is not a z-prism')
        D, W = densify(pr['poly'])
        pts = [(y, u_x(y, x)) for x, y in D]
        xs = [p[0] for p in pr['poly']]; side = 0 if min(xs) < 0 < max(xs) else (1 if xs[0] > 0 else -1)
        OPS.append(dict(name=cut, label=cut, kind='bot', side=side, pts=pts, w=W, fit=('xy', pr['poly'])))
    for cut in RAY_CUTS:                            # small tilted cylinder: outer end cap projected along the axis
        o = bpy.data.objects[cut]; Mw = o.matrix_world
        caps = sorted([p for p in o.data.polygons if len(p.vertices) > 4], key=lambda p: -radial(Mw @ p.center).length)
        if len(caps) != 2: raise RuntimeError(cut+': expected two end caps')
        c0, c1 = Mw @ caps[0].center, Mw @ caps[1].center; ax = (c0-c1).normalized()
        D = []
        for i in caps[0].vertices:
            p = Mw @ o.data.vertices[i].co; h = TB.ray_cast(p+ax*0.2, -ax, 1.0)
            if h[0] is None: raise RuntimeError(cut+': cap point misses the skin')
            D.append(h[0])
        side = 1 if c0.x > 0 else -1
        pts = [(p.y, proj_u(p.y, p.x, p.z, side)[0]) for p in D]
        OPS.append(dict(name=cut, label=cut, kind='ray', side=side, pts=pts, w=[1.0]*len(pts), fit=None, axis=ax))
    # MLG bays: outline = where today's bay walls (M_BayPrimer) meet the skin in today's evaluated mesh
    dg = bpy.context.evaluated_depsgraph_get(); oe = SO.evaluated_get(dg); mt = oe.to_mesh()
    bc = bmesh.new(); bc.from_mesh(mt); oe.to_mesh_clear(); bc.transform(M)
    sk = [e for e in bc.edges if len(e.link_faces) == 2 and {f.material_index for f in e.link_faces} == {0, 1}]
    adj = {}
    for e in sk:
        for v in e.verts: adj.setdefault(v, []).append(e)
    seen = set(); loops3 = []
    for e0 in sk:
        if e0 in seen: continue
        v0 = e0.verts[0]; cur = v0; prev = None; L = []
        while True:
            es = [e for e in adj[cur] if e not in seen]
            if not es: break
            e = es[0]; seen.add(e); L.append(cur.co.copy()); cur = e.other_vert(cur)
            if cur == v0: break
        loops3.append(L)
    bc.free()
    loops3 = [L for L in loops3 if len(L) > 20]
    if len(loops3) != 2: raise RuntimeError('MLG outlines: expected 2 loops, got %d' % len(loops3))
    for lab, side in MLG:
        L = next(L for L in loops3 if np.sign(np.mean([p.x for p in L])) == side)
        Lr = []
        for k in range(len(L)):
            a, b = L[k], L[(k+1) % len(L)]; m = max(1, int(math.ceil((b-a).length/0.004)))
            Lr += [a.lerp(b, i/m) for i in range(m)]
        L = Lr
        pts = [(p.y, proj_u(p.y, p.x, p.z, side)[0]) for p in L]
        R.setdefault('mlg_proj_mm', []).append(round(max(proj_u(p.y, p.x, p.z, side)[1] for p in L)*1000, 2))
        OPS.append(dict(name=lab, label=lab, kind='mlg', side=side, pts=pts, w=[1.0]*len(pts), fit=None, loop3=L))
    # metric per opening: (y, arc length along the ring at the opening's centre)
    for op in OPS:
        ys = [p[0] for p in op['pts']]; us = [p[1] for p in op['pts']]
        op.update(ylo=min(ys), yhi=max(ys), u0=min(us), u1=max(us))
        yc = 0.5*(op['ylo']+op['yhi']); r = ring(yc)
        cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(r[:, [0, 2]], axis=0), axis=1))])
        op['cum'] = cum
        op['S'] = (lambda cum: (lambda u: float(np.interp(u, np.arange(NO, dtype=float), cum))))(cum)
        op['Ui'] = (lambda cum: (lambda s: float(np.interp(s, cum, np.arange(NO, dtype=float)))))(cum)
        op['mg'] = [MARGIN]*4                       # y-, y+, s-, s+
    # margins: shrink facing margins where two blocks would touch (half the gap, at least MARGIN_MIN)
    def box(op): return (op['ylo'], op['yhi'], op['S'](op['u0']), op['S'](op['u1']))
    for a in range(len(OPS)):
        for b in range(a+1, len(OPS)):
            A, B = OPS[a], OPS[b]; ba, bb = box(A), box(B)
            Sb0, Sb1 = A['S'](B['u0']), A['S'](B['u1'])           # B's u-range in A's metric (same column lines)
            gy = max(bb[0]-ba[1], ba[0]-bb[1]); gs = max(Sb0-ba[3], ba[2]-Sb1)
            oy = gy < A['mg'][1]+B['mg'][0] if bb[0] >= ba[1] else gy < A['mg'][0]+B['mg'][1]
            os_ = gs < A['mg'][3]+B['mg'][2] if Sb0 >= ba[3] else gs < A['mg'][2]+B['mg'][3]
            if not (oy and os_): continue
            if gy >= gs:                            # separate along y
                h = max(gy/2.0, MARGIN_MIN)
                if bb[0] >= ba[1]: A['mg'][1] = min(A['mg'][1], h); B['mg'][0] = min(B['mg'][0], h)
                else: A['mg'][0] = min(A['mg'][0], h); B['mg'][1] = min(B['mg'][1], h)
            else:
                h = max(gs/2.0, MARGIN_MIN)
                if Sb0 >= ba[3]: A['mg'][3] = min(A['mg'][3], h); B['mg'][2] = min(B['mg'][2], h)
                else: A['mg'][2] = min(A['mg'][2], h); B['mg'][3] = min(B['mg'][3], h)
            R.setdefault('margins_cut', []).append([A['label'], B['label'], 'y' if gy >= gs else 's', round(h*1000)])
    for op in OPS:
        op['yb'] = [op['ylo']-op['mg'][0], op['yhi']+op['mg'][1]]
        op['ub'] = [op['Ui'](op['S'](op['u0'])-op['mg'][2]), op['Ui'](op['S'](op['u1'])+op['mg'][3])]
    byl = {op['label']: op for op in OPS}
    for a, b in MIRROR:                             # mirror pairs: same rings, mirrored lines
        A, B = byl[a], byl[b]
        Lh, Rh = (A, B) if A['side'] > 0 else (B, A)
        yb = [min(A['yb'][0], B['yb'][0]), max(A['yb'][1], B['yb'][1])]; A['yb'] = list(yb); B['yb'] = list(yb)
        lo_ = min(Lh['ub'][0], NU-Rh['ub'][1]); hi_ = max(Lh['ub'][1], NU-Rh['ub'][0]); Lh['ub'] = [lo_, hi_]; Rh['ub'] = [NU-hi_, NU-lo_]

    # ---------------------------------------------------------------- columns
    # block bounds closer than MERGE_U become one line (no sliver columns), then snap onto a loft line when close to one
    bv = sorted(set(v for op in OPS for v in op['ub'])); grp = []
    for v in bv:
        if grp and v-grp[-1][-1] < MERGE_U: grp[-1].append(v)
        else: grp.append([v])
    rep_ = {v: float(np.mean(g)) for g in grp for v in g}
    for op in OPS: op['ub'] = [rep_[v] for v in op['ub']]
    lines = [float(i) for i in range(NO)]; taken = {}
    for r_ in sorted(set(rep_.values())):
        k = int(round(r_))
        if abs(r_-k) < SNAP_U and 0 < k < NU and (k not in taken or abs(r_-k) < abs(taken[k]-k)):
            if k in taken: lines.append(taken[k])
            lines[k] = r_; taken[k] = r_
        else: lines.append(r_)
    UL = sorted(set(round(v, 6) for v in lines)); NCOL = len(UL)-1
    def cidx(u):
        k = int(np.argmin(np.abs(np.array(UL)-u)))
        if abs(UL[k]-u) > 1e-5: raise RuntimeError('no column line at u %.4f' % u)
        return k

    # ---------------------------------------------------------------- rings: loft rings outside the blocks; inside, the block bounds
    # (all of them) plus even fill between consecutive bounds - overlapping blocks share one ring set
    bounds = sorted(set(float(v) for op in OPS for v in op['yb']))
    ivs = sorted([tuple(op['yb']) for op in OPS]); U_ = []
    for a, b in ivs:
        if U_ and a <= U_[-1][1]+1e-9: U_[-1][1] = max(U_[-1][1], b)
        else: U_.append([a, b])
    keys = set(round(float(y), 6) for y in RYB)
    for a, b in U_:
        keys = set(y for y in keys if not (a-RING_MIN < y < b+RING_MIN))
        bs = [v for v in bounds if a-1e-9 <= v <= b+1e-9]
        for p, q in zip(bs[:-1], bs[1:]):
            n = max(1, int(math.ceil((q-p)/STEP_IN_Y))); keys |= {round(p+(q-p)*k/n, 6) for k in range(n+1)}
    YL = sorted(keys); NRG = len(YL)
    if abs(YL[0]-RYB[0]) > 1e-6 or abs(YL[-1]-RYB[-1]) > 1e-6: raise RuntimeError('end rings moved')
    def ridx(y):
        i = int(np.argmin(np.abs(np.array(YL)-y)))
        if abs(YL[i]-y) > 1e-6: raise RuntimeError('no ring at %.4f (near: %s; unions %s; bounds %s)' % (y, [round(v, 4) for v in YL[max(0, i-3):i+4]], [[round(a, 4), round(b, 4)] for a, b in U_], [round(v, 4) for v in bounds]))
        return i

    # ---------------------------------------------------------------- blocks
    INB = set()
    for op in OPS:
        i0, i1 = ridx(op['yb'][0]), ridx(op['yb'][1]); j0, j1 = cidx(op['ub'][0]), cidx(op['ub'][1])
        op['blk'] = (i0, i1, j0, j1); op['cells'] = {(i, j) for i in range(i0, i1) for j in range(j0, j1)}
        if INB & op['cells']: raise RuntimeError(op['label']+': blocks overlap')
        if j0 <= 0 or j1 >= NCOL or i0 <= 0 or i1 >= NRG-1: raise RuntimeError(op['label']+': block reaches the fairing edge')
        INB |= op['cells']

    # ---------------------------------------------------------------- outer surface
    bm = bmesh.new(); GV = {}; PRM = {}
    tagl = bm.faces.layers.int.new('fq_tag')
    def gv(i, j):
        key = (i, j)
        if key not in GV:
            v = bm.verts.new(pu(YL[i], UL[j])); GV[key] = v; PRM[v] = (YL[i], UL[j])
        return GV[key]
    outer = []
    def addf(vs, tg=0, mat=0):
        f = bm.faces.new(vs); f[tagl] = tg; f.material_index = mat; outer.append(f); return f
    for i in range(NRG-1):
        for j in range(NCOL):
            if (i, j) in INB: continue
            addf([gv(i, j), gv(i, j+1), gv(i+1, j+1), gv(i+1, j)])
    # opening frames (block edge -> outline, corners matched, proportional, Laplace-relaxed / radial, 1:3 refinement in band 1)
    loops = []
    for op in OPS:
        i0, i1, j0, j1 = op['blk']; S, Ui = op['S'], op['Ui']
        L = [(i, j0) for i in range(i0, i1)]+[(i1, j) for j in range(j0, j1)]+[(i, j1) for i in range(i1, i0, -1)]+[(i0, j) for j in range(j1, j0, -1)]
        cix = [0, i1-i0, (i1-i0)+(j1-j0), 2*(i1-i0)+(j1-j0)]
        B = [(YL[i], UL[j]) for i, j in L]
        D = list(op['pts']); W = list(op['w'])
        # drop consecutive duplicates
        DD = []; WW = []
        for p, w in zip(D, W):
            if DD and math.dist((p[0], S(p[1])), (DD[-1][0], S(DD[-1][1]))) < 1e-6: continue
            DD.append(p); WW.append(w)
        D, W = DD, WW
        def met(p): return (p[0], S(p[1]))
        if (poly_area([met(p) for p in B]) > 0) != (poly_area([met(p) for p in D]) > 0):
            n = len(D); D = D[::-1]; W = [W[n-2-k] for k in range(n-1)]+[W[n-1]]
        ks = [min(range(len(D)), key=lambda k: math.dist(met(D[k]), met(B[c]))) for c in cix]
        n = len(D); rot = ks[0]; D = D[rot:]+D[:rot]; W = W[rot:]+W[:rot]; ks = [(k-rot) % n for k in ks]
        if not (ks[0] < ks[1] < ks[2] < ks[3]): R['warn'].append('%s: outline corners out of order %s' % (op['label'], ks))
        ks.append(n)
        CW = [0.0]
        for k in range(n):
            a, b = met(D[k]), met(D[(k+1) % n]); CW.append(CW[-1]+math.dist(a, b)*W[k])
        def at(c):
            k = int(np.clip(np.searchsorted(CW, c)-1, 0, n-1)); t = (c-CW[k])/max(CW[k+1]-CW[k], 1e-12)
            a, b = D[k], D[(k+1) % n]; ma, mb = met(a), met(b); return (ma[0]+(mb[0]-ma[0])*t, ma[1]+(mb[1]-ma[1])*t)
        O = []; cO = []; CM = []
        Dm_ = np.array([met(p) for p in D])
        def sharp_k(P_, span=0.010, lim=40.0):  # outline corners: turn over +-span > lim deg, local maxima only
            n_ = len(P_); seg_ = np.linalg.norm(np.roll(P_, -1, 0)-P_, axis=1); h = max(1, int(round(span/max(float(np.median(seg_)), 1e-6))))
            a_ = P_-np.roll(P_, h, 0); b_ = np.roll(P_, -h, 0)-P_
            tr_ = np.degrees(np.abs(np.arctan2(a_[:, 0]*b_[:, 1]-a_[:, 1]*b_[:, 0], (a_*b_).sum(1))))
            return [k for k in range(n_) if tr_[k] > lim and all(tr_[k] >= tr_[(k+d) % n_] for d in range(-h, h+1))]
        if op['name'] not in CORNERS:
            x_, y_ = Dm_[:, 0], Dm_[:, 1]; x1_, y1_ = np.roll(x_, -1), np.roll(y_, -1)
            cA = x_*y1_-x1_*y_; A_ = cA.sum()/2; cc = np.array([((x_+x1_)*cA).sum()/(6*A_), ((y_+y1_)*cA).sum()/(6*A_)])
            e_ = np.roll(Dm_, -1, 0)-Dm_; w_ = Dm_-cc
            OUTIN = op['name'] in OUTIN_OPS     # rays from the block edge towards the centroid, first hit from outside (outline
            for p in B:                         # not star-shaped, e.g. the brake-bay tab): the frame line never crosses the outline
                P0 = np.array(met(p))
                if OUTIN: org_ = P0; dv = cc-P0
                else: org_ = cc; dv = P0-cc
                dv = dv/np.linalg.norm(dv); ww_ = Dm_-org_; den = dv[0]*(-e_[:, 1])-dv[1]*(-e_[:, 0])
                with np.errstate(divide='ignore', invalid='ignore'):
                    t_ = (ww_[:, 0]*(-e_[:, 1])-ww_[:, 1]*(-e_[:, 0]))/den; u_ = (dv[0]*ww_[:, 1]-dv[1]*ww_[:, 0])/den
                ok = (np.abs(den) > 1e-12) & (t_ > 0) & (u_ >= -1e-9) & (u_ <= 1+1e-9)
                kk = int(np.argmin(np.where(ok, t_, np.inf))); uu = float(np.clip(u_[kk], 0.0, 1.0))
                cO.append(CW[kk]+(CW[kk+1]-CW[kk])*uu)
            ang = np.array([math.atan2(*(np.array(at(c))-cc)[::-1]) for c in cO])
            for k in sharp_k(Dm_):
                if True:
                    ak = math.atan2(*(Dm_[k]-cc)[::-1]); m = int(np.argmin(np.abs((ang-ak+np.pi) % (2*np.pi)-np.pi))); cO[m] = CW[k]; CM.append(m)
            for m in range(1, len(cO)):
                while cO[m] < cO[m-1]-1e-12: cO[m] += CW[-1]
            O = [at(c % CW[-1]) for c in cO]; op['map'] = 'radial'
        else:
            for sdx in range(4):
                m0, m1 = cix[sdx], (cix[sdx+1] if sdx < 3 else len(L))
                seg = [met(B[m % len(L)]) for m in range(m0, m1+1)]
                cum = [0.0]
                for a, b in zip(seg[:-1], seg[1:]): cum.append(cum[-1]+math.dist(a, b))
                for q in range(m1-m0):
                    f = cum[q]/cum[-1]; c = CW[ks[sdx]]+(CW[ks[sdx+1]]-CW[ks[sdx]])*f; O.append(at(c)); cO.append(c)
            # sharp outline corners (turn > 40 deg) pulled onto the nearest frame point (keeps the order)
            for k in sharp_k(Dm_):
                if True:
                    m = int(np.argmin([abs(c-CW[k]) for c in cO]))
                    lo_ = cO[m-1] if m > 0 else -1e9; hi_ = cO[m+1] if m < len(cO)-1 else 1e9
                    if lo_ < CW[k] < hi_: cO[m] = CW[k]; O[m] = at(CW[k]); CM.append(m)
            op['map'] = 'corners'
        nb = len(L)
        PB = np.array([met(p) for p in B]); PO = np.array(O)
        wmax = float(np.max(np.linalg.norm(PO-PB, axis=1))); wmin = float(np.min(np.linalg.norm(PO-PB, axis=1)))
        nl = max(2, int(math.ceil(wmax/FSTEP.get(op['name'], FRAME_STEP))))
        PP = np.array([PB+(PO-PB)*(q/nl) for q in range(nl+1)])
        for _ in range(RELAX if (nl > 1 and op['map'] != 'radial') else 0):
            PP[1:nl] = 0.25*(np.roll(PP[1:nl], 1, axis=1)+np.roll(PP[1:nl], -1, axis=1)+PP[0:nl-1]+PP[2:nl+1])
        CWT = CW[-1]; OF = []
        for m in range(nb):
            c0 = cO[m]; c1 = cO[m+1] if m < nb-1 else cO[0]+CWT
            for k in range(3): OF.append(at((c0+(c1-c0)*k/3.0) % CWT if (c0+(c1-c0)*k/3.0) != CWT else CWT))
        nf = 3*nb; OFM = np.array(OF)
        CH = np.array([PO[m]*(1-k/3.0)+PO[(m+1) % nb]*(k/3.0) for m in range(nb) for k in range(3)])
        FP = {}
        for q in range(1, nl+1):
            Cq = np.array([PP[q][m]*(1-k/3.0)+PP[q][(m+1) % nb]*(k/3.0) for m in range(nb) for k in range(3)])
            FP[q] = OFM if q == nl else Cq+(OFM-CH)*(q/float(nl))**2
        def sarea(P_): P_ = np.array(P_); return 0.5*float(np.sum(P_[:, 0]*np.roll(P_[:, 1], -1)-np.roll(P_[:, 0], -1)*P_[:, 1]))
        # untangle: frame points of folded fine cells (concave outline corners) relaxed towards their neighbours, outline and block
        # edge fixed; the T-band is checked below with the rest
        FP0 = np.array([PP[0][m]*(1-k/3.0)+PP[0][(m+1) % nb]*(k/3.0) for m in range(nb) for k in range(3)])
        def qa(q, r_):
            A_ = FP0 if q == 0 else FP[q]; B_ = FP[q+1]
            return sarea([A_[r_], A_[(r_+1) % nf], B_[(r_+1) % nf], B_[r_]])
        ref = np.sign(sum(qa(q, r_) for q in range(1, nl) for r_ in range(0, nf, max(1, nf//16)))) or 1.0
        # skin wedges (outline corners where the skin angle < 160 deg, e.g. where the brake-bay bump meets the straight edge): the frame
        # line into the corner runs along the wedge bisector instead of the centroid ray, so the last cells fit inside the wedge
        fixed = set(); op['wedges'] = 0; op['fans'] = 0
        # hole corners that are reflex for the skin (e.g. where the brake-bay tab meets the straight edge): the last frame loop
        # follows the outline's offset there (perpendicular to each edge, along the bisector at the corner) - a fan round the corner
        for m in (CM if op['name'] in FAN_OPS else []):
            r0 = 3*m; t1 = OFM[(r0-1) % nf]-OFM[r0]; t2 = OFM[(r0+1) % nf]-OFM[r0]
            t1 = t1/max(np.linalg.norm(t1), 1e-12); t2 = t2/max(np.linalg.norm(t2), 1e-12); bis = t1+t2
            if np.linalg.norm(bis) < 1e-6 or nl < 2: continue
            bis = bis/np.linalg.norm(bis)
            if float(bis @ (PB[m]-OFM[r0])) >= 0: continue            # skin wedge, not a reflex skin corner
            for q in range(1, nl):
                for d in range(-3, 4):
                    r_ = (r0+d) % nf
                    if d == 0: nr = -bis
                    else:
                        tg_ = OFM[(r_+1) % nf]-OFM[(r_-1) % nf]; nr = np.array([-tg_[1], tg_[0]]); nr = nr/max(np.linalg.norm(nr), 1e-12)
                        if float(nr @ (FP[q][r_]-OFM[r_])) < 0: nr = -nr
                    h_ = float(np.linalg.norm(FP[q][r_]-OFM[r_])); w_ = (1.0-abs(d)/4.0)*(q/float(nl))
                    FP[q][r_] = (1-w_)*FP[q][r_]+w_*(OFM[r_]+nr*h_)
                    if d == 0: fixed.add((q, r_))
            op['fans'] += 1
        for m in (CM if op['name'] in WEDGE_OPS else []):
            r_ = 3*m; t1 = OFM[(r_-1) % nf]-OFM[r_]; t2 = OFM[(r_+1) % nf]-OFM[r_]
            t1 = t1/max(np.linalg.norm(t1), 1e-12); t2 = t2/max(np.linalg.norm(t2), 1e-12); bis = t1+t2
            if np.linalg.norm(bis) < 1e-6: continue
            bis = bis/np.linalg.norm(bis)
            if float(bis @ (PB[m]-OFM[r_])) <= 0: continue          # skin angle > 180 deg: not a wedge
            if math.degrees(math.acos(max(-1.0, min(1.0, float(t1 @ t2))))) > 160.0: continue
            for q in range(1, nl):
                d_ = float(np.linalg.norm(FP[q][r_]-OFM[r_])); FP[q][r_] = OFM[r_]+bis*d_; fixed.add((q, r_))
            op['wedges'] += 1
        nun = 0
        for it in range(60):
            bad = [(q, r_) for q in range(1, nl) for r_ in range(nf) if qa(q, r_)*ref <= 0]
            if not bad: break
            mv = set()
            for q, r_ in bad:
                for qq in (q, q+1):
                    if 1 <= qq < nl:
                        for rr in (r_-1, r_, r_+1, r_+2): mv.add((qq, rr % nf))
            for qq, rr in mv:
                if (qq, rr) in fixed: continue
                inn = FP0[rr] if qq == 1 else FP[qq-1][rr]
                FP[qq][rr] = 0.5*FP[qq][rr]+0.5*0.25*(FP[qq][(rr-1) % nf]+FP[qq][(rr+1) % nf]+inn+FP[qq+1][rr])
            nun = it+1
        op['untangle_it'] = nun
        if globals().get('DEBUG') == op['label']:
            bad_ = [(q, r_) for q in range(0, nl) for r_ in range(nf) if qa(q, r_)*ref <= 0]
            R['dbg'] = dict(n=n, nb=nb, nl=nl, CM=CM, sharp=sharp_k(Dm_), cc=[float(v) for v in (cc if op['map'] == 'radial' else [0, 0])],
                            bad=bad_, D=[[round(float(a), 4), round(float(b), 4)] for a, b in Dm_[::4]],
                            near={str(b_): dict(OF=[[round(float(v), 4) for v in OFM[(b_[1]+d) % nf]] for d in range(-3, 5)],
                                               FP=[[[round(float(v), 4) for v in FP[q][(b_[1]+d) % nf]] for d in range(-3, 5)] for q in range(1, nl)],
                                               PO=[[round(float(v), 4) for v in PO[(b_[1]//3+d) % nb]] for d in range(-1, 3)],
                                               PB=[[round(float(v), 4) for v in PB[(b_[1]//3+d) % nb]] for d in range(-1, 3)]) for b_ in bad_[:2]})
        MID2 = []; QA = []
        F1 = FP[1]
        for m in range(nb):
            a, b = m, (m+1) % nb; C0, C1 = PP[0][a], PP[0][b]; F0_, F1_, F2_, F3_ = F1[3*a], F1[3*a+1], F1[3*a+2], F1[3*b]
            sref = np.sign(sarea([F0_, F3_, C1, C0])); sel = None; bq = -1e9; ce = C1-C0
            for vv in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8):
                pa = C0+ce/3.0; pb = C0+ce*2.0/3.0; m1_ = pa+(F1_-pa)*vv; m2_ = pb+(F2_-pb)*vv
                qv = min(sarea(Q)*sref for Q in ([F0_, F1_, m1_, C0], [F1_, F2_, m2_, m1_], [F2_, F3_, C1, m2_], [m1_, m2_, C1, C0]))
                if qv > bq: bq = qv; sel = (m1_, m2_)
            MID2.append(sel); QA += [sarea(Q) for Q in ([C0, sel[0], F1_, F0_], [sel[0], sel[1], F2_, F1_], [sel[1], C1, F3_, F2_], [C0, C1, sel[1], sel[0]])]
        for q in range(1, nl):
            for r_ in range(nf): QA.append(sarea([FP[q][r_], FP[q][(r_+1) % nf], FP[q+1][(r_+1) % nf], FP[q+1][r_]]))
        QA = np.array(QA); op['folded'] = int(min((QA > 0).sum(), (QA < 0).sum())); op['min_cell_mm2'] = round(float(np.min(np.abs(QA)))*1e6, 1)
        sgn = 1 if (QA > 0).sum() >= (QA < 0).sum() else -1; bad = np.nonzero(QA*sgn <= 0)[0]
        op['fold_where'] = [('T%d' % (k//4) if k < 4*nb else 'F%d.%d' % ((k-4*nb)//nf+1, (k-4*nb) % nf)) for k in bad[:12]]
        def mk(p2):
            y_, U_ = float(p2[0]), Ui(float(p2[1])); v = bm.verts.new(pu(y_, U_)); PRM[v] = (y_, U_); return v
        R0v = [gv(i, j) for i, j in L]
        Mv = [(mk(MID2[m][0]), mk(MID2[m][1])) for m in range(nb)]
        FV = {q: [mk(FP[q][r_]) for r_ in range(nf)] for q in range(1, nl+1)}
        tg = 80+OPS.index(op)
        for m in range(nb):
            a, b = m, (m+1) % nb; c0, c1 = R0v[a], R0v[b]; f0, f1, f2, f3 = FV[1][3*a], FV[1][3*a+1], FV[1][3*a+2], FV[1][3*b]; m1, m2 = Mv[m]
            for Q in ([c0, m1, f1, f0], [m1, m2, f2, f1], [m2, c1, f3, f2], [c0, c1, m2, m1]): addf(Q, tg)
        for q in range(1, nl):
            for r_ in range(nf): addf([FV[q][r_], FV[q][(r_+1) % nf], FV[q+1][(r_+1) % nf], FV[q+1][r_]], tg)
        loops.append((FV[nl], op)); op.update(loop=nf, coarse=nb, frame_loops=nl, frame_w_mm=[round(wmin*1000), round(wmax*1000)], cells_removed=len(op['cells']))
        # outline fit: distance of the loop vertices to the cutter outline (prisms: in the prism plane; others: to the 3D outline)
        if op['fit']:
            pl, poly = op['fit']
            def dpoly(p2):
                best = 9.0
                for k in range(len(poly)):
                    a = Vector((poly[k][0], poly[k][1], 0)); b = Vector((poly[(k+1) % len(poly)][0], poly[(k+1) % len(poly)][1], 0))
                    ab = b-a; t = max(0.0, min(1.0, (Vector((p2[0], p2[1], 0))-a).dot(ab)/max(ab.length_squared, 1e-12)))
                    best = min(best, (a+ab*t-Vector((p2[0], p2[1], 0))).length)
                return best
            op['outline_fit_mm'] = round(max(dpoly((v.co.y, v.co.z) if pl == 'yz' else (v.co.x, v.co.y)) for v in FV[nl])*1000, 3)
        elif op['kind'] == 'mlg':
            L3 = op['loop3']; segs = [(L3[k], L3[(k+1) % len(L3)]) for k in range(len(L3))]
            def d3(p):
                best = 9.0
                for a, b in segs:
                    ab = b-a; t = max(0.0, min(1.0, (p-a).dot(ab)/max(ab.length_squared, 1e-12))); best = min(best, (a+ab*t-p).length)
                return best
            op['outline_fit_mm'] = round(max(d3(v.co) for v in FV[nl])*1000, 3)
    bmesh.ops.recalc_face_normals(bm, faces=outer)
    if sum(1 for f in outer if f.normal.dot(radial(f.calc_center_median())) > 0) < len(outer)//2:
        for f in outer: f.normal_flip()
    bm.normal_update()
    R['outer_inward'] = sum(1 for f in outer if f.normal.dot(radial(f.calc_center_median())) <= 0)

    # ---------------------------------------------------------------- MLG return lips (25 mm along the bay / tyre-well walls)
    sharp = []; lips = []
    CUTS_MLG = {1: ['CUT_MLGBay_L', 'CUT_MLGTyre_L'], -1: ['CUT_MLGBay_R', 'CUT_MLGTyre_R']}
    for FVl, op in loops:
        nb_ = len(FVl)
        sharp += [(FVl[m], FVl[(m+1) % nb_]) for m in range(nb_)]
        if op['kind'] != 'mlg': continue
        trees = []
        for cn in CUTS_MLG[op['side']]:
            o = bpy.data.objects[cn]; b2 = bmesh.new(); b2.from_mesh(o.data); b2.transform(o.matrix_world); trees.append(BVHTree.FromBMesh(b2)); b2.free()
        NV = []
        for m in range(nb_):
            v = FVl[m]; t = (FVl[(m+1) % nb_].co-FVl[m-1].co).normalized()
            hs = [T.find_nearest(v.co) for T in trees]; h = min(hs, key=lambda h: h[3]); nc = h[1]
            d = nc.cross(t)
            if d.length < 1e-6: d = -v.normal
            d.normalize()
            if d.dot(v.normal) > 0: d = -d
            NV.append(bm.verts.new(v.co+d*LIP))
        for m in range(nb_):
            a, b = FVl[m], FVl[(m+1) % nb_]
            f = bm.faces.new([b, a, NV[m], NV[(m+1) % nb_]]); f[tagl] = 70; f.material_index = 1; lips.append(f)
        R.setdefault('lip_dir_dot', []).append(round(min((NV[m].co-FVl[m].co).normalized().dot(-FVl[m].normal) for m in range(nb_)), 3))
    if lips:                                        # one consistent orientation over skin + lips, skin facing out
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        if sum(1 for f in outer if f.normal.dot(radial(f.calc_center_median())) > 0) < len(outer)//2:
            for f in bm.faces: f.normal_flip()
        bm.normal_update()
        R['outer_inward_after_lips'] = sum(1 for f in outer if f.normal.dot(radial(f.calc_center_median())) <= 0)
    for f in bm.faces: f.smooth = True
    for a, b in sharp:
        e = bm.edges.get((a, b))
        if e: e.smooth = False

    # ---------------------------------------------------------------- checks
    from collections import Counter
    nm = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary); bnd = sum(1 for e in bm.edges if e.is_boundary)
    types = Counter(len(f.verts) for f in bm.faces)
    def dev(p): h = TB.find_nearest(p); return h[3] if h[0] is not None else 9.0
    ov_set = set(v for f in outer for v in f.verts)
    dv = [dev(v.co) for v in ov_set]; dfc = [dev(f.calc_center_median()) for f in outer]
    def ftree(fs):
        ix = {}; F = [tuple(ix.setdefault(v, len(ix)) for v in f.verts) for f in fs]; P = [None]*len(ix)
        for v, k in ix.items(): P[k] = v.co.copy()
        return BVHTree.FromPolygons(P, F)
    T_all = ftree(list(bm.faces)); selfx = len(T_all.overlap(T_all))
    me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
    for m_ in SO.data.materials: me.materials.append(m_)
    C_Q = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(C_Q)
    ob = bpy.data.objects.new(NAME, me); C_Q.objects.link(ob); ob['tag'] = TAG
    ob['detail'] = ("Belly / main-gear fairing (FUS_BellyFairing) STA %.2f-%.2f as a clean quad shell (exterior pass step 4b): sampled from its "
                    "own loft, %d rings x %d cells, %d openings as quad frames on the cutter outlines, MLG bays with a 25 mm return lip - "
                    "review only" % (YL[0], YL[-1], NRG, NCOL, len(OPS)))
    m2 = bpy.data.meshes.new_from_object(SO.evaluated_get(bpy.context.evaluated_depsgraph_get())); m2.name = "BELQ_Cur"
    oc = bpy.data.objects.new("BELQ_Cur", m2); oc.matrix_world = SO.matrix_world; C_Q.objects.link(oc)
    mw = bpy.data.materials.get('M_TrialWire') or bpy.data.materials.new('M_TrialWire'); mw.diffuse_color = (0.02, 0.02, 0.025, 1)
    for src, nm_ in ((ob, NAME+"_Wire"), (oc, "BELQ_Cur_Wire")):
        w = bpy.data.objects.new(nm_, src.data.copy()); w.matrix_world = src.matrix_world; C_Q.objects.link(w)
        w.data.materials.clear(); w.data.materials.append(mw)
        wm = w.modifiers.new("W", 'WIREFRAME'); wm.thickness = 0.0025; wm.use_replace = True; wm.offset = 1.0
    if not globals().get('KEEP_VISIBLE'):
        C_Q.hide_render = True
        lc = bpy.context.view_layer.layer_collection.children.get(COLL)
        if lc: lc.hide_viewport = True
    bpy.context.view_layer.update()
    cur = Counter(min(len(p.vertices), 9) for p in m2.polygons)
    R.update(rings=NRG, cols=NCOL, verts=len(me.vertices), faces=len(me.polygons), types=dict(types), non_manifold=nm, boundary=bnd,
             outer_faces=len(outer), lip_faces=len(lips), self_overlap_pairs=selfx,
             dev_vert_mm=[round(float(np.mean(dv))*1000, 2), round(float(np.max(dv))*1000, 2)],
             dev_face_mm=[round(float(np.mean(dfc))*1000, 2), round(float(np.percentile(dfc, 99))*1000, 2), round(float(np.max(dfc))*1000, 2)],
             cur=dict(v=len(m2.vertices), f=len(m2.polygons), types={str(k): v for k, v in cur.items()}),
             blocks={op['label']: dict(rings=[op['blk'][0], op['blk'][1]], cols=[op['blk'][2], op['blk'][3]], cells=op['cells_removed'], loop=op['loop'],
                                       fl=op['frame_loops'], fw_mm=op['frame_w_mm'], folded=op['folded'], fold_where=op['fold_where'],
                                       min_cell_mm2=op['min_cell_mm2'], fit_mm=op.get('outline_fit_mm'), map=op['map'], untangle=op.get('untangle_it'), wedges=op.get('wedges'), fans=op.get('fans'),
                                       y=[round(op['yb'][0], 3), round(op['yb'][1], 3)], u=[round(v, 2) for v in op['ub']],
                                       mg_mm=[round(v*1000) for v in op['mg']]) for op in OPS},
             t=round(time.time()-T0, 1))
    return R


def install(src, dst, prefix, status):
    # the author 2026-10-16 ("Plan the go-live next"): the shell goes into EXT_Fuselage as FUS_BellyQuad, PARKED like FUS_Barrel / FUS_Aft (hidden,
    # so the exporter skips it); FUS_BellyFairing untouched (it stays the source loft for this builder).  Go-live is one later step for the whole
    # quad fuselage (with the author's OK after the whole-aircraft comparison).
    me = bpy.data.objects[src].data
    ob = bpy.data.objects.get(dst)
    if ob:
        old = ob.data; ob.data = me
        if old.users == 0: bpy.data.meshes.remove(old)
    else:
        ob = bpy.data.objects.new(dst, me); bpy.data.collections['EXT_Fuselage'].objects.link(ob)
    me.name = dst
    for c in list(ob.users_collection):
        if c.name != 'EXT_Fuselage': c.objects.unlink(ob)
    ob['tag'] = TAG
    ob['detail'] = bpy.data.objects[src]['detail'].replace(' - review only', ' - installed %s' % time.strftime('%Y-%m-%d'))
    ob['status'] = status
    ob.hide_render = True; ob.hide_set(True)
    for o in [o for o in bpy.data.objects if o.name.startswith(prefix)]:
        m_ = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if m_ and m_.users == 0: bpy.data.meshes.remove(m_)
    kill_coll(COLL); bpy.context.view_layer.update()
    R['installed'] = dict(obj=ob.name, verts=len(me.vertices), faces=len(me.polygons), hidden=[ob.hide_get(), ob.hide_render],
                          colls=[c.name for c in ob.users_collection])
    return R

kill_coll(COLL)
if globals().get('REMOVE'):
    result = {'removed': True}
else:
    try:
        result = main()
        if globals().get('INSTALL') and not R.get('error'):
            result = install('BELQ_Belly', 'FUS_BellyQuad', 'BELQ_', "approved by the author 2026-10-16 ('Keep it at this density. Looks great' / 'Plan the go-live next'); parked (hidden) like FUS_Barrel / FUS_Aft until the whole quad fuselage goes live (FUS_BellyFairing off)")
    except Exception as ex:
        import traceback; R['error'] = traceback.format_exc()[-1800:]; result = R
BELQ = result
