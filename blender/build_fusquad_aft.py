# DO328JET - EXTERIOR PASS step 3 (2026-10-15): aft fuselage + tail cone, STA 16.43 -> tip, as a clean quad shell.
# Same method as build_fusquad.py (barrel + nose, approved 2026-10-12 / 14, installed parked as FUS_Barrel):
#   * every outer vertex sampled from FUS_Body's ring grid (537 rings x 81 points per half), so the shape is today's;
#   * structured rings x girth columns at equal arc fractions, RH mirrored (symmetric topology);
#   * the column count steps down along the cone with 3->1 reductions (4 quads, 2 mid-row vertices each; crown and keel cells pass
#     straight through); after each reduction the columns are re-spaced to equal girth (smoothstep over <= 0.4 m);
#   * APU openings (RH inlet / port: x-prism cutters; exhaust on top: z-prism) get a block of cells and a quad frame to the cutter's own
#     outline; reveals along the cutter axis like today's boolean walls (FUS_APU* parts are fitted to those);
#   * 20 mm skin built explicitly (outer + inner + rims); the inner shell is closed by a cap where the cone gets thin (STA ~22.30);
#     the outer tip closes on today's apex vertex (STA 22.415);
#   * the STA 16.43 ring is FUS_Barrel's end ring, outer AND inner vertices copied, so the two stitch without a seam (the end rims of
#     both are dropped when the whole fuselage goes live);
#   * CUT_BagInterior (in CUT_Body) stays >= 97 mm inside the skin everywhere: it never touched the skin -> ignored.
# Builds into the hidden collection QUAD_Aft (nothing existing changed); INSTALL=True (approved 2026-10-15) parks it as FUS_Aft.
# Objects: FUSQ_Aft (shell), FUSQ_Aft_Outer (outer skin only), FUSQ_AftCur (today's outer skin aft of 16.43, comparison),
# FUSQ_AftFwd (today's skin forward of 16.43, for in-context renders), wire twins *_Wire.  exec() with optional REMOVE=True,
# KEEP_VISIBLE=True.  Result in the global FUSQ_AFT.
import bpy, bmesh, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); TAG = "fusquad_aft_v1c"
COLL = "QUAD_Aft"; NAME = "FUSQ_Aft"
Y0 = 16.430                                  # FUS_Barrel end ring (exact FUS_Body ring)
TH = 0.020                                   # skin
STEP_Y = globals().get('STEP_Y', 0.080)      # ring step
STEP_IN, STEP_IN_Y = 0.040, 0.045            # inside opening blocks: girth / STA
STEP_TIP, Y_TIPZONE = 0.032, 22.17          # ring step aft of the exhaust block (the tip rounds off)
TIP_KEYS = [22.325, 22.355, 22.378, 22.394, 22.405]   # + today's own rings where the tip turns in
MARGIN = 0.035                               # block edge -> outline
M_MIN, D_MERGE = 0.022, 0.025                # min margin when two block lines are merged; lines closer than D_MERGE are merged
FRAME_STEP = 0.040                           # max width of one frame loop
RELAX = 80                                   # Laplace sweeps on the inner frame loops
W_ARC = 2.5
W_APU, W_EXH = 0.050, 0.028                  # girth cell outside the blocks in the APU / exhaust segments (at the block STA)
STEP_IN_EXH = 0.030                          # girth cell inside the exhaust block (the cone top is as round as its sides there)
# cell widths follow the section curvature (face sag ~0.8 mm like the barrel): w ~ sqrt(8 * half-width * 0.0008) -> 80 mm at STA 17,
# 50 mm at the APU, 30 mm at the exhaust
C1F = 0.36                                   # 3->1 reduction: mid-row vertices at 36 % / 64 % of the group
Y_END = 22.411                               # last ring before the apex (today's last ring)
Y_IN_END = 22.325                            # inner shell capped at the ring nearest this STA
T_FIRST = globals().get('T_FIRST', 0.85)     # share of the re-spacing done in the reduction row itself (no 3x wide cells after it)
D_RESP = 0.24                                # rest of the re-spacing over this length
# reductions: (STA of the ring above the reduction row, cells per half after it; 'APU' / 'EXH' = set by the opening blocks)
TRANS = globals().get('TRANS', [(16.83, 51), (18.83, 35), (19.55, 'APU'), (20.80, 23), (21.30, 19), (21.55, 'EXH')])
H_TR = {}                                    # reduction row height where it is not STEP_Y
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

def smooth(t):
    t = min(max(t, 0.0), 1.0); return t*t*(3-2*t)

