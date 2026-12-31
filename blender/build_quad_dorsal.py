# DO328JET - EXTERIOR PASS step 4c (2026-10-16): top fairing FUS_Dorsal (cockpit-roof hood + wing-box centre section + aft fairing,
# STA 3.72-14.36) as a clean quad shell.  Same method as build_fusquad.py / build_fusquad_aft.py:
#   * every outer vertex sampled from FUS_Dorsal's own loft (build_fus.py: 114 half-rings x 42 points - top 0-9, shoulder 10-26, wall
#     26-31, buried bottom 31-41 - closed today by its Mirror modifier), so the shape is today's; both sides one mesh, RH mirrored;
#   * columns = the loft's own 42 point lines (feature lines: crown, shoulder, wall corner, bottom), plus the opening block lines;
#     rings = the loft's rings plus the block bounds;
#   * openings as blocks of cells with quad frames (1:3 refinement in the first band) ending on the cutter outlines, reveals along the
#     cutter axis like today's boolean walls: ECS NACA inlets L / R (CUT_ECS, x-prisms - DET_ECSInlet_L/R sit in them) and the roof
#     hatch (CUT_Dorsal/CUT_HATCH_Roof, z-prism) through the hood top AND its buried bottom, as today;
#   * 20 mm skin built explicitly (outer + inner + rims; today: Solidify + booleans), inner offset clamped to 45 % of the local
#     thickness where the hood is thinner than 2 x 20 mm; hollow only between two inner caps (ends stay solid, as thin as 5 cm),
#     each cap ring chosen so its filled cap stays clear of the outer skin (checked: outer / inner crossings 0).  Left as today:
#     the inner faces fold at the sharp wall-foot corner, buried under the fuselage skin;
#   * front: the loft's zero-width first ring (STA 3.72) is welded LH = RH (knife edge, as the Mirror makes it today); aft: the pole
#     at STA 14.36 closes with one quad per two ring edges (today: a triangle fan).
# Review: builds into the hidden collection QUAD_Dorsal; nothing existing is changed.  Objects: DORQ_Dorsal (shell),
# DORQ_Dorsal_Outer (outer skin), DORQ_Cur (today's evaluated outer skin, comparison), wire twins.  INSTALL=True (the author 2026-10-16) parks it in EXT_Fuselage as FUS_DorsalQuad (hidden).  exec() with optional REMOVE=True,
# KEEP_VISIBLE=True.  Result in the global DORQ.
import bpy, bmesh, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); TAG = "quad_dorsal_v1c"
COLL = "QUAD_Dorsal"; NAME = "DORQ_Dorsal"; SRC = "FUS_Dorsal"
TH = 0.020
LP = 42; NU = LP-1                                # loft points per half-ring, u = 0 (crown) .. 41 (bottom centre)
MARGIN = 0.035; SNAP_U = 0.30                     # block edge -> outline; block lines this close to a loft line replace it
STEP_IN_Y = 0.045; RING_MIN = 0.015               # rings inside blocks; loft rings closer than this to a block bound are dropped
FRAME_STEP = 0.040; RELAX = 80; W_ARC = 2.5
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
    nv = len(SO.data.vertices); NRB = (nv-1)//LP
    co = np.array([(M @ v.co)[:] for v in SO.data.vertices])
    RB = co[:NRB*LP].reshape(NRB, LP, 3); POLE = Vector(co[NRB*LP])
    RYB = RB[:, 0, 1]
    if float(np.max(np.ptp(RB[:, :, 1], axis=1))) > 1e-6: raise RuntimeError('FUS_Dorsal is not the build_fus.py loft (rings not planar)')
    if abs(POLE.y-14.36) > 0.01 or abs(POLE.x) > 1e-6: raise RuntimeError('aft pole not where expected')
    IDX = np.arange(LP, dtype=float)
    _RC = {}
    def ring(y):
        key = round(float(y), 7)
        if key not in _RC:
            k = int(np.clip(np.searchsorted(RYB, y)-1, 0, NRB-2)); t = (y-RYB[k])/(RYB[k+1]-RYB[k]); t = min(max(t, 0.0), 1.0)
            _RC[key] = RB[k]*(1-t)+RB[k+1]*t
        return _RC[key]
    def pu(y, u, side=1):
        r = ring(y); u = min(max(u, 0.0), float(NU)); i = min(int(u), NU-1); t = u-i; q = r[i]*(1-t)+r[i+1]*t
        return Vector((side*q[0], y, q[2]))
    def pU(y, U):                                   # full-ring parameter: 0 crown, 41 bottom centre (LH), 82 crown again (RH side)
        U = U % (2.0*NU)
        return pu(y, U, 1) if U <= NU else pu(y, 2.0*NU-U, -1)
    def u_side(y, z):                               # shoulder + wall (z falls monotonically, u 10..31)
        r = ring(y); zs = r[10:32, 2]; return float(10+np.interp(-z, -zs, np.arange(22.0)))
    def u_top(y, x):                                # crown -> wall corner (x grows, u 0..26)
        r = ring(y); return float(np.interp(abs(x), r[0:27, 0], np.arange(27.0)))
    def u_bot(y, x):                                # buried bottom, wall foot -> centre (x falls, u 31..41)
        r = ring(y); xs = r[31:42, 0]; return float(31+np.interp(-abs(x), -xs, np.arange(11.0)))
    def m_u(y, u):                                  # metres per unit u near (y, u)
        return (pu(y, min(u+0.5, NU))-pu(y, max(u-0.5, 0.0))).length/(min(u+0.5, NU)-max(u-0.5, 0.0))
    def zc(y):
        r = ring(min(max(y, RYB[0]), RYB[-1])); return 0.5*(r[0, 2]+r[NU, 2])
    def radial(p): return Vector((p.x, 0.0, p.z-zc(p.y)))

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
    for cut, kind in (('CUT_ECSInlet_L', 'side'), ('CUT_ECSInlet_R', 'side'), ('CUT_HATCH_Roof', 'crown'), ('CUT_HATCH_Roof', 'keel')):
        pr = prism(bpy.data.objects[cut]); D, W = densify(pr['poly'])
        if kind == 'side':
            if pr['ax'] != 0: raise RuntimeError(cut+' is not an x-prism')
            side = 1 if pr['lo'] > 0 else -1
            us = [u_side(y, z) for y, z in D]
            pts = [(y, u if side > 0 else 2*NU-u) for (y, z), u in zip(D, us)]
            axis = Vector((side, 0, 0)); u0, u1 = min(us), max(us)
        else:
            if pr['ax'] != 2: raise RuntimeError(cut+' is not a z-prism')
            if kind == 'crown':
                us = [u_top(y, x) for x, y in D]
                pts = [(y, 2*NU+u if x >= 0 else 2*NU-u) for (x, y), u in zip(D, us)]; axis = Vector((0, 0, 1))
            else:
                us = [u_bot(y, x) for x, y in D]
                pts = [(y, u if x >= 0 else 2*NU-u) for (x, y), u in zip(D, us)]; axis = Vector((0, 0, -1))
            side = 0; u0, u1 = min(us), max(us)
        ys = [p[0] for p in pts]; yc = 0.5*(min(ys)+max(ys)); uc = 0.5*(u0+u1); mu = m_u(yc, uc)
        op = dict(name=cut, label=cut+('' if kind == 'side' else '_'+kind), kind=kind, side=side, axis=axis, pts=pts, w=W, mu=mu,
                  ylo=min(ys), yhi=max(ys), yb=[min(ys)-MARGIN, max(ys)+MARGIN], uext=[u0, u1])
        if kind == 'side': op['ub'] = [u0-MARGIN/mu, u1+MARGIN/mu]
        elif kind == 'crown': op['ub'] = [0.0, u1+MARGIN/mu]
        else: op['ub'] = [u0-MARGIN/mu, float(NU)]
        OPS.append(op)
    # the hatch's top and bottom blocks share their rings
    hb = [op for op in OPS if op['name'] == 'CUT_HATCH_Roof']
    yb = [min(op['yb'][0] for op in hb), max(op['yb'][1] for op in hb)]
    for op in hb: op['yb'] = list(yb)
    ecs = [op for op in OPS if op['kind'] == 'side']                 # the two ECS blocks are mirror images: same rings, same lines
    if len(ecs) == 2:
        yb2 = [min(op['yb'][0] for op in ecs), max(op['yb'][1] for op in ecs)]
        ub2 = [min(op['ub'][0] for op in ecs), max(op['ub'][1] for op in ecs)]
        for op in ecs: op['yb'] = list(yb2); op['ub'] = list(ub2)

    # ---------------------------------------------------------------- columns (u lines per half, both sides mirrored)
    lines = [float(i) for i in range(LP)]
    for op in OPS:
        for v in op['ub']:
            if v <= 1e-9 or v >= NU-1e-9: continue
            k = int(round(v))
            if abs(v-k) < SNAP_U and 0 < k < NU: lines[k] = v
            else: lines.append(v)
    UL = sorted(set(round(v, 6) for v in lines)); NC = len(UL)-1          # cells per half
    def hidx(u):
        k = int(np.argmin(np.abs(np.array(UL)-u)))
        if abs(UL[k]-u) > 1e-5: raise RuntimeError('no column line at u %.4f' % u)
        return k
    def Ucol(j):                                    # unwrapped full index -> full-ring parameter (continuous, may exceed 82)
        jm = j % (2*NC); base = 2.0*NU*(j//(2*NC))
        return base+(UL[jm] if jm <= NC else 2.0*NU-UL[2*NC-jm])

    # ---------------------------------------------------------------- rings
    keys = set(round(float(y), 6) for y in RYB)
    for a, b in sorted(set(tuple(op['yb']) for op in OPS)):
        keys = set(y for y in keys if not (a-RING_MIN < y < b+RING_MIN))      # loft rings inside / hugging the block go
        n = max(1, int(math.ceil((b-a)/STEP_IN_Y))); keys |= {round(a+(b-a)*k/n, 6) for k in range(n+1)}
    YL = sorted(keys); NRG = len(YL)
    if abs(YL[0]-RYB[0]) > 1e-6: raise RuntimeError('first ring moved')

    # ---------------------------------------------------------------- blocks
    def ring_at(y):
        i = int(np.argmin(np.abs(np.array(YL)-y)))
        if abs(YL[i]-y) > 1e-6: raise RuntimeError('no ring at %.4f' % y)
        return i
    INB = set()
    for op in OPS:
        i0, i1 = ring_at(op['yb'][0]), ring_at(op['yb'][1])
        if op['kind'] == 'side':
            h0, h1 = hidx(op['ub'][0]), hidx(op['ub'][1])
            j0, j1 = (h0, h1) if op['side'] > 0 else (2*NC-h1, 2*NC-h0)
        elif op['kind'] == 'crown':
            h = hidx(op['ub'][1]); j0, j1 = 2*NC-h, 2*NC+h
        else:
            h = hidx(op['ub'][0]); j0, j1 = h, 2*NC-h
        op['blk'] = (i0, i1, j0, j1); op['cells'] = {(i, j % (2*NC)) for i in range(i0, i1) for j in range(j0, j1)}
        if INB & op['cells']: raise RuntimeError(op['label']+': blocks overlap')
        INB |= op['cells']

    # ---------------------------------------------------------------- outer surface
    bm = bmesh.new(); GV = {}; PRM = {}; AX = {}
    part = bm.faces.layers.int.new('fq_part'); tagl = bm.faces.layers.int.new('fq_tag')
    def gv(i, j):
        jm = j % (2*NC)
        if i == 0: jm = min(jm, 2*NC-jm)            # STA 3.72: zero-width ring, LH = RH (knife edge)
        key = (i, jm)
        if key not in GV:
            U = Ucol(jm); v = bm.verts.new(pU(YL[i], U)); GV[key] = v; PRM[v] = (YL[i], U)
        return GV[key]
    outer = []
    def addf(vs, tg=0):
        f = bm.faces.new(vs); f[part] = 0; f[tagl] = tg; outer.append(f); return f
    for i in range(NRG-1):
        for j in range(2*NC):
            if (i, j) in INB: continue
            vs = [gv(i, j), gv(i, j+1), gv(i+1, j+1), gv(i+1, j)]
            if len(set(vs)) < 4: R['warn'].append('degenerate quad ring %d col %d' % (i, j)); continue
            addf(vs)
    vt = bm.verts.new(POLE); PRM[vt] = (float(POLE.y), 0.0); iL = NRG-1
    for k in range(NC):
        addf([gv(iL, 2*k), gv(iL, 2*k+1), gv(iL, 2*k+2), vt], 96)
    # opening frames (block edge -> outline, corners matched, proportional, Laplace-relaxed, 1:3 refinement in the first band)
    loops = []
    for op in OPS:
        i0, i1, j0, j1 = op['blk']; mu = op['mu']
        L = [(i, j0) for i in range(i0, i1)]+[(i1, j) for j in range(j0, j1)]+[(i, j1) for i in range(i1, i0, -1)]+[(i0, j) for j in range(j1, j0, -1)]
        cidx = [0, i1-i0, (i1-i0)+(j1-j0), 2*(i1-i0)+(j1-j0)]
        B = [(YL[i], Ucol(j)) for i, j in L]
        D = list(op['pts']); W = list(op['w'])
        if (poly_area(B) > 0) != (poly_area(D) > 0):
            n = len(D); D = D[::-1]; W = [W[n-2-k] for k in range(n-1)]+[W[n-1]]
        def met(p): return (p[0], p[1]*mu)
        ks = [min(range(len(D)), key=lambda k: math.dist(met(D[k]), met(B[c]))) for c in cidx]
        n = len(D); rot = ks[0]; D = D[rot:]+D[:rot]; W = W[rot:]+W[:rot]; ks = [(k-rot) % n for k in ks]
        if not (ks[0] < ks[1] < ks[2] < ks[3]): R['warn'].append('%s: outline corners out of order %s' % (op['label'], ks))
        ks.append(n)
        CW = [0.0]
        for k in range(n):
            a, b = met(D[k]), met(D[(k+1) % n]); CW.append(CW[-1]+math.dist(a, b)*W[k])
        def at(c):
            k = int(np.clip(np.searchsorted(CW, c)-1, 0, n-1)); t = (c-CW[k])/max(CW[k+1]-CW[k], 1e-12)
            a, b = D[k], D[(k+1) % n]; return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
        O = []; cO = []
        if op['kind'] == 'side':
            # ECS NACA planform (pointed tip, square throat corners): radial mapping from the outline's centroid (star-shaped -> the
            # frame loops cannot fold), the two throat corners snapped to the nearest frame vertex (as the MLG bay in build_fusquad.py)
            Dm_ = np.array([met(p) for p in D]); x_, y_ = Dm_[:, 0], Dm_[:, 1]; x1_, y1_ = np.roll(x_, -1), np.roll(y_, -1)
            cA = x_*y1_-x1_*y_; A_ = cA.sum()/2; cc = np.array([((x_+x1_)*cA).sum()/(6*A_), ((y_+y1_)*cA).sum()/(6*A_)])
            e_ = np.roll(Dm_, -1, 0)-Dm_; w_ = Dm_-cc
            for p in B:
                dv = np.array(met(p))-cc; dv = dv/np.linalg.norm(dv); den = dv[0]*(-e_[:, 1])-dv[1]*(-e_[:, 0])
                with np.errstate(divide='ignore', invalid='ignore'):
                    t_ = (w_[:, 0]*(-e_[:, 1])-w_[:, 1]*(-e_[:, 0]))/den; u_ = (dv[0]*w_[:, 1]-dv[1]*w_[:, 0])/den
                ok = (np.abs(den) > 1e-12) & (t_ > 0) & (u_ >= -1e-9) & (u_ <= 1+1e-9)
                kk = int(np.argmin(np.where(ok, t_, np.inf))); uu = float(np.clip(u_[kk], 0.0, 1.0))
                cO.append(CW[kk]+(CW[kk+1]-CW[kk])*uu)
            ang = np.array([math.atan2(*(np.array(met(at(c)))-cc)[::-1]) for c in cO])
            for k in range(n):                          # sharp corners (turn > 40 deg)
                a1 = Dm_[k]-Dm_[k-1]; b1 = Dm_[(k+1) % n]-Dm_[k]
                tr = math.degrees(abs(math.atan2(a1[0]*b1[1]-a1[1]*b1[0], float(a1 @ b1))))
                if tr > 40.0:
                    ak = math.atan2(*(Dm_[k]-cc)[::-1]); m = int(np.argmin(np.abs((ang-ak+np.pi) % (2*np.pi)-np.pi))); cO[m] = CW[k]
            O = [at(c % CW[-1]) for c in cO]
            for m in range(1, len(cO)):                 # unwrap: the arc position grows round the loop
                while cO[m] < cO[m-1]-1e-12: cO[m] += CW[-1]
            op['map'] = 'radial'
        else:
            for sdx in range(4):
                m0, m1 = cidx[sdx], (cidx[sdx+1] if sdx < 3 else len(L))
                seg = [met(B[m % len(L)]) for m in range(m0, m1+1)]
                cum = [0.0]
                for a, b in zip(seg[:-1], seg[1:]): cum.append(cum[-1]+math.dist(a, b))
                for q in range(m1-m0):
                    f = cum[q]/cum[-1]; c = CW[ks[sdx]]+(CW[ks[sdx+1]]-CW[ks[sdx]])*f; O.append(at(c)); cO.append(c)
            op['map'] = 'corners'
        nb = len(L)
        wmax = max(math.dist(met(B[m]), met(O[m])) for m in range(nb)); wmin = min(math.dist(met(B[m]), met(O[m])) for m in range(nb))
        nl = max(2, int(math.ceil(wmax/FRAME_STEP)))
        PB = np.array([met(p) for p in B]); PO = np.array([met(p) for p in O])
        PP = np.array([PB+(PO-PB)*(q/nl) for q in range(nl+1)])
        for _ in range(RELAX if (nl > 1 and op['map'] != 'radial') else 0):     # radial frames stay on their rays (no folds)
            PP[1:nl] = 0.25*(np.roll(PP[1:nl], 1, axis=1)+np.roll(PP[1:nl], -1, axis=1)+PP[0:nl-1]+PP[2:nl+1])
        CWT = CW[-1]; OF = []
        for m in range(nb):
            c0 = cO[m]; c1 = cO[m+1] if m < nb-1 else cO[0]+CWT
            for k in range(3): OF.append(at((c0+(c1-c0)*k/3.0) % CWT if (c0+(c1-c0)*k/3.0) != CWT else CWT))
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
        sgn = 1 if (QA > 0).sum() >= (QA < 0).sum() else -1; bad = np.nonzero(QA*sgn <= 0)[0]
        op['fold_where'] = [('T%d' % (k//4) if k < 4*nb else 'F%d.%d' % ((k-4*nb)//nf+1, (k-4*nb) % nf)) for k in bad[:12]]
        if globals().get('DEBUG') == op['label']:
            R['dbg'] = dict(B=[(round(p[0], 4), round(p[1], 3)) for p in B], O=[(round(p[0], 4), round(p[1], 3)) for p in O], mu=mu,
                            D=[(round(p[0], 4), round(p[1], 3)) for p in D[::3]], PP=np.round(PP, 4).tolist())
        def mk(p2, t):
            y_, U_ = float(p2[0]), float(p2[1])/mu
            v = bm.verts.new(pU(y_, U_)); PRM[v] = (y_, U_); AX[v] = (op['axis'], t); return v
        R0v = [gv(i, j) for i, j in L]
        Mv = [(mk(MID2[m][0], 0.5/nl), mk(MID2[m][1], 0.5/nl)) for m in range(nb)]
        FV = {}
        for q in range(1, nl+1):
            if q < nl: FV[q] = [mk(FP[q][r], q/nl) for r in range(nf)]
            else:
                FV[q] = []
                for p in OF:
                    v = bm.verts.new(pU(p[0], p[1])); PRM[v] = (p[0], p[1]); AX[v] = (op['axis'], 1.0); FV[q].append(v)
        tg = 80+OPS.index(op)
        for m in range(nb):
            a, b = m, (m+1) % nb; c0, c1 = R0v[a], R0v[b]; f0, f1, f2, f3 = FV[1][3*a], FV[1][3*a+1], FV[1][3*a+2], FV[1][3*b]; m1, m2 = Mv[m]
            for Q in ([c0, m1, f1, f0], [m1, m2, f2, f1], [m2, c1, f3, f2], [c0, c1, m2, m1]): addf(Q, tg)
        for q in range(1, nl):
            for r in range(nf): addf([FV[q][r], FV[q][(r+1) % nf], FV[q+1][(r+1) % nf], FV[q+1][r]], tg)
        loops.append((FV[nl], op)); op.update(loop=nf, coarse=nb, frame_loops=nl, frame_w_mm=[round(wmin*1000), round(wmax*1000)],
                                              cells_removed=len(op['cells']))
        poly = prism(bpy.data.objects[op['name']])['poly']
        def dpoly(p2):
            best = 9.0
            for k in range(len(poly)):
                a = Vector((poly[k][0], poly[k][1], 0)); b = Vector((poly[(k+1) % len(poly)][0], poly[(k+1) % len(poly)][1], 0))
                ab = b-a; t = max(0.0, min(1.0, (Vector((p2[0], p2[1], 0))-a).dot(ab)/max(ab.length_squared, 1e-12)))
                best = min(best, (a+ab*t-Vector((p2[0], p2[1], 0))).length)
            return best
        op['outline_fit_mm'] = round(max(dpoly((v.co.y, v.co.z) if op['kind'] == 'side' else (v.co.x, v.co.y)) for v in FV[nl])*1000, 3)
    bmesh.ops.recalc_face_normals(bm, faces=outer)
    if sum(1 for f in outer if f.normal.dot(radial(f.calc_center_median())) > 0) < len(outer)//2:
        for f in outer: f.normal_flip()
    bm.normal_update()
    inward = [f for f in outer if f.normal.dot(radial(f.calc_center_median())) <= 0]
    R['outer_inward'] = len(inward); R['outer_inward_at'] = [tuple(round(c, 3) for c in f.calc_center_median()) for f in inward[:10]]

    # ---------------------------------------------------------------- inner shell, rims, inner caps
    # The hood is only 1-5 cm tall at its two ends (front knife edge, aft tip): there the part stays solid and the inner shell is
    # capped near the first / last ring whose centre-line height reaches H_IN (today's Solidify crosses itself there).  Inner offset
    # 20 mm along the vertex normal (as the fuselage shells), clamped to 45 % of the local thickness (ray cast) where the part is thin.
    # Left as today: the inner faces cross at the sharp wall-foot corner (buried 4 cm under the fuselage skin / in the wing).
    H_IN = 0.050
    hc = [float(ring(y)[0, 2]-ring(y)[NU, 2]) for y in YL]
    i_s = next(i for i in range(NRG) if hc[i] >= H_IN); i_e = max(i for i in range(NRG) if hc[i] >= H_IN)
    OB = BVHTree.FromBMesh(bm)
    cand = [f for f in outer if f[tagl] != 96 and all(YL[i_s]-1e-7 <= PRM[v][0] <= YL[i_e]+1e-7 for v in f.verts)]
    IP = {}; CL = set()
    for v in set(v for f in cand for v in f.verts):
        nrm = v.normal.copy()                           # outer faces are consistently oriented (outward): no per-vertex flip
        if nrm.length < 1e-9: nrm = radial(v.co).normalized()
        e = nrm
        if v in AX:
            a, w = AX[v]; e = ((1-w)*nrm+w*a).normalized()
        d = TH/max(e.dot(nrm), 0.35)
        org = v.co-e*0.0005; tot = 0.0005; hit = (None,)
        for _ in range(4):                              # skip grazing hits on the vertex's own neighbourhood
            hit = OB.ray_cast(org, -e, 1.0)
            if hit[0] is None or hit[3]+tot > 0.004: break
            tot += hit[3]+0.0005; org = hit[0]-e*0.0005
        if hit[0] is not None:
            dd = hit[3]+tot
            if 0.45*dd < d: d = 0.45*dd; CL.add(v)
        IP[v] = v.co-e*d
    # the inner caps go on end rings where the filled inner ring stays clear of the outer skin: near the thin, wide aft end the
    # offset ring folds over itself at the wall corner, and a cap there would cross the outer skin (tried with the same fill)
    def cap_ok(i):
        try: P = [IP[gv(i, j)] for j in range(2*NC)]
        except KeyError: return None
        tb = bmesh.new(); f = tb.faces.new([tb.verts.new(p) for p in P])
        bmesh.ops.triangulate(tb, faces=[f], quad_method='BEAUTY', ngon_method='BEAUTY')
        T = BVHTree.FromBMesh(tb); tb.free()
        return len(T.overlap(OB)) == 0
    i_s0, i_e0 = i_s, i_e
    for step in (1, -1):
        while True:
            i = i_s if step == 1 else i_e
            ok = cap_ok(i)
            if ok is None: raise RuntimeError('no clean inner cap ring found (%s end)' % ('front' if step == 1 else 'aft'))
            if ok: break
            if step == 1: i_s += 1
            else: i_e -= 1
    R['cap_rings_moved'] = [i_s-i_s0, i_e-i_e0]
    for op in OPS:
        if not (i_s < op['blk'][0] and op['blk'][1] < i_e): raise RuntimeError(op['label']+': opening outside the hollow part')
    ys_, ye_ = YL[i_s], YL[i_e]
    inf = [f for f in cand if all(ys_-1e-7 <= PRM[v][0] <= ye_+1e-7 for v in f.verts)]
    over = set(v for f in inf for v in f.verts)
    IV = {v: bm.verts.new(IP[v]) for v in over}; nclamp = len(CL & over)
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
    # inner caps: the end rings are thin crescents (crown arched, buried bottom arched up by the fuselage) whose centroid lies
    # outside them, so a fan to the centroid pokes through the outer bottom.  Filled instead as one polygon (ear-clipping
    # triangulation inside the outline, beauty-rotated), triangles paired into quads where they make good ones.
    caps = []
    for ic, tgc in ((i_s, 94), (i_e, 95)):
        ir = [IV[gv(ic, j)] for j in range(2*NC)]
        g = bm.faces.new(ir); g[part] = 1; g[tagl] = tgc
        tri = bmesh.ops.triangulate(bm, faces=[g], quad_method='BEAUTY', ngon_method='BEAUTY')['faces']
        bmesh.ops.join_triangles(bm, faces=tri, cmp_seam=False, cmp_sharp=False, cmp_uvs=False, cmp_vcols=False, cmp_materials=False,
                                 angle_face_threshold=math.radians(40), angle_shape_threshold=math.radians(70))
        cf = [f for f in bm.faces if f[tagl] == tgc and f[part] == 1]; caps += cf
        R.setdefault('cap_faces', []).append({str(k): v for k, v in __import__('collections').Counter(len(f.verts) for f in cf).items()})
        sharp += [(ir[m], ir[(m+1) % (2*NC)]) for m in range(2*NC)]
    R['hollow'] = [round(ys_, 3), round(ye_, 3)]
    allf = list(bm.faces); bmesh.ops.recalc_face_normals(bm, faces=allf)
    if sum(1 for f in outer if f.normal.dot(radial(f.calc_center_median())) > 0) < len(outer)//2:
        for f in bm.faces: f.normal_flip()
    for a, b in sharp:
        e = bm.edges.get((a, b))
        if e: e.smooth = False
    for f in bm.faces: f.smooth = True
    # the loft's creases (shoulder / wall corner, 55-65 deg between today's faces) are smooth-shaded like today's FUS_Dorsal, which has
    # no sharp edges (go-live preview 2026-10-16: marking > 35 deg creases sharp made the corner line come and go along the hood, as
    # the angle between the quads hovers round 35 deg).  CREASE_SHARP=<deg> restores the old behaviour.
    if globals().get('CREASE_SHARP'):
        for e in bm.edges:
            if e.is_manifold and e.smooth and len(e.link_faces) == 2 and all(f[part] == 0 for f in e.link_faces):
                if e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0) > math.radians(globals()['CREASE_SHARP']): e.smooth = False

    # ---------------------------------------------------------------- checks
    from collections import Counter
    nm = sum(1 for e in bm.edges if not e.is_manifold); bnd = sum(1 for e in bm.edges if e.is_boundary)
    types = Counter(len(f.verts) for f in bm.faces)
    VB = [Vector(p) for p in RB.reshape(-1, 3)]+[Vector((-p[0], p[1], p[2])) for p in RB.reshape(-1, 3)]+[POLE]; FB = []; off = NRB*LP
    for k in range(NRB-1):
        for j in range(LP-1):
            a = k*LP+j; FB.append((a, a+1, a+LP+1, a+LP)); FB.append((off+a, off+a+LP, off+a+LP+1, off+a+1))
    for j in range(LP-1):
        a = (NRB-1)*LP+j; FB.append((a, a+1, len(VB)-1)); FB.append((off+a, len(VB)-1, off+a+1))
    TB = BVHTree.FromPolygons(VB, FB)
    def dev(p): h = TB.find_nearest(p); return h[3] if h[0] is not None else 9.0
    ov_set = set(v for f in outer for v in f.verts)
    dv = [dev(v.co) for v in ov_set]; dfc = [dev(f.calc_center_median()) for f in outer]
    th = [(v.co-IV[v].co).length for v in over if v not in AX]
    from mathutils.kdtree import KDTree
    ovl = list(ov_set); kd = KDTree(len(ovl))
    for k, v in enumerate(ovl): kd.insert(v.co, k)
    kd.balance(); asym = max(kd.find(Vector((-v.co.x, v.co.y, v.co.z)))[2] for v in ovl)
    def ftree(fs):
        ix = {}; F = [tuple(ix.setdefault(v, len(ix)) for v in f.verts) for f in fs]; P = [None]*len(ix)
        for v, k in ix.items(): P[k] = v.co.copy()
        return BVHTree.FromPolygons(P, F)
    infa = [f for f in bm.faces if f[part] == 1]
    oi = ftree(outer).overlap(ftree(infa)); ti = ftree(infa); si = ti.overlap(ti)
    def where(pairs, fs):
        c = Counter((round(fs[b].calc_center_median().y, 1), fs[b][tagl]) for a, b in pairs); return [[k[0], k[1], n] for k, n in c.most_common(8)]
    R.update(out_in=len(oi), out_in_at=where(oi, infa), inner_self=len(si), inner_self_at=where(si, infa),
             inner_self_z=[round(min(infa[b].calc_center_median().z for a, b in si), 3), round(max(infa[b].calc_center_median().z for a, b in si), 3)] if si else None)
    me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
    for m_ in SO.data.materials: me.materials.append(m_)
    C_Q = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(C_Q)
    ob = bpy.data.objects.new(NAME, me); C_Q.objects.link(ob)
    ob['tag'] = TAG
    ob['detail'] = ("Top fairing (FUS_Dorsal) STA %.2f-%.2f as a clean quad shell (exterior pass step 4c): sampled from its own loft, %d rings x %d "
                    "cells per side, ECS inlets L/R + roof hatch (top and buried bottom) as quad frames on the cutter outlines, 20 mm skin "
                    "(inner offset clamped in thin parts) - review only" % (YL[0], POLE.y, NRG, NC))
    mo = me.copy(); mo.name = NAME+"_Outer"; bo = bmesh.new(); bo.from_mesh(mo); pl2 = bo.faces.layers.int.get('fq_part')
    bmesh.ops.delete(bo, geom=[f for f in bo.faces if f[pl2] != 0], context='FACES'); bo.to_mesh(mo); bo.free()
    oo = bpy.data.objects.new(NAME+"_Outer", mo); C_Q.objects.link(oo)
    dg = bpy.context.evaluated_depsgraph_get(); oe = SO.evaluated_get(dg); m2 = oe.to_mesh()
    bc = bmesh.new(); bc.from_mesh(m2); oe.to_mesh_clear(); bc.transform(SO.matrix_world)
    bmesh.ops.delete(bc, geom=[f for f in bc.faces if dev(f.calc_center_median()) > 0.003 or f.normal.dot(radial(f.calc_center_median())) <= 0], context='FACES')
    cnt = Counter(min(len(f.verts), 9) for f in bc.faces); mx = max((len(f.verts) for f in bc.faces), default=0)
    m3 = bpy.data.meshes.new("DORQ_Cur"); bc.to_mesh(m3); bc.free()
    for m_ in SO.data.materials: m3.materials.append(m_)
    oc = bpy.data.objects.new("DORQ_Cur", m3); C_Q.objects.link(oc)
    mw = bpy.data.materials.get('M_TrialWire') or bpy.data.materials.new('M_TrialWire'); mw.diffuse_color = (0.02, 0.02, 0.025, 1)
    for src, nm_ in ((oo, NAME+"_Wire"), (oc, "DORQ_Cur_Wire")):
        w = bpy.data.objects.new(nm_, src.data.copy()); C_Q.objects.link(w)
        w.data.materials.clear(); w.data.materials.append(mw)
        wm = w.modifiers.new("W", 'WIREFRAME'); wm.thickness = 0.0025; wm.use_replace = True; wm.offset = 1.0
    if not globals().get('KEEP_VISIBLE'):
        C_Q.hide_render = True
        lc = bpy.context.view_layer.layer_collection.children.get(COLL)
        if lc: lc.hide_viewport = True
    bpy.context.view_layer.update()
    R.update(rings=NRG, cells_half=NC, verts=len(me.vertices), faces=len(me.polygons), types=dict(types), non_manifold=nm, boundary=bnd,
             outer_faces=len(outer), dev_vert_mm=[round(float(np.mean(dv))*1000, 2), round(float(np.max(dv))*1000, 2)],
             dev_face_mm=[round(float(np.mean(dfc))*1000, 2), round(float(np.percentile(dfc, 99))*1000, 2), round(float(np.max(dfc))*1000, 2)],
             skin_mm=[round(min(th)*1000, 2), round(max(th)*1000, 2)], inner_clamped=nclamp, asym_mm=round(asym*1000, 3),
             cur_faces=sum(cnt.values()), cur_types={str(k): v for k, v in cnt.items()}, cur_max_ngon=mx,
             blocks={op['label']: dict(rings=[op['blk'][0], op['blk'][1]], cols=[op['blk'][2], op['blk'][3]], cells=op['cells_removed'], loop=op['loop'],
                                       coarse=op['coarse'], fl=op['frame_loops'], fw_mm=op['frame_w_mm'], folded=op['folded'], fit_mm=op['outline_fit_mm'], map=op['map'],
                                       min_cell_mm2=op['min_cell_mm2'], fold_where=op['fold_where'], y=[round(op['yb'][0], 3), round(op['yb'][1], 3)], u=[round(v, 3) for v in op['ub']],
                                       mu_mm=round(op['mu']*1000, 1)) for op in OPS},
             t=round(time.time()-T0, 1))
    return R


def install(src, dst, prefix, status):
    # the author 2026-10-16 ("Plan the go-live next"): the shell goes into EXT_Fuselage as FUS_DorsalQuad, PARKED like FUS_Barrel / FUS_Aft (hidden,
    # so the exporter skips it); FUS_Dorsal untouched (it stays the source loft for this builder).  Go-live is one later step for the whole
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
            result = install('DORQ_Dorsal', 'FUS_DorsalQuad', 'DORQ_', "approved by the author 2026-10-16 ('Keep it at this density. Looks great' / 'Plan the go-live next'); parked (hidden) like FUS_Barrel / FUS_Aft until the whole quad fuselage goes live (FUS_Dorsal off)")
    except Exception as ex:
        import traceback; R['error'] = traceback.format_exc()[-1500:]; result = R
DORQ = result