def main():
    FB = bpy.data.objects['FUS_Body']; M = FB.matrix_world
    NR = (len(FB.data.vertices)-2)//81
    co = np.array([(M @ v.co)[:] for v in FB.data.vertices[:NR*81]]).reshape(NR, 81, 3)
    RY = co[:, 0, 1]; IDX = np.arange(81, dtype=float)
    TIP = M @ FB.data.vertices[NR*81+1].co
    if abs(TIP.y-22.415) > 0.01 or abs(TIP.x) > 1e-6: raise RuntimeError('apex vertex not where expected: %s' % (tuple(TIP),))
    _RC = {}
    def rinfo(y):
        key = round(float(y), 7)
        if key not in _RC:
            k = int(np.clip(np.searchsorted(RY, y)-1, 0, NR-2)); t = (y-RY[k])/(RY[k+1]-RY[k]); r = co[k]*(1-t)+co[k+1]*t
            s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))])
            _RC[key] = (r, s/s[-1], float(s[-1]))
        return _RC[key]
    def pt(y, sg, side=1):
        r, sn, L = rinfo(y); u = float(np.interp(sg, sn, IDX)); j = min(int(u), 79); t = u-j; q = r[j]*(1-t)+r[j+1]*t
        return Vector((side*q[0], y, q[2]))
    def sig_z(y, z):
        r, sn, L = rinfo(y); u = float(np.interp(-z, -r[:, 2], IDX)); return float(np.interp(u, IDX, sn))
    def sig_x(y, x):                                                   # upper half of the ring (crown -> widest point)
        r, sn, L = rinfo(y); jm = int(np.argmax(r[:, 0])); xs = r[:jm+1, 0]
        if np.any(np.diff(xs) < -1e-9) and 'x_nonmono' not in R: R['x_nonmono'] = round(float(y), 3)
        u = float(np.interp(abs(x), xs, IDX[:jm+1])); return float(np.interp(u, IDX, sn))
    def halfL(y): return rinfo(y)[2]
    def ptg(y, g): return pt(y, abs(g), 1 if g >= 0 else -1)          # g: signed girth fraction, + = LH, 0 = crown, +-1 = keel
    def zc(y): r = rinfo(min(max(y, RY[0]), RY[-1]))[0]; return 0.5*(r[0, 2]+r[80, 2])
    def radial(p): return Vector((p.x, 0.0, p.z-zc(p.y)))

    # ---------------------------------------------------------------- STA 16.43: FUS_Barrel's end ring (outer + inner)
    BO = bpy.data.objects.get('FUS_Barrel')
    if BO is None: raise RuntimeError('FUS_Barrel missing')
    bw = BO.matrix_world; bb = bmesh.new(); bb.from_mesh(BO.data); pl = bb.faces.layers.int.get('fq_part')
    if pl is None: raise RuntimeError('FUS_Barrel has no fq_part layer')
    outer_b = set(v for f in bb.faces if f[pl] == 0 for v in f.verts)
    pairs = {}
    for f in bb.faces:
        if f[pl] != 3 or min((bw @ v.co).y for v in f.verts) < Y0-0.05: continue
        vs = list(f.verts)
        for k in range(4):
            a, b = vs[k], vs[(k+1) % 4]
            if (a in outer_b) != (b in outer_b):
                o_, i_ = (a, b) if a in outer_b else (b, a); pairs[o_] = i_
    R0 = []
    for o_, i_ in pairs.items():
        po = bw @ o_.co; pi = bw @ i_.co; s = sig_z(Y0, po.z)
        if po.x > 1e-6: u = s
        elif po.x < -1e-6: u = 2.0-s
        else: u = 0.0 if s < 0.5 else 1.0
        R0.append((u, s, po.copy(), pi.copy()))
    bb.free()
    R0.sort(key=lambda t: t[0])
    if len(R0) % 2: raise RuntimeError('odd barrel end ring %d' % len(R0))
    N0 = len(R0)//2
    S0 = np.array([t[1] for t in R0[:N0+1]])
    rh = np.array(sorted(t[1] for t in R0[N0+1:]))
    R['ring0'] = dict(verts=len(R0), cells_half=N0, y_dev_mm=round(max(abs(t[2].y-Y0) for t in R0)*1000, 4),
                      sym_mm=round(float(np.max(np.abs(rh-S0[1:N0])))*halfL(Y0)*1000, 3) if len(rh) == N0-1 else 'mismatch',
                      pt_dev_mm=round(max((t[2]-pt(Y0, t[1], 1 if t[2].x >= 0 else -1)).length for t in R0)*1000, 3),
                      inner_mm=[round(min((t[2]-t[3]).length for t in R0)*1000, 2), round(max((t[2]-t[3]).length for t in R0)*1000, 2)])
    if abs(S0[0]) > 1e-6 or abs(S0[-1]-1) > 1e-6: raise RuntimeError('ring 0 crown / keel sigma %s %s' % (S0[0], S0[-1]))

    # ---------------------------------------------------------------- openings
    def prism(o):
        Mw = o.matrix_world; V = [Mw @ v.co for v in o.data.vertices]
        for ax in range(3):
            vals = sorted(set(round(p[ax], 5) for p in V))
            if len(vals) == 2: break
        else: raise RuntimeError('not a prism: '+o.name)
        oth = [a for a in range(3) if a != ax]; lo, hi = vals
        end = lo if (ax == 0 and sum(p.x for p in V) < 0) else hi
        f = next(p for p in o.data.polygons if len(p.vertices) > 4 and abs((Mw @ o.data.vertices[p.vertices[0]].co)[ax]-end) < 1e-4)
        poly = [((Mw @ o.data.vertices[i].co)[oth[0]], (Mw @ o.data.vertices[i].co)[oth[1]]) for i in f.vertices]
        return dict(ax=ax, lo=lo, hi=hi, oth=oth, poly=poly, name=o.name)
    def densify(poly, step=0.004):
        D = []; W = []
        for k in range(len(poly)):
            a = poly[k]; b = poly[(k+1) % len(poly)]; Ls = math.dist(a, b); m = max(1, int(math.ceil(Ls/step)))
            for i in range(m):
                t = i/m; D.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)); W.append(W_ARC if Ls < 0.06 else 1.0)
        return D, W
    OPS = []
    for n, seg in (('CUTA_APUPort', 'APU'), ('CUTA_APUInlet', 'APU'), ('CUTA_APUExhaust', 'EXH')):
        pr = prism(bpy.data.objects[n]); D, W = densify(pr['poly'])
        if pr['ax'] == 0:
            side = 1 if pr['lo'] > 0 else -1
            pts = [(y, side*sig_z(y, z)) for y, z in D]; axis = Vector((side, 0, 0)); kind = 'x'
        elif pr['ax'] == 2:
            pts = [(y, (1 if x >= 0 else -1)*sig_x(y, x)) for x, y in D]; axis = Vector((0, 0, 1)); kind = 'z'; side = 0
        else: raise RuntimeError(n+' is a y-prism')
        ys = [p[0] for p in pts]; gs = [p[1] for p in pts]; yc = 0.5*(min(ys)+max(ys)); Lc = halfL(yc)
        op = dict(name=n, kind=kind, side=side, axis=axis, pts=pts, w=W, seg=seg, Lc=Lc, ylo=min(ys), yhi=max(ys),
                  yb=[min(ys)-MARGIN, max(ys)+MARGIN])
        if kind == 'x':
            sg = [abs(g) for g in gs]; op['sext'] = [min(sg), max(sg)]; op['sh'] = [min(sg)-MARGIN/Lc, max(sg)+MARGIN/Lc]
            if side > 0 or max(gs) > 0: R['warn'].append(n+': expected on the RH side only')
        else:
            if min(gs) > 0 or max(gs) < 0: raise RuntimeError(n+' does not cross the crown')
            ge = max(abs(g) for g in gs); op['sext'] = [0.0, ge]; op['sh'] = [0.0, ge+MARGIN/Lc]
        OPS.append(op)

    # ---------------------------------------------------------------- column targets
    def target_c(ops, Lref, W_rest, N_prev, step_in):
        req = []
        for op in ops:
            if op['sh'][0] > 1e-9: req.append((op['sh'][0], 0, op))
            req.append((op['sh'][1], 1, op))
        req.sort(key=lambda t: t[0])
        groups = []
        for r in req:
            if groups and (r[0]-groups[-1][-1][0])*Lref < D_MERGE: groups[-1].append(r)
            else: groups.append([r])
        lines = [0.0, 1.0]; merged = []
        for grp in groups:
            vals = [r[0] for r in grp]
            def ok(v):
                for val, kd, op in grp:
                    if kd == 0 and (op['sext'][0]-v)*Lref < M_MIN: return False
                    if kd == 1 and (v-op['sext'][1])*Lref < M_MIN: return False
                return True
            v = next((c for c in (min(vals), max(vals), 0.5*(min(vals)+max(vals))) if ok(c)), None)
            if v is None: R['warn'].append('block lines %s could not be merged' % [round(x, 4) for x in vals]); v = vals[0]
            if len(grp) > 1: merged.append([round(x, 4) for x in vals]+['->', round(v, 4)])
            for val, kd, op in grp: op['sh'][kd] = v
            lines.append(v)
        lines = sorted(set(lines)); cnt = []; ins = []
        for a, b in zip(lines[:-1], lines[1:]):
            inside = any(op['sh'][0]-1e-9 <= a and b <= op['sh'][1]+1e-9 for op in ops)
            cnt.append(max(1, int(round((b-a)*Lref/(step_in if inside else W_rest))))); ins.append(inside)
        if sum(cnt) % 2 != N_prev % 2:                                 # reductions remove 2 cells each: keep the parity
            cand = [k for k in range(len(cnt)) if not ins[k]]
            k = max(cand, key=lambda k: (lines[k+1]-lines[k])/cnt[k]); ln = (lines[k+1]-lines[k])*Lref
            up, dn = ln/(cnt[k]+1), (ln/(cnt[k]-1) if cnt[k] > 1 else 9.0)
            cnt[k] += 1 if abs(up-W_rest) <= abs(dn-W_rest) else -1
        S = [0.0]
        for (a, b), c in zip(zip(lines[:-1], lines[1:]), cnt): S += list(np.linspace(a, b, c+1)[1:])
        return np.array(S), dict(lines=[round(x, 4) for x in lines], cells=cnt, merged=merged)

    def place_groups(Na, k):
        avail = Na-2; P = []
        for i in range(k):
            c = 1+(i+0.5)*avail/k; p = int(round(c-1.5)); p = max(p, P[-1]+3 if P else 1); P.append(p)
        for i in range(len(P)-1, -1, -1):
            P[i] = min(P[i], (Na-4) if i == len(P)-1 else P[i+1]-3)
        if P and P[0] < 1: raise RuntimeError('cannot place %d groups in %d cells' % (k, Na))
        return P

    # ---------------------------------------------------------------- rings
    starts = [Y0]+[t+H_TR.get(t, STEP_Y) for t, _ in TRANS]; ends = [t for t, _ in TRANS]+[Y_END]
    def seg_ys(a, b, ops, step):
        keys = sorted(set([a, b]+[y for op in ops for y in op['yb']]+[y for y in TIP_KEYS if a < y < b]))
        if keys[0] < a-1e-9 or keys[-1] > b+1e-9: raise RuntimeError('block outside its segment %.3f-%.3f' % (a, b))
        ys = [keys[0]]
        for p, q in zip(keys[:-1], keys[1:]):
            inside = any(op['yb'][0]-1e-9 <= p and q <= op['yb'][1]+1e-9 for op in ops)
            st = STEP_IN_Y if inside else (STEP_TIP if p >= Y_TIPZONE-1e-9 else step); n = max(1, int(math.ceil((q-p)/st-1e-9)))
            ys += [p+(q-p)*k/n for k in range(1, n+1)]
        return ys
    rings = []; rows = []; segrep = []
    for k in range(len(starts)):
        spec = 'B' if k == 0 else TRANS[k-1][1]
        ops_k = [op for op in OPS if op['seg'] == spec]
        info = {}
        if k == 0:
            N = N0; S_start = S0; S_t = np.linspace(0, 1, N+1)
        else:
            Na = rings[-1]['N']
            if spec in ('APU', 'EXH'):
                Lref = halfL(float(np.mean([0.5*(op['ylo']+op['yhi']) for op in ops_k])))
                S_t, info = target_c(ops_k, Lref, W_APU if spec == 'APU' else W_EXH, Na, STEP_IN if spec == 'APU' else STEP_IN_EXH)
                N = len(S_t)-1
            else:
                N = spec; S_t = np.linspace(0, 1, N+1)
            kk = (Na-N)//2
            if (Na-N) % 2 or kk < 0 or 3*kk > Na-2: raise RuntimeError('reduction %d -> %d not possible' % (Na, N))
            P = place_groups(Na, kk); rm = set(h for p in P for h in (p+1, p+2))
            S_start = np.array([s for h, s in enumerate(rings[-1]['S']) if h not in rm])
            rows.append(P)
        a, b = starts[k], ends[k]
        ys = seg_ys(a, b, ops_k, STEP_Y)
        D = (min(op['yb'][0] for op in ops_k)-0.02-a) if ops_k else min(0.30 if k == 0 else D_RESP, 0.75*(b-a))
        if D < 0.10: R['warn'].append('segment %d: re-spacing over only %.2f m' % (k, D))
        t0 = 0.0 if k == 0 else T_FIRST
        for idx, y in enumerate(ys):
            t = (t0+(1-t0)*smooth((y-a)/D)) if D > 1e-6 else 1.0
            if idx > 0: rows.append(None)
            rings.append(dict(y=float(y), S=S_start+(S_t-S_start)*t, N=N, seg=k))
        segrep.append(dict(sta=[round(a, 3), round(b, 3)], cells_half=N, rings=len(ys), groups=(rows[-len(ys)] if k > 0 else None),
                           respace_m=round(D, 3), **info))
    NRG = len(rings)
    if len(rows) != NRG-1: raise RuntimeError('rows %d rings %d' % (len(rows), NRG))
    for i, rg in enumerate(rings):
        w = np.diff(rg['S'])*halfL(rg['y']); rg['wmin'] = float(w.min()); rg['wmax'] = float(w.max())
    for sr, k in zip(segrep, range(len(segrep))):
        rs = [rg for rg in rings if rg['seg'] == k]
        sr['cell_mm'] = [round(min(r['wmin'] for r in rs)*1000), round(max(r['wmax'] for r in rs)*1000)]
        sr['ring_step_mm'] = [round(min(b_['y']-a_['y'] for a_, b_ in zip(rs[:-1], rs[1:]))*1000), round(max(b_['y']-a_['y'] for a_, b_ in zip(rs[:-1], rs[1:]))*1000)] if len(rs) > 1 else None

    # ---------------------------------------------------------------- blocks (cell ranges)
    def ring_at(y):
        i = min(range(NRG), key=lambda i: abs(rings[i]['y']-y))
        if abs(rings[i]['y']-y) > 1e-7: raise RuntimeError('no ring at %.4f' % y)
        return i
    INB = set()
    for op in OPS:
        i0, i1 = ring_at(op['yb'][0]), ring_at(op['yb'][1])
        S = rings[i0]['S']; N = rings[i0]['N']
        for i in range(i0, i1+1):
            if rings[i]['N'] != N or np.max(np.abs(rings[i]['S']-S)) > 1e-9: raise RuntimeError(op['name']+': columns move inside the block')
        for i in range(i0, i1):
            if rows[i] is not None: raise RuntimeError(op['name']+': reduction inside the block')
        h0 = int(np.argmin(np.abs(S-op['sh'][0]))); h1 = int(np.argmin(np.abs(S-op['sh'][1])))
        if abs(S[h0]-op['sh'][0]) > 1e-9 or abs(S[h1]-op['sh'][1]) > 1e-9: raise RuntimeError(op['name']+': block line missing')
        if op['kind'] == 'x': j0, j1 = 2*N-h1, 2*N-h0
        else: j0, j1 = 2*N-h1, 2*N+h1
        op['blk'] = (i0, i1, j0, j1); op['cells'] = {(i, j % (2*N)) for i in range(i0, i1) for j in range(j0, j1)}
        if INB & op['cells']: raise RuntimeError(op['name']+': blocks overlap')
        INB |= op['cells']

    # ---------------------------------------------------------------- outer surface
    bm = bmesh.new(); GV = {}; PRM = {}; AX = {}; R0I = {}
    part = bm.faces.layers.int.new('fq_part'); tagl = bm.faces.layers.int.new('fq_tag')
    def ucol(i, j):
        N = rings[i]['N']; S = rings[i]['S']; jm = j % (2*N)
        return float(S[jm]) if jm <= N else 2.0-float(S[2*N-jm])
    def gcol(i, j):
        N = rings[i]['N']; S = rings[i]['S']; jm = j % (2*N)
        return float(S[jm]) if jm <= N else -float(S[2*N-jm])
    def gv(i, j):
        jm = j % (2*rings[i]['N']); key = (i, jm)
        if key not in GV:
            if i == 0:
                v = bm.verts.new(R0[jm][2]); R0I[v] = R0[jm][3]
            else: v = bm.verts.new(ptg(rings[i]['y'], gcol(i, jm)))
            GV[key] = v; PRM[v] = (rings[i]['y'], gcol(i, jm))
        return GV[key]
    outer = []
    def addf(vs, tg=0):
        f = bm.faces.new(vs); f[part] = 0; f[tagl] = tg; outer.append(f); return f
    nmid = 0
    for i in range(NRG-1):
        A = rings[i]; B = rings[i+1]; Na, Nb = A['N'], B['N']
        if rows[i] is None:
            for j in range(2*Na):
                if (i, j) not in INB: addf([gv(i, j), gv(i, j+1), gv(i+1, j+1), gv(i+1, j)])
            continue
        P = rows[i]; rm = set(h for p in P for h in (p+1, p+2))
        mh = {h: k for k, h in enumerate([h for h in range(Na+1) if h not in rm])}
        def mp(j):
            jm = j % (2*Na)
            return mh[jm] if jm <= Na else 2*Nb-mh[2*Na-jm]
        gst = [p for p in P]+[2*Na-p-3 for p in P]; ingrp = set(q+d for q in gst for d in range(3))
        for j in range(2*Na):
            if j not in ingrp: addf([gv(i, j), gv(i, j+1), gv(i+1, mp(j+1)), gv(i+1, mp(j))])
        ym = 0.5*(A['y']+B['y'])
        for q in gst:
            a = [gv(i, q+d) for d in range(4)]; b0 = gv(i+1, mp(q)); b1 = gv(i+1, mp(q+3))
            ut0, ut3 = ucol(i, q), ucol(i, q+3); ub0, ub1 = ucol(i+1, mp(q)), ucol(i+1, mp(q+3))
            cs = []
            for fr in (C1F, 1-C1F):
                u = 0.5*((ut0+fr*(ut3-ut0))+(ub0+fr*(ub1-ub0))); g = u if u <= 1 else u-2
                v = bm.verts.new(ptg(ym, g)); PRM[v] = (ym, g); cs.append(v); nmid += 1
            c1, c2 = cs
            addf([a[0], a[1], c1, b0], 90); addf([a[1], a[2], c2, c1], 90); addf([a[2], a[3], b1, c2], 90); addf([c1, c2, b1, b0], 90)
    # tip: last ring closes on today's apex vertex (N quads, 2 ring edges each; symmetric for any N)
    iL = NRG-1; NL = rings[iL]['N']; vt = bm.verts.new(TIP); PRM[vt] = (float(TIP.y), 0.0)
    for k in range(NL):
        addf([gv(iL, 2*k), gv(iL, 2*k+1), gv(iL, 2*k+2), vt], 96)
    # opening frames (as build_fusquad.py: block edge -> outline, corners matched, proportional spacing, Laplace-relaxed)
    loops = []
    for op in OPS:
        i0, i1, j0, j1 = op['blk']; Lc = op['Lc']
        L = [(i, j0) for i in range(i0, i1)]+[(i1, j) for j in range(j0, j1)]+[(i, j1) for i in range(i1, i0, -1)]+[(i0, j) for j in range(j1, j0, -1)]
        cidx = [0, i1-i0, (i1-i0)+(j1-j0), 2*(i1-i0)+(j1-j0)]
        B = [(rings[i]['y'], gcol(i, j)) for i, j in L]
        D = list(op['pts']); W = list(op['w'])
        if (poly_area(B) > 0) != (poly_area(D) > 0):
            n = len(D); D = D[::-1]; W = [W[n-2-k] for k in range(n-1)]+[W[n-1]]
        def met(p): return (p[0], p[1]*Lc)
        ks = [min(range(len(D)), key=lambda k: math.dist(met(D[k]), met(B[c]))) for c in cidx]
        n = len(D); rot = ks[0]; D = D[rot:]+D[:rot]; W = W[rot:]+W[:rot]; ks = [(k-rot) % n for k in ks]
        if not (ks[0] < ks[1] < ks[2] < ks[3]): R['warn'].append('%s: outline corners out of order %s' % (op['name'], ks))
        ks.append(n)
        CW = [0.0]
        for k in range(n):
            a, b = met(D[k]), met(D[(k+1) % n]); CW.append(CW[-1]+math.dist(a, b)*W[k])
        def at(c):
            k = int(np.clip(np.searchsorted(CW, c)-1, 0, n-1)); t = (c-CW[k])/max(CW[k+1]-CW[k], 1e-12)
            a, b = D[k], D[(k+1) % n]; return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
        O = []; cO = []
        for sdx in range(4):
            m0, m1 = cidx[sdx], (cidx[sdx+1] if sdx < 3 else len(L))
            seg = [met(B[m % len(L)]) for m in range(m0, m1+1)]
            cum = [0.0]
            for a, b in zip(seg[:-1], seg[1:]): cum.append(cum[-1]+math.dist(a, b))
            for q in range(m1-m0):
                f = cum[q]/cum[-1]; c = CW[ks[sdx]]+(CW[ks[sdx+1]]-CW[ks[sdx]])*f; O.append(at(c)); cO.append(c)
        nb = len(L)
        wmax = max(math.dist(met(B[m]), met(O[m])) for m in range(nb)); wmin = min(math.dist(met(B[m]), met(O[m])) for m in range(nb))
        nl = max(2, int(math.ceil(wmax/FRAME_STEP)))
        PB = np.array([met(p) for p in B]); PO = np.array([met(p) for p in O])
        PP = np.array([PB+(PO-PB)*(q/nl) for q in range(nl+1)])
        for _ in range(RELAX if nl > 1 else 0):
            PP[1:nl] = 0.25*(np.roll(PP[1:nl], 1, axis=1)+np.roll(PP[1:nl], -1, axis=1)+PP[0:nl-1]+PP[2:nl+1])
        # 1:3 refinement in the first band (as the nose frames, build_fusquad.py v2.2): rings 1..nl carry 3 points per coarse edge and
        # the outline 3 points per coarse stretch, so the round openings are not faceted (port 24 -> 72 outline points; cutter: 40)
        CWT = CW[-1]; OF = []
        for m in range(nb):
            c0 = cO[m]; c1 = cO[(m+1) % nb]+(CWT if m == nb-1 else 0.0)
            for k in range(3): OF.append(at(min(c0+(c1-c0)*k/3.0, CWT)))
        nf = 3*nb; OFM = np.array([met(p) for p in OF])
        CH = np.array([PO[m]*(1-k/3.0)+PO[(m+1) % nb]*(k/3.0) for m in range(nb) for k in range(3)])
        FP = {}
        for q in range(1, nl+1):
            Cq = np.array([PP[q][m]*(1-k/3.0)+PP[q][(m+1) % nb]*(k/3.0) for m in range(nb) for k in range(3)])
            FP[q] = OFM if q == nl else Cq+(OFM-CH)*(q/float(nl))**2
        def sarea(P_): P_ = np.array(P_); return 0.5*float(np.sum(P_[:, 0]*np.roll(P_[:, 1], -1)-np.roll(P_[:, 0], -1)*P_[:, 1]))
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
            for r in range(nf): QA.append(sarea([FP[q][r], FP[q][(r+1) % nf], FP[q+1][(r+1) % nf], FP[q+1][r]]))
        QA = np.array(QA); op['folded'] = int(min((QA > 0).sum(), (QA < 0).sum())); op['min_cell_mm2'] = round(float(np.min(np.abs(QA)))*1e6, 1)
        def mk(p2, t):
            y_, g_ = float(p2[0]), float(p2[1])/Lc
            v = bm.verts.new(ptg(y_, g_)); PRM[v] = (y_, g_); AX[v] = (op['axis'], t); return v
        R0v = [gv(i, j) for i, j in L]
        Mv = [(mk(MID2[m][0], 0.5/nl), mk(MID2[m][1], 0.5/nl)) for m in range(nb)]
        FV = {}
        for q in range(1, nl+1):
            if q < nl: FV[q] = [mk(FP[q][r], q/nl) for r in range(nf)]
            else:
                FV[q] = []
                for p in OF:
                    v = bm.verts.new(ptg(p[0], p[1])); PRM[v] = (p[0], p[1]); AX[v] = (op['axis'], 1.0); FV[q].append(v)
        tg = 80+OPS.index(op)
        for m in range(nb):
            a, b = m, (m+1) % nb; c0, c1 = R0v[a], R0v[b]; f0, f1, f2, f3 = FV[1][3*a], FV[1][3*a+1], FV[1][3*a+2], FV[1][3*b]; m1, m2 = Mv[m]
            for Q in ([c0, m1, f1, f0], [m1, m2, f2, f1], [m2, c1, f3, f2], [c0, c1, m2, m1]): addf(Q, tg)
        for q in range(1, nl):
            for r in range(nf): addf([FV[q][r], FV[q][(r+1) % nf], FV[q+1][(r+1) % nf], FV[q+1][r]], tg)
        loops.append((FV[nl], op)); op.update(loop=nf, coarse=nb, frame_loops=nl, frame_w_mm=[round(wmin*1000), round(wmax*1000)],
                                              cells_removed=len(op['cells']))
        # outline fit: outline vertices vs the cutter outline (x-prism: (y, z); z-prism: (x, y))
        poly = prism(bpy.data.objects[op['name']])['poly']
        def dpoly(p2):
            best = 9.0
            for k in range(len(poly)):
                a = Vector((poly[k][0], poly[k][1], 0)); b = Vector((poly[(k+1) % len(poly)][0], poly[(k+1) % len(poly)][1], 0))
                ab = b-a; t = max(0.0, min(1.0, (Vector((p2[0], p2[1], 0))-a).dot(ab)/max(ab.length_squared, 1e-12)))
                best = min(best, (a+ab*t-Vector((p2[0], p2[1], 0))).length)
            return best
        op['outline_fit_mm'] = round(max(dpoly((v.co.y, v.co.z) if op['kind'] == 'x' else (v.co.x, v.co.y)) for v in FV[nl])*1000, 3)
    # orientation: outer normals outward
    bmesh.ops.recalc_face_normals(bm, faces=outer)
    if sum(1 for f in outer if f.normal.dot(radial(f.calc_center_median())) > 0) < len(outer)//2:
        for f in outer: f.normal_flip()
    bm.normal_update()
    inward = [f for f in outer if f.normal.dot(radial(f.calc_center_median())) <= 0]
    R['outer_inward'] = len(inward); R['outer_inward_at'] = [tuple(round(c, 3) for c in f.calc_center_median()) for f in inward[:10]]

    # ---------------------------------------------------------------- inner shell, rims, caps
    i_ie = min(range(NRG), key=lambda i: abs(rings[i]['y']-Y_IN_END))
    if any(op['blk'][0] <= i_ie <= op['blk'][1] for op in OPS): raise RuntimeError('inner cap ring inside an opening block')
    y_ie = rings[i_ie]['y']
    inf = [f for f in outer if f[tagl] != 96 and all(PRM[v][0] <= y_ie+1e-7 for v in f.verts)]
    over = set(v for f in inf for v in f.verts); IV = {}
    for v in over:
        if v in R0I: IV[v] = bm.verts.new(R0I[v]); continue          # exact FUS_Barrel inner ring
        nrm = v.normal.copy()
        if nrm.dot(radial(v.co)) < 0: nrm.negate()
        e = nrm
        if v in AX:
            a, w = AX[v]; e = ((1-w)*nrm+w*a).normalized()
        IV[v] = bm.verts.new(v.co-e*(TH/max(e.dot(nrm), 0.35)))
    inner = []
    for f in inf:
        g = bm.faces.new([IV[v] for v in reversed(f.verts)]); g[part] = 1; g[tagl] = f[tagl]; inner.append(g)
    sharp = []; rims = []
    for ov, op in loops:
        nb = len(ov)
        for m in range(nb):
            a, b = ov[m], ov[(m+1) % nb]
            g = bm.faces.new([b, a, IV[a], IV[b]]); g[part] = 2; g[tagl] = 80+OPS.index(op); rims.append(g)
            sharp += [(a, b), (IV[a], IV[b])]
    r0 = [gv(0, j) for j in range(2*N0)]; ends_ = []
    for m in range(2*N0):
        a, b = r0[m], r0[(m+1) % (2*N0)]
        g = bm.faces.new([a, b, IV[b], IV[a]]); g[part] = 3; ends_.append(g); sharp += [(a, b), (IV[a], IV[b])]
    Nie = rings[i_ie]['N']; ir = [IV[gv(i_ie, j)] for j in range(2*Nie)]
    ci = bm.verts.new(sum((v.co for v in ir), Vector())/len(ir)); caps = []
    for k in range(Nie):
        g = bm.faces.new([ir[2*k], ir[2*k+1], ir[(2*k+2) % (2*Nie)], ci]); g[part] = 1; g[tagl] = 95; caps.append(g)
    sharp += [(ir[m], ir[(m+1) % (2*Nie)]) for m in range(2*Nie)]
    allf = list(bm.faces); bmesh.ops.recalc_face_normals(bm, faces=allf)
    if sum(1 for f in outer if f.normal.dot(radial(f.calc_center_median())) > 0) < len(outer)//2:
        for f in bm.faces: f.normal_flip()
    for a, b in sharp:
        e = bm.edges.get((a, b))
        if e: e.smooth = False
    for f in bm.faces: f.smooth = True

    # ---------------------------------------------------------------- checks
    from collections import Counter
    nm = sum(1 for e in bm.edges if not e.is_manifold); bnd = sum(1 for e in bm.edges if e.is_boundary)
    types = Counter(len(f.verts) for f in bm.faces)
    VB = [Vector(p) for p in co.reshape(-1, 3)]+[Vector(TIP)]; FBF = []
    for k in range(NR-1):
        for j in range(80):
            a = k*81+j; FBF.append((a, a+1, a+82, a+81))
    for j in range(80):
        a = (NR-1)*81+j; FBF.append((a, a+1, len(VB)-1))
    TB = BVHTree.FromPolygons(VB, FBF)
    def dev(p): q = Vector((abs(p.x), p.y, p.z)); h = TB.find_nearest(q); return h[3] if h[0] is not None else 9.0
    ov_set = set(v for f in outer for v in f.verts)
    dv = [dev(v.co) for v in ov_set]; dfc = [dev(f.calc_center_median()) for f in outer]
    th = [(v.co-IV[v].co).length for v in over if v not in AX]
    def minang(f):
        n = f.normal; vs = [v.co for v in f.verts]; mn = 180.0
        for k in range(len(vs)):
            a = vs[k-1]-vs[k]; b = vs[(k+1) % len(vs)]-vs[k]
            if a.length < 1e-9 or b.length < 1e-9: return 0.0
            ang = math.degrees(a.angle(b))
            if a.cross(b).dot(n) > 0: ang = 360-ang                     # reflex corner (non-convex quad)
            mn = min(mn, ang if ang <= 180 else -ang)
        return mn
    angs = [minang(f) for f in outer]
    # symmetry: every outer vertex has a mirror twin
    from mathutils.kdtree import KDTree
    kd = KDTree(len(ov_set)); ovl = list(ov_set)
    for k, v in enumerate(ovl): kd.insert(v.co, k)
    kd.balance()
    def in_rh_block(v):                                                # RH-only openings: no mirror twin there
        y, g = PRM.get(v, (0.0, 0.0))
        return any(op['kind'] == 'x' and op['yb'][0]-1e-6 <= y <= op['yb'][1]+1e-6 and op['sh'][0]-1e-6 <= abs(g) <= op['sh'][1]+1e-6
                   for op in OPS)
    asym = [kd.find(Vector((-v.co.x, v.co.y, v.co.z)))[2] for v in ovl if not in_rh_block(v)] or [0.0]
    me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
    me.materials.append(FB.data.materials[0]); me.materials.append(bpy.data.materials.get('M_BayPrimer') or FB.data.materials[0])
    C_Q = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(C_Q)
    ob = bpy.data.objects.new(NAME, me); C_Q.objects.link(ob)
    ob['tag'] = TAG
    ob['detail'] = ("Aft fuselage + tail cone STA %.2f-%.3f as a clean quad shell (exterior pass step 3): sampled from FUS_Body, %d rings, "
                    "%s cells per half (3->1 reductions), APU inlet / port / exhaust as quad frames on the cutter outlines, 20 mm skin "
                    "(inner capped at STA %.2f), STA 16.43 ring = FUS_Barrel end ring - review only"
                    % (Y0, TIP.y, NRG, '-'.join(str(s['cells_half']) for s in segrep), y_ie))
    mo = me.copy(); mo.name = NAME+"_Outer"; bo = bmesh.new(); bo.from_mesh(mo); pl2 = bo.faces.layers.int.get('fq_part')
    bmesh.ops.delete(bo, geom=[f for f in bo.faces if f[pl2] != 0], context='FACES'); bo.to_mesh(mo); bo.free()
    oo = bpy.data.objects.new(NAME+"_Outer", mo); C_Q.objects.link(oo)
    dg = bpy.context.evaluated_depsgraph_get(); oe = FB.evaluated_get(dg); m2 = oe.to_mesh()
    bc = bmesh.new(); bc.from_mesh(m2); oe.to_mesh_clear(); bc.transform(FB.matrix_world)
    be = bc.copy(); kill = []
    for f in bc.faces:
        c = f.calc_center_median()
        if c.y < Y0 or dev(c) > 0.003 or f.normal.dot(radial(c)) <= 0: kill.append(f)
    bmesh.ops.delete(bc, geom=kill, context='FACES')
    cnt = Counter(min(len(f.verts), 9) for f in bc.faces); mx = max((len(f.verts) for f in bc.faces), default=0)
    m3 = bpy.data.meshes.new("FUSQ_AftCur"); bc.to_mesh(m3); bc.free(); m3.materials.append(FB.data.materials[0])
    oc = bpy.data.objects.new("FUSQ_AftCur", m3); C_Q.objects.link(oc)
    bmesh.ops.delete(be, geom=[f for f in be.faces if f.calc_center_median().y > Y0+1e-4], context='FACES')
    m4 = bpy.data.meshes.new("FUSQ_AftFwd"); be.to_mesh(m4); be.free()
    for mm in FB.data.materials: m4.materials.append(mm)
    of = bpy.data.objects.new("FUSQ_AftFwd", m4); C_Q.objects.link(of)
    mw = bpy.data.materials.get('M_TrialWire') or bpy.data.materials.new('M_TrialWire'); mw.diffuse_color = (0.02, 0.02, 0.025, 1)
    for src, nm_ in ((oo, NAME+"_Wire"), (oc, "FUSQ_AftCur_Wire")):
        w = bpy.data.objects.new(nm_, src.data.copy()); C_Q.objects.link(w)
        w.data.materials.clear(); w.data.materials.append(mw)
        wm = w.modifiers.new("W", 'WIREFRAME'); wm.thickness = 0.0025; wm.use_replace = True; wm.offset = 1.0
    if not globals().get('KEEP_VISIBLE'):
        C_Q.hide_render = True
        lc = bpy.context.view_layer.layer_collection.children.get(COLL)
        if lc: lc.hide_viewport = True
    bpy.context.view_layer.update()
    R.update(rings=NRG, segments=segrep, mid_verts=nmid, verts=len(me.vertices), faces=len(me.polygons), types=dict(types), non_manifold=nm,
             boundary=bnd, outer_faces=len(outer), inner_end=round(y_ie, 3), tip=[round(c, 4) for c in TIP],
             dev_vert_mm=[round(float(np.mean(dv))*1000, 2), round(float(np.max(dv))*1000, 2)],
             dev_face_mm=[round(float(np.mean(dfc))*1000, 2), round(float(np.percentile(dfc, 99))*1000, 2), round(float(np.max(dfc))*1000, 2)],
             skin_mm=[round(min(th)*1000, 2), round(max(th)*1000, 2)],
             min_angle_deg=[round(min(angs), 1), sum(1 for a in angs if a < 30), sum(1 for a in angs if a < 0)],
             asym_mm=round(max(asym)*1000, 3),
             cur_faces=sum(cnt.values()), cur_types={str(k): v for k, v in cnt.items()}, cur_max_ngon=mx,
             blocks={op['name']: dict(rings=[op['blk'][0], op['blk'][1]], cells=op['cells_removed'], loop=op['loop'], fl=op['frame_loops'],
                                      fw_mm=op['frame_w_mm'], folded=op['folded'], fit_mm=op['outline_fit_mm'], coarse=op['coarse'], min_cell_mm2=op['min_cell_mm2'],
                                      y=[round(op['yb'][0], 3), round(op['yb'][1], 3)],
                                      margin_mm=[round((op['ylo']-op['yb'][0])*1000), round((op['yb'][1]-op['yhi'])*1000),
                                                 round((op['sext'][0]-op['sh'][0])*op['Lc']*1000) if op['kind'] == 'x' else None,
                                                 round((op['sh'][1]-op['sext'][1])*op['Lc']*1000)]) for op in OPS},
             t=round(time.time()-T0, 1))
    return R

def install():
    # the author 2026-10-15 ("keep the new rear section"): the shell goes into EXT_Fuselage as FUS_Aft, PARKED like FUS_Barrel (hidden, so
    # the exporter skips it); FUS_Body untouched.  Go-live is one later step for the whole quad fuselage: join FUS_Barrel + FUS_Aft on the
    # STA 16.43 ring (drop both end rims), today's surface normals on the outer skin (tools/ext/aft_surface_normals.py), FUS_Body off.
    me = bpy.data.objects[NAME].data
    ob = bpy.data.objects.get('FUS_Aft')
    if ob:
        old = ob.data; ob.data = me
        if old.users == 0: bpy.data.meshes.remove(old)
    else:
        ob = bpy.data.objects.new('FUS_Aft', me); bpy.data.collections['EXT_Fuselage'].objects.link(ob)
    me.name = 'FUS_Aft'
    for c in list(ob.users_collection):
        if c.name != 'EXT_Fuselage': c.objects.unlink(ob)
    ob['tag'] = TAG
    ob['detail'] = bpy.data.objects[NAME]['detail'].replace(' - review only', ' - installed %s' % time.strftime('%Y-%m-%d'))
    ob['status'] = ("approved by the author 2026-10-15 ('keep the new rear section'); parked (hidden) like FUS_Barrel until the whole quad "
                    "fuselage goes live (join on the STA 16.43 ring, surface normals, FUS_Body off)")
    ob.hide_render = True; ob.hide_set(True)
    for o in [o for o in bpy.data.objects if o.name.startswith('FUSQ_')]:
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
        if globals().get('INSTALL'): result = install()
    except Exception as ex:
        import traceback; R['error'] = traceback.format_exc()[-1500:]; result = R
FUSQ_AFT = result
