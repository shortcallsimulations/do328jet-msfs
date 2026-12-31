# DO328JET - EXTERIOR PASS step 1 (2026-10-12): fuselage barrel STA 4.90-16.43 rebuilt as a clean quad shell.
# Plan doc "Exterior skins: audit and rebuild plan" + trial tools/ext/trial_fusquad.py (review/ext_quad_trial.jpg) -> the author: "Yes please"
# (start with the passenger section).  NOT in the pipeline yet: builds into the side collection QUAD_Fuselage (hidden, render-only);
# nothing existing is changed.  Swapped in only after the author's sign-off of the whole fuselage.
#
# Same shape: every vertex is sampled from FUS_Body's base ring grid (537 rings x 81 points per half, LH = +X), so the fits to the
# drawings carry over (vertices on today's surface, faces within ~1 mm).  Structured grid: rings (STA lines) x girth columns at equal
# arc-length fractions (sigma 0 crown -> 1 keel, RH mirrored = symmetric topology).  Grid lines are placed (interval stabbing) so every
# opening gets a block of cells round it with a 15-65 mm margin; the block is replaced by a quad frame: block outline -> mid loop -> the
# cutter's own outline (points spread along the outline in proportion to the block edge, arcs weighted x2.5 so corners stay round).
# Skin 20 mm built explicitly (outer + inner + rims; no Solidify, no booleans):
#   * doors / windows / exits (x-prism cutters): the reveal runs along X exactly like today's boolean walls (door plugs, frames and glass
#     were fitted to those); inner frame vertices blend from the surface normal (block edge) to X (outline) so nothing folds.
#   * MLG bay (y-prism bay + z-prism tyre cutters, union): outline traced (marching squares, 2 mm) in (STA, girth) space, frame mapped
#     radially from its centroid with the sharp corners snapped (the corner mapping folded at the notches); reveal along the
#     normal; rims M_BayPrimer like today's cut walls.
#   * CUT_FairingInterior (in CUT_Body by accident) is not applied: it was meant for FUS_BellyFairing only and shaved the inner 5 mm off
#     the skin from STA 7.3 to 15 (the 172-sided n-gon at STA 15).
# Barrel ends get closing rims for now (dropped when the nose / aft pieces are stitched on; the ends are on today's rings 4.90 / 16.43).
# v2.3 (2026-10-14, nose): staircase block edges Taubin-smoothed + the grid round them relaxed BEFORE the frames are built (no more
# sawtooth frames round the windshield / side window / hatches); RH windshield + side window block = exact mirror of the LH one (edge and
# frame), so the two sides are identical; frame vertices relaxed once more in the skin's parameter space (outlines, crown, radome joint and
# barrel ring fixed).  Window outlines still the cutters' own (fit <= 0.5 mm).  Review: review/ext_nose_v23_*.jpg.
# Objects: FUSQ_Barrel (shell), FUSQ_Cur (today's outer skin in the same range, comparison), FUSQ_OldEnds (today's skin outside the
# range, for in-context renders), wire twins *_Wire.  exec() with optional REMOVE=True, KEEP_VISIBLE=True.
import bpy, bmesh, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T0 = time.time(); TAG = "fusquad_v2.3"
COLL = "QUAD_Fuselage"; NAME = "FUSQ_Barrel"
Y0, Y1 = 4.900, 16.430                       # today's rings (exact) - the barrel ends
TH = 0.020                                   # skin (FUS_Body Solidify 'Skin')
THIN = list(globals().get('THIN', []))      # 2026-10-18 (NS4c, the author option A): local thinner skin wall, list of zones
# {'y': (y0, y1), 'ry': ramp m, 'th': (deg0, deg1), 'rth': ramp deg, 'zc': [[y, zc], ...] polar centre table, 't': wall m}; |x| used
def th_at(p):
    t = TH
    for z_ in THIN:
        import math as _m
        y0, y1 = z_['y']; ry = z_['ry']; a0, a1 = z_['th']; ra = z_['rth']
        wy = min(max(min(p.y-(y0-ry), (y1+ry)-p.y)/ry, 0.0), 1.0)
        if wy <= 0: continue
        zs = z_['zc']; zc = zs[0][1]
        for (ya, za), (yb, zb) in zip(zs, zs[1:]):
            if ya <= p.y <= yb: zc = za+(zb-za)*(p.y-ya)/(yb-ya); break
        else: zc = zs[0][1] if p.y < zs[0][0] else zs[-1][1]
        th = _m.degrees(_m.atan2(abs(p.x), p.z-zc))
        wt = min(max(min(th-(a0-ra), (a1+ra)-th)/ra, 0.0), 1.0)
        w = wy*wt; w = w*w*(3-2*w)
        t = min(t, TH-(TH-z_['t'])*w)
    return t
STEP_S = 0.070                               # girth cell, arc length
STEP_Y, STEP_Y_AFT, Y_AFT = 0.120, 0.080, 13.50
STEP_WIN, STEP_DOOR = 0.040, 0.060           # inside opening blocks (y and girth)
M_MIN, M_PREF, M_MAX = 0.022, 0.032, 0.090   # frame margin outline -> block edge
D_MERGE = 0.025                              # grid lines closer than this are merged when their margins allow
W_ARC = 2.5                                  # outline weighting on arcs (segments < 6 cm)
FRAME_STEP = 0.075                           # max width of one frame loop (block edge -> outline)
RELAX = 80                                   # Laplace sweeps on the inner frame loops
NOSE = globals().get('NOSE', True)           # step 2: nose STA (radome joint) -> Y0 in the same mesh
STEP_NOSE = 0.050                            # max ring step in the nose
N_TOL = 0.0003                               # nose rows: max chord deviation along the girth lines
B_TOL = 0.00015                              # post bridge rows: max chord deviation of its two sides (keeps the window corners round)
N_MARGIN = globals().get('N_MARGIN', 0.035)                             # nose staircase blocks: cells within this of an outline
N_FRAME_STEP = globals().get('N_FRAME_STEP', 0.028)                         # nose frames: max loop width (>= 3 loops; NLG bay 0.055)
N_POSTEND = 0.045                            # no arc weight within this of the post ends (bridge jumps)
N_SMOOTH = 40                               # nose frames: Laplace sweeps on the fine rings (convexity kept)
N_WARC, N_RARC = 2.5, 0.030                 # nose outlines: arc weight 2.5 where the radius is <= 30 mm (half at 60 mm)
CROWN_LINES = [0.004, 0.008, 0.012, 0.018, 0.024, 0.031]   # extra girth lines at the crown: the windshield centre post is a raised
                                             # ridge (r ~30 mm) with a concave fillet into the panels (screws sit on it)
N_FILL = 0.060                               # fill concave staircase corners closer than this to an outline (thin frames fold there)
BAND = globals().get('BAND', 3)              # v2.3: grid cells round each nose block smoothed with the frames (staircase -> smooth loops)
BAND_IT = globals().get('BAND_IT', 120)      # v2.3: Laplace sweeps of that band (fold-checked in the surface parameter space)
LOOP_IT = globals().get('LOOP_IT', 60)       # v2.3: Taubin sweeps on each staircase block edge before the frames are built
R = {'warn': []}

def kill_coll(name):
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.objects):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        bpy.data.collections.remove(c)

def in_poly(pt, poly):
    x, y = pt; c = False; n = len(poly)
    for k in range(n):
        (x1, y1), (x2, y2) = poly[k], poly[(k+1) % n]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
    return c

def poly_area(P):
    return 0.5*sum(P[k][0]*P[(k+1) % len(P)][1]-P[(k+1) % len(P)][0]*P[k][1] for k in range(len(P)))

def main():
    FB = bpy.data.objects['FUS_Body']; M = FB.matrix_world
    NR = (len(FB.data.vertices)-2)//81
    co = np.array([(M @ v.co)[:] for v in FB.data.vertices[:NR*81]]).reshape(NR, 81, 3)
    RY = co[:, 0, 1]; IDX = np.arange(81, dtype=float)
    kk = [k for k in range(NR) if Y0-0.2 <= RY[k] <= Y1+0.2]
    bad = [round(float(RY[k]), 3) for k in kk if np.any(np.diff(co[k][:, 2]) > 1e-7)]
    if bad: R['warn'].append('z not monotonic crown->keel on rings %s' % bad[:5])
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
    def halfL(y): return rinfo(y)[2]
    LT = halfL(9.0)

    # ---------------------------------------------------------------- openings
    def prism(o):
        Mw = o.matrix_world; V = [Mw @ v.co for v in o.data.vertices]
        for ax in range(3):
            vals = sorted(set(round(p[ax], 5) for p in V))
            if len(vals) == 2: break
        else: raise RuntimeError('not a prism: '+o.name)
        oth = [a for a in range(3) if a != ax]; lo, hi = vals
        if ax == 0 and sum(p.x for p in V) < 0: end = lo          # x-prism: the outer end
        else: end = hi
        f = next(p for p in o.data.polygons if len(p.vertices) > 4 and abs((Mw @ o.data.vertices[p.vertices[0]].co)[ax]-end) < 1e-4)
        poly = [((Mw @ o.data.vertices[i].co)[oth[0]], (Mw @ o.data.vertices[i].co)[oth[1]]) for i in f.vertices]
        return dict(ax=ax, lo=lo, hi=hi, oth=oth, poly=poly, name=o.name)
    def inside_prism(pr, p):
        if not (pr['lo']-1e-9 <= p[pr['ax']] <= pr['hi']+1e-9): return False
        return in_poly((p[pr['oth'][0]], p[pr['oth'][1]]), pr['poly'])
    def densify(poly, step=0.004):
        D = []; W = []
        for k in range(len(poly)):
            a = poly[k]; b = poly[(k+1) % len(poly)]; Ls = math.dist(a, b); m = max(1, int(math.ceil(Ls/step)))
            for i in range(m):
                t = i/m; D.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)); W.append(W_ARC if Ls < 0.06 else 1.0)
        return D, W
    OPS = []
    for o in bpy.data.collections['CUT_Body'].all_objects:
        n = o.name
        if o.type != 'MESH' or not n.startswith(('CUT_Win_', 'CUT_DOOR_', 'CUT_HATCH_TypeIII')): continue
        pr = prism(o)
        if pr['ax'] != 0: R['warn'].append(n+' not an x-prism'); continue
        ys = [a for a, b in pr['poly']]
        if max(ys) < Y0 or min(ys) > Y1: continue
        if min(ys) < Y0+0.1 or max(ys) > Y1-0.1: R['warn'].append(n+' crosses the barrel end - skipped'); continue
        side = 1 if pr['lo'] > 0 else -1
        D, W = densify(pr['poly'])
        OPS.append(dict(name=n, kind='x', side=side, pts=[(y, sig_z(y, z)) for y, z in D], w=W,
                        step=STEP_WIN if n.startswith('CUT_Win_') else STEP_DOOR))
    # MLG bay: union of the bay (y-prism) and tyre (z-prism) cutters per side, traced with marching squares on a 2 mm grid in
    # (y, s = sigma*L) - keeps the notches where the tyre recess meets the bay (v1 traced rays from the centre: notches smeared)
    def in_poly_v(px, py, poly):
        c = np.zeros(px.shape, bool); n = len(poly)
        for k in range(n):
            x1, y1 = poly[k]; x2, y2 = poly[(k+1) % n]
            if y1 == y2: continue
            c ^= ((y1 > py) != (y2 > py)) & (px < (x2-x1)*(py-y1)/(y2-y1)+x1)
        return c
    def inside_prism_v(pr, P3):
        a_ = P3[:, pr['ax']]
        return (a_ >= pr['lo']-1e-9) & (a_ <= pr['hi']+1e-9) & in_poly_v(P3[:, pr['oth'][0]], P3[:, pr['oth'][1]], pr['poly'])
    MS = {1: [('L', 'B')], 2: [('B', 'R')], 3: [('L', 'R')], 4: [('R', 'T')], 5: [('L', 'B'), ('R', 'T')], 6: [('B', 'T')], 7: [('L', 'T')],
          8: [('T', 'L')], 9: [('B', 'T')], 10: [('B', 'R'), ('T', 'L')], 11: [('R', 'T')], 12: [('L', 'R')], 13: [('B', 'R')], 14: [('L', 'B')]}
    mc = bpy.data.collections.get('CUT_MLGBay')
    for S, side in (('L', 1), ('R', -1)):
        prs = [prism(o) for o in mc.all_objects if o.type == 'MESH' and o.name.endswith('_'+S)] if mc else []
        if not prs: continue
        Yb = []
        for pr in prs:
            if pr['ax'] == 1: Yb += [pr['lo'], pr['hi']]
            else: Yb += [b_ for a_, b_ in pr['poly']] if pr['oth'] == [0, 1] else [a_ for a_, b_ in pr['poly']]
        H_ = 0.002; ya, yb = min(Yb)-0.012, max(Yb)+0.012
        ys_ = np.arange(ya, yb+H_, H_); ss_ = np.arange(0.30, 1.0, H_/LT)
        G = np.zeros((len(ys_), len(ss_)), bool)
        for a_, y in enumerate(ys_):
            r, sn, L = rinfo(float(y)); u = np.interp(ss_, sn, IDX); j = np.minimum(u.astype(int), 79); t = (u-j)[:, None]
            q = r[j]*(1-t)+r[j+1]*t; P3 = np.stack([side*q[:, 0], np.full(len(u), float(y)), q[:, 2]], 1)
            ins = np.zeros(len(u), bool)
            for pr in prs: ins |= inside_prism_v(pr, P3)
            G[a_] = ins
        if not G.any(): R['warn'].append('MLG %s: no skin inside the cutters' % S); continue
        if G[0].any() or G[-1].any() or G[:, 0].any() or G[:, -1].any(): R['warn'].append('MLG %s: region touches the scan border' % S)
        E = {'B': lambda a_, b_: ('h', a_, b_), 'T': lambda a_, b_: ('h', a_, b_+1), 'L': lambda a_, b_: ('v', a_, b_), 'R': lambda a_, b_: ('v', a_+1, b_)}
        code = G[:-1, :-1]*1+G[1:, :-1]*2+G[1:, 1:]*4+G[:-1, 1:]*8
        adj = {}
        for a_, b_ in zip(*np.nonzero((code > 0) & (code < 15))):
            for e1, e2 in MS[int(code[a_, b_])]:
                k1, k2 = E[e1](a_, b_), E[e2](a_, b_); adj.setdefault(k1, []).append(k2); adj.setdefault(k2, []).append(k1)
        seen = set(); best = []
        for k0 in adj:
            if k0 in seen: continue
            loop = [k0]; seen.add(k0); prev, cur = None, k0
            while True:
                nx = [k for k in adj[cur] if k != prev]
                if not nx or nx[0] == k0: break
                prev, cur = cur, nx[0]
                if cur in seen: break
                loop.append(cur); seen.add(cur)
            if len(loop) > len(best): best = loop
        def kpos(k):
            if k[0] == 'h': return (float(ys_[0]+(k[1]+0.5)*H_), float(ss_[0]+k[2]*H_/LT))
            return (float(ys_[0]+k[1]*H_), float(ss_[0]+(k[2]+0.5)*H_/LT))
        pts = [kpos(k) for k in best]
        # simplify (Douglas-Peucker in metric (y, s)), then densify with arc weights
        def dp(P, tol):
            if len(P) < 3: return P
            a = np.array([P[0][0], P[0][1]*LT]); b = np.array([P[-1][0], P[-1][1]*LT]); ab = b-a; L2 = float(ab @ ab)
            best, bi = -1, 0
            for i in range(1, len(P)-1):
                p = np.array([P[i][0], P[i][1]*LT]); t = 0 if L2 < 1e-12 else max(0, min(1, float((p-a) @ ab)/L2))
                d = float(np.linalg.norm(p-(a+t*ab)))
                if d > best: best, bi = d, i
            if best <= tol: return [P[0], P[-1]]
            return dp(P[:bi+1], tol)[:-1]+dp(P[bi:], tol)
        h = len(pts)//2; simp = dp(pts[:h+1], 0.0009)[:-1]+dp(pts[h:]+[pts[0]], 0.0009)[:-1]
        met = [(y, s*LT) for y, s in simp]; Dm, W = densify(met)
        sharp = []
        for k in range(len(met)):
            a_ = np.subtract(met[k], met[k-1]); b_ = np.subtract(met[(k+1) % len(met)], met[k])
            if abs(math.degrees(math.atan2(a_[0]*b_[1]-a_[1]*b_[0], float(a_ @ b_)))) > 40: sharp.append((met[k][0], met[k][1]/LT))
        OPS.append(dict(name='MLG_'+S, kind='mlg', side=side, pts=[(y, s/LT) for y, s in Dm], w=W, step=STEP_DOOR, n_raw=len(simp), sharp=sharp))
    R['openings'] = [o['name'] for o in OPS]

    # ---------------------------------------------------------------- grid lines (interval stabbing + fill)
    def stab(iv, fixed, dmerge):
        iv = sorted(iv, key=lambda t: t[1]); cl = []; i = 0
        while i < len(iv):
            p = iv[i][1]; c = [iv[i]]; j = i+1
            while j < len(iv) and iv[j][0] <= p: c.append(iv[j]); j += 1
            cl.append(c); i = j
        def pick(c):
            lo = max(t[0] for t in c); hi = min(t[1] for t in c); pr = sum(t[2] for t in c)/len(c); return lo, hi, min(max(pr, lo), hi)
        P = [pick(c) for c in cl]
        merged = True
        while merged:                                                  # merge neighbours closer than D_MERGE when their windows overlap
            merged = False; P.sort(key=lambda t: t[2])
            for k in range(len(P)-1):
                if P[k+1][2]-P[k][2] < dmerge:
                    lo = max(P[k][0], P[k+1][0]); hi = min(P[k][1], P[k+1][1])
                    if lo <= hi:
                        P[k] = (lo, hi, min(max(0.5*(P[k][2]+P[k+1][2]), lo), hi)); del P[k+1]; merged = True; break
        out = sorted(set([p[2] for p in P]))
        for f in fixed:
            near = [p for p in P if abs(p[2]-f) < dmerge and p[0] <= f <= p[1]]
            out = [x for x in out if not any(abs(x-q[2]) < 1e-12 for q in near)]
            out.append(f)
        out = sorted(out)
        def stabbed_by(x): return [t for t in iv if t[0]-1e-12 <= x <= t[1]+1e-12]
        changed = True
        while changed:                                                 # drop a line of a too-thin pair if the others still stab everything
            changed = False
            for a, b in zip(out[:-1], out[1:]):
                if b-a >= dmerge: continue
                for x in (b, a):
                    if x in fixed: continue
                    rest = [y for y in out if y != x]
                    if all(any(t[0]-1e-12 <= y <= t[1]+1e-12 for y in rest) for t in stabbed_by(x)):
                        out = rest; changed = True; break
                if changed: break
        thin = [round(float(b-a)*D_MERGE/dmerge*1000, 1) for a, b in zip(out[:-1], out[1:]) if b-a < dmerge*0.999]   # mm
        return out, thin
    ivy = []; ivs = []
    for op in OPS:
        ys = [p[0] for p in op['pts']]; ss = [p[1] for p in op['pts']]
        op['ylo'], op['yhi'], op['slo'], op['shi'] = min(ys), max(ys), min(ss), max(ss)
        Lc = halfL(0.5*(op['ylo']+op['yhi']))
        ivy += [(op['ylo']-M_MAX, op['ylo']-M_MIN, op['ylo']-M_PREF), (op['yhi']+M_MIN, op['yhi']+M_MAX, op['yhi']+M_PREF)]
        ivs += [(op['slo']-M_MAX/Lc, op['slo']-M_MIN/Lc, op['slo']-M_PREF/Lc), (op['shi']+M_MIN/Lc, op['shi']+M_MAX/Lc, op['shi']+M_PREF/Lc)]
    YC, thin_y = stab(ivy, [Y0, Y1], D_MERGE); SC, thin_s = stab(ivs, [0.0, 1.0]+(CROWN_LINES if NOSE else []), D_MERGE/LT)
    if thin_y or thin_s: R['warn'].append('thin rows %s / columns %s' % (thin_y, thin_s))
    R['sigma_lines_mm'] = [round(v*LT*1000) for v in SC]
    for op in OPS:                                                     # block = nearest constraint lines outside outline + M_MIN
        Lc = halfL(0.5*(op['ylo']+op['yhi']))
        op['by'] = (max(v for v in YC if v <= op['ylo']-M_MIN+1e-9), min(v for v in YC if v >= op['yhi']+M_MIN-1e-9))
        op['bs'] = (max(v for v in SC if v <= op['slo']-M_MIN/Lc+1e-9), min(v for v in SC if v >= op['shi']+M_MIN/Lc-1e-9))
    def fill(lines, step_at):
        out = [lines[0]]
        for a, b in zip(lines[:-1], lines[1:]):
            st = step_at(0.5*(a+b)); n = max(1, int(math.ceil((b-a)/st-1e-9)))
            out += [a+(b-a)*k/n for k in range(1, n+1)]
        return out
    def ystep(y):
        st = [op['step'] for op in OPS if op['by'][0] <= y <= op['by'][1]]
        return min(st) if st else (STEP_Y_AFT if y > Y_AFT else STEP_Y)
    def sstep(s):
        st = [op['step'] for op in OPS if op['bs'][0] <= s <= op['bs'][1]]
        return (min(st) if st else STEP_S)/LT
    YL = fill(YC, ystep); SL = fill(SC, sstep)
    if NOSE:
        rad = bpy.data.objects['CUTN_Radome']; YN0 = round(max((rad.matrix_world @ v.co).y for v in rad.data.vertices), 4)
        # rows placed by curvature (v2.2): greedy from the radome joint, each row as far as the chord of every girth line stays within
        # N_TOL of the surface and at most STEP_NOSE (uniform 50 mm rows left 2.2 mm at the windshield front and 1.1 mm at the roof)
        SIGc = np.r_[[0.0]+CROWN_LINES, np.linspace(0.04, 1.0, 40)]
        def line_pts(y):
            r, sn, L = rinfo(y); u = np.interp(SIGc, sn, IDX); j = np.minimum(u.astype(int), 79); t = (u-j)[:, None]
            return r[j]*(1-t)+r[j+1]*t
        YF = np.arange(YN0, Y0+1e-9, 0.0025); YF[-1] = Y0; PF = np.array([line_pts(float(y)) for y in YF]); nF = len(YF)-1
        def ldev(ia, ib):
            A = PF[ia]; d = PF[ib]-A; L2 = (d*d).sum(1)[None, :, None]; P = PF[ia+1:ib]
            if not len(P): return 0.0
            t = ((P-A[None])*d[None]).sum(2)[:, :, None]/L2; return float(np.linalg.norm(P-(A[None]+d[None]*t), axis=2).max())
        br = [0]
        while br[-1] < nF:
            a = br[-1]; b = a+1
            while b+1 <= nF and YF[b+1]-YF[a] <= STEP_NOSE+1e-9 and ldev(a, b+1) <= N_TOL: b += 1
            br.append(b)
        if len(br) > 2 and YF[br[-1]]-YF[br[-2]] < 0.02: br[-2] = (br[-3]+nF)//2
        YNL = [float(YF[k]) for k in br[:-1]]; nn = len(YNL); YL = YNL+YL
        R['nose_rows'] = dict(n=nn, min_mm=round(min(np.diff(YNL+[Y0]))*1000, 1), dev_mm=round(max(ldev(a, b) for a, b in zip(br[:-1], br[1:]))*1000, 2))
    else:
        YN0 = Y0; nn = 0
    R['YN0'] = YN0
    ni, ns = len(YL), len(SL); NJ = 2*(ns-1)
    def yi(v): return min(range(ni), key=lambda k: abs(YL[k]-v))
    def si(v): return min(range(ns), key=lambda k: abs(SL[k]-v))
    def col(j):                                                        # full-ring column -> (sigma index, side)
        j %= NJ; return (j, 1) if j <= ns-1 else (NJ-j, -1)
    blocks = []
    for op in OPS:
        i0, i1 = yi(op['by'][0]), yi(op['by'][1]); a, b = si(op['bs'][0]), si(op['bs'][1])
        j0, j1 = (a, b) if op['side'] > 0 else (NJ-b, NJ-a)
        blocks.append((i0, i1, j0, j1, op)); op['cells'] = (i1-i0, j1-j0)
    for x in range(len(blocks)):                                       # blocks must not touch
        for z in range(x+1, len(blocks)):
            A, B = blocks[x], blocks[z]
            if A[0] <= B[1] and B[0] <= A[1] and A[2] <= B[3] and B[2] <= A[3]:
                R['warn'].append('blocks touch: %s / %s' % (A[4]['name'], B[4]['name']))
    # ================================================================ NOSE (step 2): STA YN0 (radome joint) -> Y0, staircase blocks
    # Nose openings are diagonal (windshield, side window) or cross the crown / keel (roof hatch, NLG bay), so they do not get grid lines of
    # their own: each gets the set of cells within N_MARGIN of its outline (a staircase block), the frame runs from that staircase to the
    # outline (arc-length correspondence, sharp corners snapped, Laplace-relaxed when that stays fold-free) and the outline is refined 1:3
    # in the last frame ring so round hatches keep their shape.  Windshield + side window (post between them too narrow for two blocks) share
    # one block: the frame runs round both and the post is a bridge strip of quads.  Outlines are the cutters' own rulings (side edges)
    # intersected with the skin, so the cut lines and the reveal directions are exactly today's boolean walls.
    GL = [SL[j] if j <= ns-1 else 2.0-SL[NJ-j] for j in range(NJ)]
    def ptg(y, g):
        g %= 2.0
        return pt(y, g, 1) if g <= 1.0 else pt(y, 2.0-g, -1)
    def ring_raw(y):
        k = int(np.clip(np.searchsorted(RY, y)-1, 0, NR-2)); t = (y-RY[k])/(RY[k+1]-RY[k]); return co[k]*(1-t)+co[k+1]*t
    def inside3(p):
        if p[1] < RY[0] or p[1] > RY[-1]: return False
        r = ring_raw(p[1]); zz = r[:, 2]
        if p[2] > zz[0] or p[2] < zz[-1]: return False
        return abs(p[0]) < float(np.interp(-p[2], -zz, r[:, 0]))
    def bisect(A, B):
        lo, hi = 0.0, 1.0
        for _ in range(36):
            m = 0.5*(lo+hi)
            if inside3(A+(B-A)*m): lo = m
            else: hi = m
        return A+(B-A)*(0.5*(lo+hi))
    def sig_of(p):
        r = ring_raw(p.y); P2 = r[:, [0, 2]]; q = np.array([abs(p.x), p.z]); a = P2[:-1]; ab = P2[1:]-a
        t = np.clip(((q-a)*ab).sum(1)/np.maximum((ab*ab).sum(1), 1e-14), 0, 1); dd = np.linalg.norm(a+ab*t[:, None]-q, axis=1); k = int(np.argmin(dd))
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))]); s /= s[-1]
        return float(s[k]+(s[k+1]-s[k])*t[k])
    def ruled(o):
        Mw = o.matrix_world; V = [Mw @ v.co for v in o.data.vertices]; ins = [inside3(v) for v in V]; E = set()
        for p in o.data.polygons:
            vs = list(p.vertices)
            for k in range(len(vs)): E.add(tuple(sorted((vs[k], vs[(k+1) % len(vs)]))))
        RL = [((a, b) if ins[a] else (b, a)) for a, b in E if ins[a] != ins[b]]
        if len(RL) < 3: return None
        H = []
        for a, b in RL:
            h = bisect(V[a], V[b]); s = sig_of(h); H.append([h.y, s if h.x >= 0 else 2.0-s, V[a], V[b]])
        if max(h[1] for h in H)-min(h[1] for h in H) > 1.0:
            for h in H:
                if h[1] > 1.0: h[1] -= 2.0
        cy = sum(h[0] for h in H)/len(H); cg = sum(h[1] for h in H)/len(H); Lc = halfL(cy)
        H.sort(key=lambda h: math.atan2((h[1]-cg)*Lc, h[0]-cy))
        pts = []; dirs = []
        for k in range(len(H)):
            h0, h1 = H[k], H[(k+1) % len(H)]
            n = max(1, int(math.ceil(math.hypot(h1[0]-h0[0], (h1[1]-h0[1])*Lc)/0.004)))
            for i in range(n):
                t = i/n; A = h0[2]+(h1[2]-h0[2])*t; B = h0[3]+(h1[3]-h0[3])*t
                h = bisect(A, B); s = sig_of(h); g = s if h.x >= 0 else 2.0-s
                if g-cg > 1.0: g -= 2.0
                if cg-g > 1.0: g += 2.0
                pts.append((h.y, g)); dirs.append((B-A).normalized())
        return dict(name=o.name, pts=pts, dirs=dirs, c=(cy, cg), Lc=Lc, kind='ruled', bay=o.name.startswith('CUT_NLG'))
    NOPS = []
    if NOSE:
        for cn in ('CUT_Body', 'CUT_Nose', 'CUT_NLGBay'):
            c = bpy.data.collections.get(cn)
            if not c: continue
            for o in c.all_objects:
                if o.type != 'MESH' or o.name == 'CUTN_Radome' or o.name in [q['name'] for q in NOPS]: continue
                ys = [(o.matrix_world @ v.co).y for v in o.data.vertices]
                if max(ys) < YN0 or min(ys) > Y0: continue
                if max(ys) > Y0-0.02: R['warn'].append(o.name+' reaches the barrel - skipped'); continue
                op = ruled(o)
                if op: NOPS.append(op)
                else: R['warn'].append(o.name+': no rulings cross the skin')
    def met_of(Lm): return lambda p: (p[0], p[1]*Lm)
    def seg_dist(px, py, PM):                                          # min distance of points to a closed polyline (vectorised)
        a = PM; ab = np.roll(PM, -1, 0)-a; L2 = np.maximum((ab*ab).sum(1), 1e-14)
        X = px[:, None]-a[None, :, 0]; Yv = py[:, None]-a[None, :, 1]
        t = np.clip((X*ab[None, :, 0]+Yv*ab[None, :, 1])/L2[None, :], 0, 1)
        return np.sqrt((X-t*ab[None, :, 0])**2+(Yv-t*ab[None, :, 1])**2).min(1)
    def inpoly_v(px, py, PM):
        c = np.zeros(px.shape, bool); n = len(PM)
        for k in range(n):
            x1, y1 = PM[k]; x2, y2 = PM[(k+1) % n]
            if y1 == y2: continue
            c ^= ((y1 > py) != (y2 > py)) & (px < (x2-x1)*(py-y1)/(y2-y1)+x1)
        return c
    def g_of_j(j, ref):
        g = GL[j % NJ]
        while g-ref > 1.0: g -= 2.0
        while ref-g > 1.0: g += 2.0
        return g
    for op in NOPS:
        P = np.array(op['pts']); Lm = op['Lc']; PM = np.c_[P[:, 0], P[:, 1]*Lm]; S = set()
        ylo, yhi = P[:, 0].min()-0.1, P[:, 0].max()+0.1; glo, ghi = P[:, 1].min()-0.1/Lm, P[:, 1].max()+0.1/Lm
        for i in range(nn):
            if YL[i+1] < ylo or YL[i] > yhi: continue
            for jj in range(-NJ, 2*NJ):
                j = jj % NJ; off = 2.0*((jj-j)//NJ); ga = GL[j]+off; gb = (GL[j+1] if j+1 < NJ else 2.0)+off
                if gb < glo or ga > ghi: continue
                YY, GG = np.meshgrid(np.linspace(YL[i], YL[i+1], 5), np.linspace(ga, gb, 5)); px = YY.ravel(); py = GG.ravel()*Lm
                if inpoly_v(px, py, PM).any() or (seg_dist(px, py, PM) < N_MARGIN).any(): S.add((i, j))
        for _ in range(6):                                             # fill concave staircase corners near the outline
            add = set()
            for (i, j) in list(S):
                for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)):
                    vi, vj = i+di, (j+dj) % NJ                             # grid vertex; its 4 cells:
                    cs = [(vi-1, (vj-1) % NJ), (vi-1, vj), (vi, (vj-1) % NJ), (vi, vj)]
                    miss = [c for c in cs if c not in S]
                    if len(miss) == 1 and 0 <= miss[0][0] < nn:
                        ci, cj = miss[0]; gc = g_of_j(cj, op['c'][1])+0.5*((GL[(cj+1) % NJ] if cj+1 < NJ else 2.0)-GL[cj])
                        yc = 0.5*(YL[ci]+YL[ci+1])
                        if float(seg_dist(np.array([yc]), np.array([gc*Lm]), PM)[0]) < N_FILL: add.add(miss[0])
            if not add: break
            S |= add
        op['cellset'] = S
    def nbrs4(c): i, j = c; return [(i-1, j), (i+1, j), (i, (j-1) % NJ), (i, (j+1) % NJ)]
    def same_side(c1, c2):                                             # not across the crown / keel column
        j1, j2 = c1[1], c2[1]
        return not ({j1, j2} == {0, NJ-1} or {j1, j2} == {ns-2, ns-1})
    groups = [[op] for op in NOPS]
    merged = True
    while merged:
        merged = False
        for x in range(len(groups)):
            for z in range(x+1, len(groups)):
                A = set().union(*[o['cellset'] for o in groups[x]]); Bs = set().union(*[o['cellset'] for o in groups[z]])
                if A & Bs or any(n_ in Bs and same_side(c, n_) for c in A for n_ in nbrs4(c)):
                    groups[x] += groups[z]; del groups[z]; merged = True; break
            if merged: break
    def boundary(S):
        E = {}
        for (i, j) in S:
            c = [(i, j), (i+1, j), (i+1, (j+1) % NJ), (i, (j+1) % NJ)]; nb = [(i, (j-1) % NJ), (i+1, j), (i, (j+1) % NJ), (i-1, j)]
            for k in range(4):
                if nb[k] not in S: E.setdefault(c[k], []).append(c[(k+1) % 4])
        loops_ = []; used = set()
        for s0 in list(E):
            for t0 in E[s0]:
                if (s0, t0) in used: continue
                lp = [s0]; a, b = s0, t0; used.add((a, b))
                while b != s0:
                    lp.append(b); nx = [c for c in E[b] if (b, c) not in used]
                    if not nx: break
                    a, b = b, nx[0]; used.add((a, b))
                loops_.append(lp)
        pinch = [v for v in E if len(E[v]) > 1]
        return loops_, pinch
    NBLK = []; NCELL = {}
    for grp in groups:
        S = set().union(*[o['cellset'] for o in grp]); ref = sum(o['c'][1] for o in grp)/len(grp)
        for _ in range(12):                                            # fill holes / pinches
            lps, pinch = boundary(S)
            if len(lps) == 1 and not pinch: break
            for (i, j) in pinch:
                for c in [(i-1, (j-1) % NJ), (i-1, j), (i, (j-1) % NJ), (i, j)]:
                    if 0 <= c[0] < nn: S.add(c)
            if len(lps) > 1:
                big = max(lps, key=len); Pb = np.array([(YL[v[0]], g_of_j(v[1], ref)) for v in big])
                for lp in lps:
                    if lp is big: continue
                    for v in lp:
                        for c in [(v[0]-1, (v[1]-1) % NJ), (v[0]-1, v[1]), (v[0], (v[1]-1) % NJ), v]:
                            if 0 <= c[0] < nn: S.add(c)
        lps, pinch = boundary(S)
        if len(lps) != 1 or pinch: R['warn'].append('nose block %s: %d loops, %d pinches' % ([o['name'] for o in grp], len(lps), len(pinch)))
        blk = dict(ops=grp, cells=S, loop=max(lps, key=len), ref=ref, name='+'.join(o['name'] for o in grp))
        NBLK.append(blk)
        for c in S: NCELL[c] = blk
    R['nose'] = dict(openings=[o['name'] for o in NOPS], blocks=[b['name'] for b in NBLK], rows=nn)
    _sym = {}
    for b1 in NBLK:
        if '_L' not in b1['name']: continue
        b2 = next((b for b in NBLK if b['name'] == b1['name'].replace('_L', '_R')), None)
        if not b2: continue
        m1 = set((i, NJ-1-j) for i, j in b1['cells']); _sym[b1['name']] = [len(m1-b2['cells']), len(b2['cells']-m1), len(b1['cells'])]
        for o1 in b1['ops']:
            o2 = next((o for o in b2['ops'] if o['name'] == o1['name'].replace('_L', '_R')), None)
            if o2:
                P1 = np.array(o1['pts']); P2 = np.array(o2['pts']); _sym[o1['name']] = [len(P1), len(P2), round(float(np.abs(np.sort(P1[:, 0])-np.sort(P2[:, 0])).max())*1000, 2) if len(P1) == len(P2) else None,
                                                                                     round(float(np.abs(np.sort(P1[:, 1])-np.sort(2.0-P2[:, 1])).max()), 5) if len(P1) == len(P2) else None]
    R['nose']['sym'] = _sym
    # v2.3: a RH block that is the exact mirror of a LH block (windshield + side window) is not built on its own - its block edge is the
    # mirrored LH edge and its frame is the mirrored LH frame (built separately the two came out different: loop start / arc-length snaps)
    TWIN = {}
    for b2 in NBLK:
        if '_R' not in b2['name']: continue
        b1 = next((b for b in NBLK if b['name'] == b2['name'].replace('_R', '_L')), None)
        if b1 is None: continue
        if set((i, NJ-1-j) for i, j in b1['cells']) != b2['cells']: R['warn'].append(b2['name']+': not a mirror of '+b1['name']); continue
        b2['loop'] = [(i, (NJ-j) % NJ) for (i, j) in reversed(b1['loop'])]; b2['ref'] = 2.0-b1['ref']; TWIN[b2['name']] = b1
    NBLK.sort(key=lambda b: 1 if b['name'] in TWIN else 0)
    R['nose']['twins'] = {k: v['name'] for k, v in TWIN.items()}
    def gch(G, refg):                                                  # girth chart: signed round the crown, 0..2 round the keel
        G = np.asarray(G, float); refg = np.asarray(refg, float)
        crown = np.abs(((refg+1.0) % 2.0)-1.0) < 0.5
        return np.where(crown, ((G+1.0) % 2.0)-1.0, G % 2.0)
    def in_block(i, j): return (i, j % NJ) in NCELL or any(b[0] <= i < b[1] and b[2] <= j < b[3] for b in blocks)
    # ---------------------------------------------------------------- v2.3: smooth block edges (before any vertex exists)
    # Each staircase block edge is Taubin-smoothed in (STA, girth arc length) - no shrink - kept >= M_MIN from its outlines, then the grid
    # vertices within BAND cells outside the block are relaxed round it (cells fold-checked).  gvert() then places those grid vertices at
    # the smoothed parameters, so the frames start from a smooth loop instead of a sawtooth.
    GPAR = {}
    YT_ = np.linspace(YN0, Y0, 300) if NOSE else np.array([Y0, Y0+1]); LT_ = np.array([halfL(float(y)) for y in YT_])
    def Lof(y): return np.interp(y, YT_, LT_)
    def g_lock(g):
        gm = g % 2.0
        return gm < 0.035 or gm > 2.0-0.035 or abs(gm-1.0) < 1e-6
    def gpar(i, j, ref=None):
        if (i, j % NJ) in GPAR:
            y, g = GPAR[(i, j % NJ)]
        else:
            y, g = YL[i], GL[j % NJ]
        if ref is not None:
            while g-ref > 1.0: g -= 2.0
            while ref-g > 1.0: g += 2.0
        return float(y), float(g)
    if NOSE and NBLK and LOOP_IT > 0:
        sm_rep = {}
        for blk in NBLK:
            Bij = blk['loop']; ref = blk['ref']; nb_ = len(Bij)
            if blk['name'] in TWIN:                                    # mirrored LH edge
                for (i, j) in TWIN[blk['name']]['loop']:
                    if (i, j % NJ) in GPAR:
                        y_, g_ = GPAR[(i, j % NJ)]; GPAR[(i, (NJ-j) % NJ)] = (y_, (2.0-g_) % 2.0)
                sm_rep[blk['name']] = 'mirror'; continue
            Lm_ = sum(o['Lc'] for o in blk['ops'])/len(blk['ops'])     # constant scale (like the frames): an affine chart, mirror-safe
            P = np.array([gpar(i, j, ref) for i, j in Bij]); lock = np.array([g_lock(g) or i <= 0 or i >= nn for (i, j), (y, g) in zip(Bij, P)])
            M0 = np.c_[P[:, 0], P[:, 1]*Lm_]; M = M0.copy()
            OL = [np.c_[np.array(o['pts'])[:, 0], (lambda Pp: (Pp[:, 1]-2.0*np.round((Pp[:, 1]-ref)/2.0))*Lm_)(np.array(o['pts']))] for o in blk['ops']]
            for it in range(LOOP_IT):
                for f_ in (0.5, -0.53):
                    avg = 0.5*(np.roll(M, 1, 0)+np.roll(M, -1, 0)); D = f_*(avg-M); D[lock] = 0.0; M = M+D
            dmin = np.min([seg_dist(M[:, 0], M[:, 1], OLk) for OLk in OL], axis=0)
            for _ in range(20):                                        # keep the frame wide enough: pull too-close points back
                low = dmin < M_MIN
                if not low.any(): break
                M[low] = 0.5*(M[low]+M0[low]); dmin = np.min([seg_dist(M[:, 0], M[:, 1], OLk) for OLk in OL], axis=0)
            y_ = M[:, 0]; g_ = M[:, 1]/Lm_
            for k, (i, j) in enumerate(Bij):
                if not lock[k]: GPAR[(i, j % NJ)] = (float(y_[k]), float(g_[k] % 2.0))
            sm_rep[blk['name']] = dict(n=nb_, moved_mm=round(float(np.max(np.linalg.norm(M-M0, axis=1)))*1000, 1), dmin_mm=round(float(dmin.min())*1000, 1))
        # relax the grid round the blocks (vertices outside the blocks, within BAND cells)
        loopv = set((i, j % NJ) for blk in NBLK for (i, j) in blk['loop'])
        dist_ = {c: 0 for c in NCELL}; fr_ = list(NCELL)
        for dstep in range(1, BAND+2):
            nx_ = []
            for (i, j) in fr_:
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        c = (i+di, (j+dj) % NJ)
                        if 0 <= c[0] < nn and c not in dist_: dist_[c] = dstep; nx_.append(c)
            fr_ = nx_
        bandc = [c for c, dd in dist_.items() if 0 < dd <= BAND+1]           # grid cells round the blocks (not in a block)
        vset = set()
        for (i, j) in bandc:
            for v_ in ((i, j), (i+1, j), (i+1, (j+1) % NJ), (i, (j+1) % NJ)): vset.add(v_)
        vlist = sorted(vset); vix = {v_: k for k, v_ in enumerate(vlist)}
        Pv = np.array([gpar(i, j) for i, j in vlist]); freev = np.zeros(len(vlist), bool)
        for k, (i, j) in enumerate(vlist):
            if (i, j) in loopv or i <= 0 or i >= nn or g_lock(Pv[k, 1]): continue
            cs = [(i-1, (j-1) % NJ), (i-1, j), (i, (j-1) % NJ), (i, j)]
            if all(c in dist_ and 0 < dist_[c] <= BAND for c in cs): freev[k] = True
        CQ = np.array([[vix[(i, j)], vix[(i+1, j)], vix[(i+1, (j+1) % NJ)], vix[(i, (j+1) % NJ)]] for (i, j) in bandc], int)
        nbl = [set() for _ in vlist]
        for (i, j) in vlist:
            for c in ((i-1, j), (i+1, j), (i, (j-1) % NJ), (i, (j+1) % NJ)):
                if c in vix: nbl[vix[(i, j)]].add(vix[c])
        fi = np.nonzero(freev)[0]
        def cmin(Pp):
            Q = Pp[CQ]; g = gch(Q[:, :, 1], Q[:, :1, 1]); M_ = np.stack([Q[:, :, 0], g*Lof(Q[:, :, 0])], -1); o = []
            for a in range(4):
                u_ = M_[:, (a+1) % 4]-M_[:, a]; w_ = M_[:, (a-1) % 4]-M_[:, a]; o.append(u_[:, 0]*w_[:, 1]-u_[:, 1]*w_[:, 0])
            return np.array(o).T
        c0 = cmin(Pv); sg_ = np.sign(np.median(c0, 1)); sg_[sg_ == 0] = 1.0; pre_bad = ((c0*sg_[:, None]) < 1e-8).any(1)
        und = 0
        if len(fi):
            mx = max(len(nbl[k]) for k in fi); NBv = np.full((len(fi), mx), -1, int)
            for r, k in enumerate(fi): l_ = sorted(nbl[k]); NBv[r, :len(l_)] = l_
            Mk = NBv >= 0; N0 = np.where(Mk, NBv, 0)
            for it in range(BAND_IT):
                Q = Pv[N0]; gq = gch(Q[:, :, 1], Pv[fi, 1][:, None]); yq = Q[:, :, 0]; mq = gq*Lof(yq)
                cnt = Mk.sum(1); ya = (yq*Mk).sum(1)/cnt; ma = (mq*Mk).sum(1)/cnt; y0 = Pv[fi, 0]; m0 = gch(Pv[fi, 1], Pv[fi, 1])*Lof(y0)
                Pn = Pv.copy(); yn = y0+0.5*(ya-y0); Pn[fi, 0] = yn; Pn[fi, 1] = (m0+0.5*(ma-m0))/Lof(yn)
                for _ in range(8):
                    bad = ((cmin(Pn)*sg_[:, None]) < 1e-8).any(1) & ~pre_bad
                    if not bad.any(): break
                    bv = np.unique(CQ[bad].ravel()); bv = bv[freev[bv]]; Pn[bv] = Pv[bv]; und += len(bv)
                Pv = Pn
            for k in fi:
                i, j = vlist[k]; GPAR[(i, j)] = (float(Pv[k, 0]), float(Pv[k, 1] % 2.0))
        R['nose']['loop_smooth'] = dict(blocks=sm_rep, band_free=int(freev.sum()), band_cells=len(bandc), undone=und, pre_bad=int(pre_bad.sum()),
                                        nonconvex=int((((cmin(Pv)*sg_[:, None]) < 1e-8).any(1) & ~pre_bad).sum()))

    # ---------------------------------------------------------------- outer surface
    bm = bmesh.new(); GV = {}; AX = {}                                 # AX: vert -> (axis, weight) for the inner offset
    PRM = {}; GVI = {}                                                 # v2.3: nose vert -> surface parameter (STA, g); grid vert -> (i, j)
    part = bm.faces.layers.int.new('fq_part')                          # before any face exists (a new layer invalidates BMFace refs)
    tagl = bm.faces.layers.int.new('fq_tag')                           # nose block * 100 + ring (q, 90 transition, 91 bridge)
    def gvert(i, j):
        j %= NJ
        if (i, j) not in GV:
            if (i, j) in GPAR:
                y_, g_ = GPAR[(i, j)]; GV[(i, j)] = bm.verts.new(ptg(y_, g_)); PRM[GV[(i, j)]] = (y_, g_)
            else:
                s, side = col(j); GV[(i, j)] = bm.verts.new(pt(YL[i], SL[s], side)); PRM[GV[(i, j)]] = (float(YL[i]), float(GL[j]))
            GVI[GV[(i, j)]] = (i, j)
        return GV[(i, j)]
    outer = []
    for i in range(ni-1):
        for j in range(NJ):
            if in_block(i, j): continue
            outer.append(bm.faces.new([gvert(i, j), gvert(i+1, j), gvert(i+1, j+1), gvert(i, j+1)]))
    loops = []                                                         # (outline verts, op)
    for i0, i1, j0, j1, op in blocks:
        side = op['side']
        L = [(i, j0) for i in range(i0, i1)]+[(i1, j) for j in range(j0, j1)]+[(i, j1) for i in range(i1, i0, -1)]+[(i0, j) for j in range(j1, j0, -1)]
        cidx = [0, i1-i0, (i1-i0)+(j1-j0), 2*(i1-i0)+(j1-j0)]
        B = [(YL[i], SL[col(j)[0]]) for i, j in L]
        Lc = halfL(0.5*(op['ylo']+op['yhi']))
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
        O = []
        for sdx in range(4):
            m0, m1 = cidx[sdx], (cidx[sdx+1] if sdx < 3 else len(L))
            seg = [met(B[m % len(L)]) for m in range(m0, m1+1)]
            cum = [0.0]
            for a, b in zip(seg[:-1], seg[1:]): cum.append(cum[-1]+math.dist(a, b))
            for q in range(m1-m0):
                f = cum[q]/cum[-1]; O.append(at(CW[ks[sdx]]+(CW[ks[sdx+1]]-CW[ks[sdx]])*f))
        if op['kind'] == 'mlg':                                        # MLG: radial mapping from the outline's centroid (star-shaped
            Dm_ = np.array([met(p) for p in D]); x_, y_ = Dm_[:, 0], Dm_[:, 1]; x1_, y1_ = np.roll(x_, -1), np.roll(y_, -1)   # -> no folds),
            cA = x_*y1_-x1_*y_; A_ = cA.sum()/2; cc = np.array([((x_+x1_)*cA).sum()/(6*A_), ((y_+y1_)*cA).sum()/(6*A_)])   # sharp corners
            e_ = np.roll(Dm_, -1, 0)-Dm_; w_ = Dm_-cc; Om = []                                                              # snapped
            for p in B:
                dv = np.array(met(p))-cc; dv = dv/np.linalg.norm(dv); den = dv[0]*(-e_[:, 1])-dv[1]*(-e_[:, 0])
                with np.errstate(divide='ignore', invalid='ignore'):
                    t_ = (w_[:, 0]*(-e_[:, 1])-w_[:, 1]*(-e_[:, 0]))/den; u_ = (dv[0]*w_[:, 1]-dv[1]*w_[:, 0])/den
                ok = (np.abs(den) > 1e-12) & (t_ > 0) & (u_ >= -1e-9) & (u_ <= 1+1e-9)
                Om.append(cc+dv*t_[ok].min())
            Om = np.array(Om); ang = np.arctan2(Om[:, 1]-cc[1], Om[:, 0]-cc[0])
            for p in op.get('sharp', []):
                q_ = np.array(met(p)); a_ = math.atan2(q_[1]-cc[1], q_[0]-cc[0])
                Om[int(np.argmin(np.abs((ang-a_+np.pi) % (2*np.pi)-np.pi)))] = q_
            O = [(float(q_[0]), float(q_[1])/Lc) for q_ in Om]
        nb = len(L); ax = Vector((side, 0, 0)) if op['kind'] == 'x' else None
        wmax = max(math.dist(met(B[m]), met(O[m])) for m in range(nb))
        nl = max(1, int(math.ceil(wmax/FRAME_STEP)))                   # loops between the block edge and the outline
        # frame loops in metric (y, s) param: lerp block edge -> outline, then relax the inner loops (Laplace, ends fixed) so a
        # concave outline (MLG notches) cannot fold them; quads with flipped param area are counted
        PB = np.array([met(p) for p in B]); PO = np.array([met(p) for p in O])
        PP = np.array([PB+(PO-PB)*(q/nl) for q in range(nl+1)])
        for _ in range(RELAX if (nl > 1 and op['kind'] == 'x') else 0):
            PP[1:nl] = 0.25*(np.roll(PP[1:nl], 1, axis=1)+np.roll(PP[1:nl], -1, axis=1)+PP[0:nl-1]+PP[2:nl+1])
        sg = []
        for q in range(nl):
            a_, b_, c_, d_ = PP[q], np.roll(PP[q], -1, axis=0), np.roll(PP[q+1], -1, axis=0), PP[q+1]
            cr = lambda u_, v_: u_[:, 0]*v_[:, 1]-u_[:, 1]*v_[:, 0]
            sg.append(cr(b_-a_, d_-a_)+cr(d_-c_, b_-c_))
        sg = np.concatenate(sg); op['folded'] = int(min((sg > 0).sum(), (sg < 0).sum()))
        if globals().get('DEBUG') and op['kind'] == 'mlg': R.setdefault('dbg', {})[op['name']] = dict(PP=np.round(PP, 4).tolist(), ks=ks, cidx=cidx, D=[(round(met(p)[0], 4), round(met(p)[1], 4)) for p in D[::3]])
        rings_ = [[gvert(i, j) for i, j in L]]
        for q in range(1, nl+1):
            t = q/nl; rv = []
            for m in range(nb):
                if q == nl: p = O[m]
                else: p = (float(PP[q][m][0]), float(PP[q][m][1])/Lc)
                v = bm.verts.new(pt(p[0], p[1], side)); rv.append(v)
                if ax is not None: AX[v] = (ax, t)
            rings_.append(rv)
        for q in range(nl):
            ra, rb = rings_[q], rings_[q+1]
            for m in range(nb):
                a, b = m, (m+1) % nb; f = bm.faces.new([ra[a], ra[b], rb[b], rb[a]]); f[part] = 0; outer.append(f)
        ov = rings_[-1]
        loops.append((ov, op)); op['loop'] = nb; op['frame_loops'] = nl; op['frame_w_mm'] = round(wmax*1000)
    # ---------------------------------------------------------------- nose frames (staircase block -> outline), bridges
    def corners_of(P, Lm, thr=40.0, win=0.015, thr_acc=50.0):
        # sharp corners (one-point turn > thr) and the apex of rounded ones (turn accumulated over +-win > thr_acc, local maximum)
        M_ = np.c_[P[:, 0], P[:, 1]*Lm]; n = len(M_); tr = np.zeros(n)
        for k in range(n):
            a = M_[k]-M_[k-1]; b = M_[(k+1) % n]-M_[k]; tr[k] = math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0], float(a @ b)))
        out = [k for k in range(n) if abs(tr[k]) > thr]
        seg = np.linalg.norm(np.roll(M_, -1, 0)-M_, axis=1); step = max(float(np.median(seg)), 1e-4); w = max(1, int(round(win/step)))
        acc = np.array([tr[[(k+j) % n for j in range(-w, w+1)]].sum() for k in range(n)])
        for k in range(n):
            if abs(acc[k]) > thr_acc and abs(acc[k]) >= max(abs(acc[(k+j) % n]) for j in range(-2*w, 2*w+1)):
                if all(min((k-o) % n, (o-k) % n) > 2*w for o in out): out.append(k)
        return sorted(out)
    def area_m(PM): return 0.5*float(np.sum(PM[:, 0]*np.roll(PM[:, 1], -1)-np.roll(PM[:, 0], -1)*PM[:, 1]))
    cr2 = lambda u_, v_: u_[:, 0]*v_[:, 1]-u_[:, 1]*v_[:, 0]
    def nfolds(PP):
        s = []
        for q in range(PP.shape[0]-1):
            a, b, c, d = PP[q], np.roll(PP[q], -1, 0), np.roll(PP[q+1], -1, 0), PP[q+1]; s.append(cr2(b-a, d-a)+cr2(d-c, b-c))
        s = np.concatenate(s); return int(min((s > 0).sum(), (s < 0).sum()))
    for bi_, blk in enumerate(NBLK):
        if blk['name'] in TWIN:                                        # v2.3: mirror of the LH block's frame (faces, outline loops, axes)
            src = TWIN[blk['name']]; vmap = {}
            def mv(v):
                if v in vmap: return vmap[v]
                if v in GVI:
                    i, j = GVI[v]; w_ = gvert(i, (NJ-j) % NJ)
                else:
                    y, g = PRM[v]; w_ = bm.verts.new(ptg(y, 2.0-g)); PRM[w_] = (y, 2.0-g)
                    if v in AX:
                        d, wt = AX[v]; AX[w_] = (Vector((-d.x, d.y, d.z)), wt)
                vmap[v] = w_; return w_
            for vl, tg in src['faces_rec']:
                fc = bm.faces.new([mv(v) for v in reversed(vl)]); fc[part] = 0; fc[tagl] = 100*(bi_+1)+tg % 100; outer.append(fc)
            for lp, meta in src['loops_rec']:
                loops.append(([mv(v) for v in lp], dict(meta, name=meta['name'].replace('_L', '_R'))))
            for k_ in ('nb', 'nl', 'folds', 'wmax_mm', 'relaxed', 'tr_bad', 'ffolds', 'untangle2', 'smooth', 'thin', 'bridge_rows'):
                if k_ in src: blk[k_] = src[k_]
            blk['mirrored_from'] = src['name']
            continue
        n_out0 = len(outer); n_lp0 = len(loops)
        ops_ = blk['ops']; ref = blk['ref']; Lm = sum(o['Lc'] for o in ops_)/len(ops_); met = met_of(Lm)
        Bij = blk['loop']; B = np.array([gpar(i, j, ref) for i, j in Bij]); BM = np.c_[B[:, 0], B[:, 1]*Lm]; nb = len(B)
        # ---- outline U (+ per-point direction / owner), features, jumps
        def oriented(op):
            P = np.array(op['pts']); Dd = list(op['dirs'])
            if (area_m(np.c_[P[:, 0], P[:, 1]*Lm]) > 0) != (area_m(BM) > 0): P = P[::-1]; Dd = Dd[::-1]
            return P, Dd
        if len(ops_) == 1:
            P, Dd = oriented(ops_[0]); U = P; UD = Dd; UO = [0]*len(P)
            feat = {k: 'c%d' % k for k in corners_of(P, Lm)}; jumps = []; bridge = None
        else:
            if len(ops_) > 2: R['warn'].append('nose group of %d openings - only the first two bridged' % len(ops_))
            (PA, DA), (PB_, DB) = oriented(ops_[0]), oriented(ops_[1]); nA, nB = len(PA), len(PB_)
            AM = np.c_[PA[:, 0], PA[:, 1]*Lm]; BMp = np.c_[PB_[:, 0], PB_[:, 1]*Lm]
            def facing(PM_, n_, other, cs):
                # the facing chain of an outline: the corner-to-corner edge closest to the other outline (corners = sharp corners and
                # rounded apexes); without corners, the stretch round the closest point within 1.6x its distance
                dd = seg_dist(PM_[:, 0], PM_[:, 1], other)
                if len(cs) >= 3:
                    best_ = None
                    for q in range(len(cs)):
                        c0_, c1_ = cs[q], cs[(q+1) % len(cs)]; idx_ = [(c0_+k) % n_ for k in range((c1_-c0_) % n_+1)]
                        md = float(np.mean(dd[idx_]))
                        if best_ is None or md < best_[0]: best_ = (md, c0_, c1_)
                    return best_[1], best_[2]
                k0 = int(np.argmin(dd)); th = dd[k0]*1.6; s0 = e0 = k0
                while dd[(s0-1) % n_] < th and (e0-s0) % n_ < n_-2: s0 = (s0-1) % n_
                while dd[(e0+1) % n_] < th and (e0-s0) % n_ < n_-2: e0 = (e0+1) % n_
                return s0, e0
            cA = corners_of(PA, Lm); cB = corners_of(PB_, Lm)
            a0, a1 = facing(AM, nA, BMp, cA); bs, be = facing(BMp, nB, AM, cB)
            if np.linalg.norm(BMp[bs]-AM[a0]) <= np.linalg.norm(BMp[be]-AM[a0]): b0, b1 = bs, be
            else: b0, b1 = be, bs
            # U: A from a1 the long way to a0, jump to b0, B the long way to b1, jump back to a1 (B taken in the direction that skips
            # its facing chain = the shorter arc b0 -> b1 is the post side)
            longA = [(a1+k) % nA for k in range((a0-a1) % nA+1)]
            fwd = (b1-b0) % nB; bwd = (b0-b1) % nB
            longB = [(b0-k) % nB for k in range(bwd+1)] if fwd < bwd else [(b0+k) % nB for k in range(fwd+1)]
            chainB = [(b0+k) % nB for k in range(fwd+1)] if fwd < bwd else [(b0-k) % nB for k in range(bwd+1)]
            chainA = [(a0+k) % nA for k in range((a1-a0) % nA+1)]
            U = np.array([PA[k] for k in longA]+[PB_[k] for k in longB]); UD = [DA[k] for k in longA]+[DB[k] for k in longB]
            UO = [0]*len(longA)+[1]*len(longB)
            if (area_m(np.c_[U[:, 0], U[:, 1]*Lm]) > 0) != (area_m(BM) > 0): R['warn'].append(blk['name']+': union outline orientation flipped')
            nAl = len(longA); feat = {0: 'a1', nAl-1: 'a0', nAl: 'b0', len(U)-1: 'b1'}
            for k in cA:
                if k in longA[1:-1]: feat[longA.index(k)] = 'c%d' % k
            for k in cB:                                               # B's corners (rounded apexes) too
                if k in longB[1:-1]: feat[nAl+longB.index(k)] = 'd%d' % k
            jumps = [('a0', 'b0'), ('b1', 'a1')]
            bridge = dict(PA=PA, PB=PB_, DA=DA, DB=DB, chainA=chainA, chainB=chainB)
        UM = np.c_[U[:, 0], U[:, 1]*Lm]; nU = len(U)
        dU = np.linalg.norm(np.diff(np.r_[UM, UM[:1]], axis=0), axis=1)
        # outline parameter weighted by curvature (v2.2, like W_ARC in the barrel): rounded corners get more frame vertices, so their
        # transitions stay 1:3 (v2.1: corner edges fell back to 1:1 and the chord cut up to 5 mm off the roof hatch corners)
        trn = np.zeros(nU)
        for k in range(nU):
            a = UM[k]-UM[k-1]; b = UM[(k+1) % nU]-UM[k]; trn[k] = math.atan2(a[0]*b[1]-a[1]*b[0], float(a @ b))
        trn[np.abs(trn) > math.radians(40.0)] = 0.0                    # sharp corners are snapped anchors anyway
        if bridge:                                                     # not round the post ends either: weighting the window corners
            cu = np.r_[0, np.cumsum(dU)]; LU = cu[-1]                  # there skewed the frame (all its loops squeezed through the post
            je = [k for k in range(nU) if UO[k] != UO[k-1] or UO[k] != UO[(k+1) % nU]]   # foot -> needle quads, shading creases)
            for k in range(nU):
                if any(min(abs(cu[k]-cu[e]), LU-abs(cu[k]-cu[e])) < N_POSTEND for e in je): trn[k] = 0.0
        hw = max(1, int(round(0.010/max(float(np.median(dU)), 1e-4))))
        ks = np.array([trn[[(k+j) % nU for j in range(-hw, hw+1)]].sum() for k in range(nU)])
        kap = np.abs(ks)/np.array([sum(dU[(k+j) % nU] for j in range(-hw, hw)) for k in range(nU)])
        wseg = 1.0+(N_WARC-1.0)*np.clip(0.5*(kap+np.roll(kap, -1))*N_RARC, 0.0, 1.0)
        cU = np.r_[0, np.cumsum(dU*wseg)]; tU = cU/cU[-1]
        def atU(f):
            f %= 1.0; k = min(int(np.searchsorted(tU, f, 'right')-1), nU-1); t = (f-tU[k])/max(tU[k+1]-tU[k], 1e-12)
            k2 = (k+1) % nU; p = U[k]+(U[k2]-U[k])*t
            jump = (UO[k] != UO[k2]) if bridge else False
            d = None if jump else (UD[k]*(1-t)+UD[k2]*t).normalized()
            return p, d, UO[k] if t < 0.5 else UO[k2]
        dB = np.linalg.norm(np.diff(np.r_[BM, BM[:1]], axis=0), axis=1); tB = np.r_[0, np.cumsum(dB)]/dB.sum()
        sh = min(((float(np.sum((np.array([met(atU(t+s)[0]) for t in tB[:-1]])-BM)**2)), s) for s in np.linspace(0, 1, 361)[:-1]))[1]
        f = (tB[:-1]+sh) % 1.0
        pos = {}
        for k, nm_ in feat.items(): pos[nm_] = int(np.argmin(np.abs(((f-tU[k])+0.5) % 1.0-0.5)))
        for a_, b_ in jumps:
            ka = [k for k, v in feat.items() if v == a_][0]; kb = [k for k, v in feat.items() if v == b_][0]
            dd = ((tU[kb]-tU[ka])+0.5) % 1-0.5; fm = (tU[ka]+dd/2) % 1; m = int(np.argmin(np.abs(((f-fm)+0.5) % 1.0-0.5)))
            pos[a_], pos[b_] = (m, (m+1) % nb) if dd > 0 else ((m+1) % nb, m)
        if len(set(pos.values())) < len(pos): R['warn'].append(blk['name']+': feature snap collision %s' % pos)
        FK = {nm_: k for k, nm_ in feat.items()}
        anchors = sorted((pos[nm_], tU[FK[nm_]]) for nm_ in pos) or [(0, f[0])]
        fa = np.zeros(nb)                                              # outline arc parameter of every coarse frame vertex
        for q in range(len(anchors)):
            m0, f0 = anchors[q]; m1, f1 = anchors[(q+1) % len(anchors)]
            cnt = (m1-m0) % nb or nb; df = (f1-f0) % 1.0 or 1.0
            bl = [(tB[(m0+r) % nb]-tB[m0]) % 1.0 for r in range(cnt+1)]; bl[-1] = bl[-1] or 1.0
            for r in range(cnt): fa[(m0+r) % nb] = (f0+df*bl[r]/bl[-1]) % 1.0
        O = [atU(x) for x in fa]; OM = np.array([met(o[0]) for o in O])
        wl_ = np.linalg.norm(OM-BM, axis=1); wmax = float(np.max(wl_)); nl0 = max(3, int(math.ceil(float(np.percentile(wl_, 90))/(0.055 if any(o['bay'] for o in ops_) else N_FRAME_STEP))))
        best = None
        for nl in (nl0, nl0+1):
            P0 = np.array([BM+(OM-BM)*q/nl for q in range(nl+1)])
            P1 = P0.copy()
            for _ in range(300): P1[1:nl] = 0.25*(np.roll(P1[1:nl], 1, 1)+np.roll(P1[1:nl], -1, 1)+P1[0:nl-1]+P1[2:nl+1])
            for PP_, rel in ((P1, True), (P0, False)):
                k_ = (nfolds(PP_), 0 if rel else 1, nl)
                if best is None or k_ < best[0]: best = (k_, PP_, nl)
        (nf, _, nl), PP, nl = best
        if nf:                                                         # untangle: push free loop vertices of inverted triangles along
            PP = PP.copy(); sgn0 = 1.0 if area_m(BM) > 0 else -1.0     # the area gradient until every frame triangle has the block's sense
            def tri_fix(P_, step):
                bad = 0; G = np.zeros_like(P_)
                for q in range(nl):
                    A_, B_, C_, D_ = P_[q], np.roll(P_[q], -1, 0), np.roll(P_[q+1], -1, 0), P_[q+1]
                    idx = [(q, 0), (q, -1), (q+1, -1), (q+1, 0)]
                    for (p, qq, r, ip, iq, ir) in ((A_, B_, D_, 0, 1, 3), (C_, D_, B_, 2, 3, 1)):
                        ar = 0.5*cr2(qq-p, r-p)*sgn0
                        w = ar < 2e-6
                        if not w.any(): continue
                        bad += int(w.sum())
                        for v_, (o1, o2) in ((ip, (qq, r)), (iq, (r, p)), (ir, (p, qq))):
                            gq, sh_ = idx[v_]; d = o1-o2; g = 0.5*np.c_[d[:, 1], -d[:, 0]]*sgn0*w[:, None]
                            G[gq] += np.roll(g, -sh_, 0) if sh_ else g
                G[0] = 0; G[nl] = 0
                P_ += step*G/(np.linalg.norm(G, axis=2, keepdims=True).max()+1e-12)*0.0006
                return bad
            for it in range(2500):
                if tri_fix(PP, 1.0) == 0: break
            nf = nfolds(PP); blk['untangle_it'] = it
        if nf and globals().get('DEBUG'):
            for q in range(nl):
                a, b, c, d = PP[q], np.roll(PP[q], -1, 0), np.roll(PP[q+1], -1, 0), PP[q+1]; sgn = cr2(b-a, d-a)+cr2(d-c, b-c)
                bad = np.nonzero(np.sign(sgn) != np.sign(np.median(sgn)))[0]
                R.setdefault('fold_dbg', []).append(dict(blk=blk['name'], q=q, m=bad.tolist(), B=[BM[m].round(3).tolist() for m in bad], O=[OM[m].round(3).tolist() for m in bad],
                                                         On=[OM[(m+1) % nb].round(3).tolist() for m in bad], feats={k: v for k, v in pos.items()}))
            R.setdefault('frame_dbg', {})[blk['name']] = dict(B=BM.round(4).tolist(), O=OM.round(4).tolist(), PP=PP.round(4).tolist())
        if nf: R['warn'].append('%s: %d folded frame quads' % (blk['name'], nf))
        # v2.2: the 1:3 refinement sits in the FIRST band (block edge -> ring 1, where the cells are big and the transition cells well
        # shaped); rings 1..nl carry 3 points per coarse edge and run out to the outline (its points at fa, fa+df/3, fa+2df/3), so no
        # outline stretch is the chord of a coarse edge any more (v2.1: last-band transitions that came out as slivers were kept 1:1 and
        # those chords cut up to 5 mm off rounded corners)
        def mk(p_param, d, w):
            v = bm.verts.new(ptg(p_param[0], p_param[1])); PRM[v] = (float(p_param[0]), float(p_param[1]))
            if d is not None and w > 0: AX[v] = (d, w)
            return v
        def sarea(P_): P_ = np.array(P_); return 0.5*float(np.sum(P_[:, 0]*np.roll(P_[:, 1], -1)-np.roll(P_[:, 0], -1)*P_[:, 1]))
        OF = []
        for m in range(nb):
            df = (fa[(m+1) % nb]-fa[m]) % 1.0
            OF += [(O[m][0], O[m][1]), atU(fa[m]+df/3.0)[:2], atU(fa[m]+2*df/3.0)[:2]]
        nfv = 3*nb; OFM = np.array([met(p_) for p_, d_ in OF])
        CH = np.array([OM[m]*(1-k/3.0)+OM[(m+1) % nb]*(k/3.0) for m in range(nb) for k in range(3)])
        FPq = {}                                                       # fine ring q: coarse ring q at 1/3, 2/3 of each edge + the outline's
        for q in range(1, nl+1):                                       # offset from its coarse chord, faded in as (q/nl)^2
            Cq = np.array([PP[q][m]*(1-k/3.0)+PP[q][(m+1) % nb]*(k/3.0) for m in range(nb) for k in range(3)])
            FPq[q] = OFM if q == nl else Cq+(OFM-CH)*(q/float(nl))**2
        # 2D frame mesh (metric param space): ring 0 = block edge (fixed), transition mids + fine rings 1..nl-1 (free), ring nl = outline
        # (fixed); every quad wound inner a->b, outer b->a.  Untangled by pushing the vertices of non-convex corners (corner triangle area
        # < 1 mm2) along the area gradient (v2.2: interpolated fine rings folded where the coarse ring is skewed)
        V2 = [PP[0][m] for m in range(nb)]; RI = {0: list(range(nb))}
        for q in range(1, nl+1): RI[q] = list(range(len(V2), len(V2)+nfv)); V2 += list(FPq[q])
        MI = []; F_ = FPq[1]
        for m in range(nb):                                            # transition cells: best-shaped split as the start
            a, b = m, (m+1) % nb; C0, C1 = PP[0][a], PP[0][b]; F0, F1, F2, F3 = F_[3*a], F_[3*a+1], F_[3*a+2], F_[3*b]
            sref = np.sign(sarea([F0, F3, C1, C0])); sel = None; bestq = -1e9; ce = C1-C0
            for vv in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8):
                pa = C0+ce/3.0; pb = C0+ce*2.0/3.0; c1_ = pa+(F1-pa)*vv; c2_ = pb+(F2-pb)*vv
                qv = min(sarea(Q)*sref for Q in ([F0, F1, c1_, C0], [F1, F2, c2_, c1_], [F2, F3, C1, c2_], [c1_, c2_, C1, C0]))
                if qv > bestq: bestq = qv; sel = (c1_, c2_)
            MI.append((len(V2), len(V2)+1)); V2 += [sel[0], sel[1]]
        V2 = np.array(V2, float); QT = []; QB = []
        for m in range(nb):
            a, b = m, (m+1) % nb; c0, c1 = RI[0][a], RI[0][b]; f0_, f1_, f2_, f3_ = RI[1][3*a], RI[1][3*a+1], RI[1][3*a+2], RI[1][3*b]; m1, m2 = MI[m]
            QT += [[c0, m1, f1_, f0_], [m1, m2, f2_, f1_], [m2, c1, f3_, f2_], [c0, c1, m2, m1]]
        for q in range(1, nl):
            for r in range(nfv): QB.append([RI[q][r], RI[q][(r+1) % nfv], RI[q+1][(r+1) % nfv], RI[q+1][r]])
        QA = np.array(QT+QB); free = np.zeros(len(V2), bool); free[nb:RI[nl][0]] = True; free[RI[nl][-1]+1:] = True
        def corner_areas(V):
            P_ = V[QA]; out = []
            for k in range(4):
                a_ = P_[:, k]; u_ = P_[:, (k+1) % 4]-a_; w_ = P_[:, (k-1) % 4]-a_; out.append(0.5*(u_[:, 0]*w_[:, 1]-u_[:, 1]*w_[:, 0]))
            return np.array(out)
        sgq = 1.0 if np.median(corner_areas(V2)) > 0 else -1.0
        def untangle(V, iters=4000, eps=1e-6):
            for it in range(iters):
                P_ = V[QA]; G = np.zeros_like(V); bad = 0
                for k in range(4):
                    a_ = P_[:, k]; u_ = P_[:, (k+1) % 4]-a_; w_ = P_[:, (k-1) % 4]-a_
                    ar = 0.5*(u_[:, 0]*w_[:, 1]-u_[:, 1]*w_[:, 0])*sgq; wb = ar < eps
                    if not wb.any(): continue
                    bad += int(wb.sum())
                    gu = 0.5*np.c_[w_[:, 1], -w_[:, 0]]*sgq; gw = 0.5*np.c_[-u_[:, 1], u_[:, 0]]*sgq
                    for col, g_ in ((k, -(gu+gw)), ((k+1) % 4, gu), ((k-1) % 4, gw)): np.add.at(G, QA[wb, col], g_[wb])
                if not bad: return it, 0
                G[~free] = 0.0; gn = float(np.linalg.norm(G, axis=1).max())
                if gn < 1e-15: return it, bad
                V += G/gn*(0.0004 if it < 2000 else 0.0001)
            return iters, bad
        ca = corner_areas(V2)*sgq; bad0 = int((ca < 1e-6).sum()); it_u, bad1 = untangle(V2) if bad0 else (0, 0)
        if bad1: R['warn'].append('%s: %d frame quad corners still non-convex' % (blk['name'], bad1))
        # smoothing (v2.2): uniform Laplacian on the free vertices; a vertex's move is undone where it would make a corner non-convex
        # (the interpolated fine rings bunched into needle quads at the post ends -> shading creases)
        NB_ = [set() for _ in range(len(V2))]
        for qd in QA:
            for k in range(4): NB_[qd[k]].add(qd[(k+1) % 4]); NB_[qd[(k+1) % 4]].add(qd[k])
        fidx = np.nonzero(free)[0]; NBL = [np.array(sorted(NB_[i])) for i in fidx]; lam = 0.5; ns_ok = 0
        for it in range(N_SMOOTH if not bad1 else 0):
            avg = np.array([V2[nb_].mean(0) for nb_ in NBL]); Vn = V2.copy(); Vn[fidx] += lam*(avg-V2[fidx])
            for _ in range(6):
                cb = (corner_areas(Vn)*sgq < 1e-6).any(0)
                if not cb.any(): break
                bv = np.unique(QA[cb].ravel()); Vn[bv] = V2[bv]
            if (corner_areas(Vn)*sgq < 1e-6).any(): break
            V2 = Vn; ns_ok += 1
        blk['smooth'] = ns_ok
        P_ = V2[QA]; ar_ = np.abs(0.5*((P_[:, 0, 0]-P_[:, 2, 0])*(P_[:, 1, 1]-P_[:, 3, 1])-(P_[:, 1, 0]-P_[:, 3, 0])*(P_[:, 0, 1]-P_[:, 2, 1])))
        el_ = np.linalg.norm(P_-np.roll(P_, -1, 1), axis=2).max(1); hq = ar_/np.maximum(el_, 1e-9)
        blk['thin'] = [int((hq < 0.004).sum()), round(float(hq.min())*1000, 1), round(float(np.percentile(hq, 5))*1000, 1)]
        if blk['name'] in globals().get('FRAME_DUMP', ()):
            R.setdefault('frame2d', {})[blk['name']] = dict(V=V2.round(5).tolist(), Q=QA.tolist(), nb=nb, nl=nl, nT=len(QT), pos=pos, RI0=RI[0], RIn=RI[nl])
        blk['tr_bad'] = bad0; blk['ffolds'] = bad1; blk['untangle2'] = it_u; blk['coarse_edges_1to1'] = 0
        rings_ = {0: [gvert(i, j) for i, j in Bij]}
        for q in range(1, nl):
            rings_[q] = [mk((float(V2[RI[q][r]][0]), float(V2[RI[q][r]][1])/Lm), OF[r][1], q/nl) for r in range(nfv)]
        fv = [mk(OF[r][0], OF[r][1], 1.0) for r in range(nfv)]; rings_[nl] = fv; fstart = [3*m for m in range(nb)]
        tq = 0.5/nl; ra, rb = rings_[0], rings_[1]
        for m in range(nb):
            a, b = m, (m+1) % nb; c0, c1 = ra[a], ra[b]; f0_, f1_, f2_, f3_ = rb[3*a], rb[3*a+1], rb[3*a+2], rb[3*b]
            p1_, p2_ = V2[MI[m][0]], V2[MI[m][1]]
            m1 = mk((float(p1_[0]), float(p1_[1])/Lm), OF[3*a+1][1], tq); m2 = mk((float(p2_[0]), float(p2_[1])/Lm), OF[3*a+2][1], tq)
            for quad in ([f0_, f1_, m1, c0], [f1_, f2_, m2, m1], [f2_, f3_, c1, m2], [m1, m2, c1, c0]):
                fc = bm.faces.new(quad); fc[part] = 0; fc[tagl] = 100*(bi_+1)+90; outer.append(fc)
        for q in range(1, nl):
            ra, rb = rings_[q], rings_[q+1]
            for r in range(nfv):
                a, b = r, (r+1) % nfv; fc = bm.faces.new([ra[a], ra[b], rb[b], rb[a]]); fc[part] = 0; fc[tagl] = 100*(bi_+1)+q; outer.append(fc)
        bcols = 3
        kind = 'mlg' if any(o['bay'] for o in ops_) else 'ruled'
        if not bridge:
            loops.append((fv, dict(name=blk['name'], kind=kind)))
        else:
            # bridge strip over the post: rows from the a0/b0 jump (3 fine edges) to the b1/a1 jump; columns lerp A-side -> B-side
            ia0, ib0, ib1, ia1 = fstart[pos['a0']], fstart[pos['b0']], fstart[pos['b1']], fstart[pos['a1']]
            row0 = [fv[(ia0+r) % nfv] for r in range(bcols+1)]              # a0 .. b0
            rowN = [fv[(ib1+bcols-r) % nfv] for r in range(bcols+1)]        # a1 .. b1
            PA, PB_, DA, DB = bridge['PA'], bridge['PB'], bridge['DA'], bridge['DB']
            cha = [PA[k] for k in bridge['chainA']]; chb = [PB_[k] for k in bridge['chainB']]
            dha = [DA[k] for k in bridge['chainA']]; dhb = [DB[k] for k in bridge['chainB']]
            def chain_s(C):
                CM = np.array([met(c) for c in C]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(CM, axis=0), axis=1))]
                return CM, s/s[-1], float(s[-1])
            def resample(C, Dd, ts_):
                CM, s, _ = chain_s(C); out = []
                for t in ts_:
                    k = min(int(np.searchsorted(s, t, 'right')-1), len(C)-2); u = (t-s[k])/max(s[k+1]-s[k], 1e-12)
                    out.append(((C[k][0]+(C[k+1][0]-C[k][0])*u, C[k][1]+(C[k+1][1]-C[k][1])*u), (Dd[k]*(1-u)+Dd[k+1]*u).normalized()))
                return out
            def dp_idx(PM, tol):                                       # Douglas-Peucker: the chain points a polyline needs
                keep = {0, len(PM)-1}; st = [(0, len(PM)-1)]
                while st:
                    a, b = st.pop()
                    if b-a < 2: continue
                    d = PM[b]-PM[a]; nrm = np.array([-d[1], d[0]])/(np.linalg.norm(d)+1e-12); dist = np.abs((PM[a+1:b]-PM[a]) @ nrm)
                    k = int(np.argmax(dist));
                    if dist[k] > tol: keep.add(a+1+k); st += [(a, a+1+k), (a+1+k, b)]
                return sorted(keep)
            # rows (v2.2): at every point either side needs (rounded window corners at the post ends), filled to <= 45 mm, merged when
            # closer than 3 mm on both sides (v2.1 used 45 mm rows: the chords cut the side window's rounded corners off)
            CMa, sa, La = chain_s(cha); CMb, sb, Lb = chain_s(chb); Lx = max(La, Lb)
            ts = sorted(set([float(sa[k]) for k in dp_idx(CMa, B_TOL)]+[float(sb[k]) for k in dp_idx(CMb, B_TOL)]))
            tf = [ts[0]]
            for a_, b_ in zip(ts[:-1], ts[1:]):
                n_ = max(1, int(math.ceil((b_-a_)*Lx/0.045-1e-9))); tf += [a_+(b_-a_)*k/n_ for k in range(1, n_+1)]
            tm = [tf[0]]
            for t in tf[1:]:
                if (t-tm[-1])*Lx >= 0.003: tm.append(t)
                elif t >= 1.0-1e-12 and len(tm) > 1: tm[-1] = 1.0
            if tm[-1] < 1.0-1e-12: tm.append(1.0)
            nbr = len(tm)-1
            RA = resample(cha, dha, tm); RB = resample(chb, dhb, tm)
            blk['bridge_rows'] = nbr
            rows = [row0]
            for r in range(1, nbr):
                (pa_, da_), (pb_, db_) = RA[r], RB[r]; va = mk(pa_, da_, 1.0); vb = mk(pb_, db_, 1.0)
                mids = [mk((pa_[0]+(pb_[0]-pa_[0])*c/float(bcols), pa_[1]+(pb_[1]-pa_[1])*c/float(bcols)), None, 0.0) for c in range(1, bcols)]
                rows.append([va]+mids+[vb])
            rows.append(rowN)
            if globals().get('DEBUG'):
                R.setdefault('bridge_dbg', {})[blk['name']] = dict(row0=[(round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)) for v in row0],
                    row1=[(round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)) for v in rows[1]], rowN=[(round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)) for v in rowN],
                    rowN1=[(round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)) for v in rows[-2]], cha=[(round(p[0], 4), round(p[1], 4)) for p in cha[:6]]+[(round(p[0], 4), round(p[1], 4)) for p in cha[-6:]],
                    chb=[(round(p[0], 4), round(p[1], 4)) for p in chb[:6]]+[(round(p[0], 4), round(p[1], 4)) for p in chb[-6:]], nbr=nbr)
            for r in range(nbr):
                for c in range(bcols):
                    fc = bm.faces.new([rows[r][c], rows[r][c+1], rows[r+1][c+1], rows[r+1][c]]); fc[part] = 0; fc[tagl] = 100*(bi_+1)+91; outer.append(fc)
            # window loops: A = fine outline a1 -> (long way) -> a0, then the bridge A side back to a1; B likewise
            def fine_path(i_from, i_to):
                out = [fv[i_from % nfv]]; k = i_from
                while k % nfv != i_to % nfv: k += 1; out.append(fv[k % nfv])
                return out
            loopA = fine_path(ia1, ia0)+[rows[r][0] for r in range(1, nbr)]            # a1 .. a0, post A side a0 -> a1
            loopB = fine_path(ib0, ib1)+[rows[r][bcols] for r in range(nbr-1, 0, -1)]  # b0 .. b1, post B side b1 -> b0
            if not ((pos['b0']-pos['a0']) % nb == 1 and (pos['a1']-pos['b1']) % nb == 1): R['warn'].append(blk['name']+': jump order %s' % pos)
            loops.append((loopA, dict(name=ops_[0]['name'], kind=kind))); loops.append((loopB, dict(name=ops_[1]['name'], kind=kind)))
        blk.update(nb=nb, nl=nl, folds=nf, wmax_mm=round(wmax*1000), relaxed=bool(best[0][1] == 0))
        blk['faces_rec'] = [([v for v in f_.verts], f_[tagl]) for f_ in outer[n_out0:]]; blk['loops_rec'] = loops[n_lp0:]
    R['nose']['frames'] = {b['name']: dict(nb=b['nb'], nl=b['nl'], folds=b['folds'], w=b['wmax_mm'], relaxed=b['relaxed'], nonconvex0=b.get('tr_bad'), nonconvex=b.get('ffolds'), it=b.get('untangle2'), sm=b.get('smooth'), thin=b.get('thin'), br=b.get('bridge_rows')) for b in NBLK}
    # ---------------------------------------------------------------- v2.3: band smoothing round the nose openings
    # The staircase block edge (ring 0) was fixed, so every frame started from a sawtooth (zigzag bands in the wire round the windshield,
    # side window and hatches; needle quads + a faint shading crease at the A-post foot).  Now the frames AND the grid cells within BAND
    # cells of each block are Laplace-smoothed together in the skin's own parameter space (STA, girth arc length), every vertex re-placed
    # on the surface with ptg(), so nothing leaves the skin; outlines (cut lines), the radome-joint ring, the barrel ring STA 4.90 and the
    # crown / keel lines (+ the centre-post ridge lines, sigma < 0.035) stay put; a sweep's move is undone at any quad corner it would
    # make non-convex.  Topology unchanged (still all quads).
    if NOSE and NBLK and BAND_IT > 0:
        YT = np.linspace(YN0, Y0, 300); LTt = np.array([halfL(float(y)) for y in YT])
        def Lof(y): return np.interp(y, YT, LTt)
        fixed = set()
        for lp, _m in loops:
            fixed.update(lp)
        dist = {}
        fr = list(NCELL.keys())
        for c in fr: dist[c] = 0
        for dstep in range(1, BAND+1):
            nxt = []
            for (i, j) in fr:
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        c = (i+di, (j+dj) % NJ)
                        if 0 <= c[0] < nn and c not in dist: dist[c] = dstep; nxt.append(c)
            fr = nxt
        def g_lock(g):
            gm = g % 2.0
            return gm < 0.035 or gm > 2.0-0.035 or abs(gm-1.0) < 1e-6
        nose_faces = [f for f in outer if all(v in PRM for v in f.verts) and max(PRM[v][0] for v in f.verts) <= Y0+1e-7]
        verts = list({v for f in nose_faces for v in f.verts})
        vid = {v: k for k, v in enumerate(verts)}
        P = np.array([PRM[v] for v in verts], float)
        free = np.zeros(len(verts), bool)
        GVinv = {v: key for key, v in GV.items()}
        for k, v in enumerate(verts):
            if v in fixed: continue
            y, g = P[k]
            if y <= YN0+1e-7 or y >= Y0-1e-7 or g_lock(g): continue
            if v in GVinv: continue                                    # grid already relaxed before the frames (mirror-safe)
            free[k] = True
        FQ = np.array([[vid[v] for v in f.verts] for f in nose_faces if len(f.verts) == 4], int)
        nbrs = [set() for _ in verts]
        for q in FQ:
            for a in range(4):
                nbrs[q[a]].add(q[(a+1) % 4]); nbrs[q[(a+1) % 4]].add(q[a])
        fidx = np.nonzero(free)[0]
        maxn = max(len(nbrs[k]) for k in fidx) if len(fidx) else 1
        NB = np.full((len(fidx), maxn), -1, int)
        for r, k in enumerate(fidx):
            l_ = sorted(nbrs[k]); NB[r, :len(l_)] = l_
        NBm = NB >= 0; NB0 = np.where(NBm, NB, 0)
        def metric(Pp, ref_g):
            g = Pp[..., 1]; g = g-2.0*np.round((g-ref_g)/2.0)
            return np.stack([Pp[..., 0], g*Lof(Pp[..., 0])], -1), g
        def corner_min(Pp):
            Q = Pp[FQ]; g = gch(Q[:, :, 1], Q[:, :1, 1])
            M_ = np.stack([Q[:, :, 0], g*Lof(Q[:, :, 0])], -1); out = []
            for a in range(4):
                u_ = M_[:, (a+1) % 4]-M_[:, a]; w_ = M_[:, (a-1) % 4]-M_[:, a]; out.append(u_[:, 0]*w_[:, 1]-u_[:, 1]*w_[:, 0])
            return np.array(out).T
        ca0 = corner_min(P); fsg = np.sign(np.median(ca0, axis=1)); fsg[fsg == 0] = 1.0
        bad_start = int(((ca0*fsg[:, None]) < 1e-8).any(1).sum())
        lam = 0.5; done = 0; undone = 0
        for it in range(BAND_IT):
            Pn = P.copy()
            Q = P[NB0]; gref = P[fidx, 1][:, None]
            gq = gch(Q[:, :, 1], gref)
            yq = Q[:, :, 0]; mq = gq*Lof(yq)
            cnt = NBm.sum(1)
            ya = (yq*NBm).sum(1)/cnt; ma = (mq*NBm).sum(1)/cnt
            y0 = P[fidx, 0]; m0 = gch(P[fidx, 1], P[fidx, 1])*Lof(y0)
            yn = y0+lam*(ya-y0); mn = m0+lam*(ma-m0)
            Pn[fidx, 0] = yn; Pn[fidx, 1] = mn/Lof(yn)
            for _ in range(8):
                ca = corner_min(Pn)*fsg[:, None]; badf = (ca < 1e-8).any(1) & ~((ca0*fsg[:, None]) < 1e-8).any(1)
                if not badf.any(): break
                bv = np.unique(FQ[badf].ravel()); bv = bv[free[bv]]; Pn[bv] = P[bv]; undone += len(bv)
            P = Pn; done += 1
        for k in fidx:
            v = verts[k]; PRM[v] = (float(P[k, 0]), float(P[k, 1]) % 2.0); v.co = ptg(float(P[k, 0]), float(P[k, 1]))
        caf = corner_min(P)*fsg[:, None]
        Q = P[FQ]; g = gch(Q[:, :, 1], Q[:, :1, 1]); M_ = np.stack([Q[:, :, 0], g*Lof(Q[:, :, 0])], -1)
        ar_ = np.abs(0.5*((M_[:, 0, 0]-M_[:, 2, 0])*(M_[:, 1, 1]-M_[:, 3, 1])-(M_[:, 1, 0]-M_[:, 3, 0])*(M_[:, 0, 1]-M_[:, 2, 1])))
        el_ = np.linalg.norm(M_-np.roll(M_, -1, 1), axis=2).max(1); hq = ar_/np.maximum(el_, 1e-9)
        R['nose']['band'] = dict(free=int(free.sum()), faces=len(FQ), sweeps=done, undone=undone, nonconvex_start=bad_start,
                                 nonconvex_end=int((caf < 1e-8).any(1).sum()), thin4mm=int((hq < 0.004).sum()), thin_min_mm=round(float(hq.min())*1000, 2),
                                 thin_p5_mm=round(float(np.percentile(hq, 5))*1000, 2))
    # outline fit (v2.2): max distance of the cutter outline (4 mm points) from the window loop - catches corners cut off by chords
    NOPN = {o['name']: o for o in NOPS}; ofit = {}
    for lp, meta in loops:
        op = NOPN.get(meta['name'])
        if not op: continue
        Q = np.array([v.co[:] for v in lp]); d = np.roll(Q, -1, 0)-Q; L2 = np.maximum((d*d).sum(1), 1e-14)
        P3 = np.array([ptg(y, g)[:] for y, g in op['pts']])
        t = np.clip(((P3[:, None]-Q[None])*d[None]).sum(2)/L2[None], 0, 1)
        dist = np.linalg.norm(P3[:, None]-(Q[None]+d[None]*t[:, :, None]), axis=2).min(1)
        ofit[meta['name']] = [round(float(dist.max())*1000, 2), [round(c, 3) for c in P3[int(np.argmax(dist))]]]
    R['nose']['outline_fit_mm'] = ofit
    bmesh.ops.recalc_face_normals(bm, faces=outer)
    def radial(p):                                                     # outward from the section centre (nose sits lower than WL 2.5)
        r = ring_raw(min(max(p.y, RY[0]), RY[-1])); return Vector((p.x, 0.0, p.z-0.5*(r[0, 2]+r[80, 2])))
    if sum(1 for f in outer if f.normal.dot(radial(f.calc_center_median())) > 0) < len(outer)//2:
        for f in outer: f.normal_flip()
    bm.normal_update()
    inward = [f for f in outer if f.normal.dot(radial(f.calc_center_median())) <= 0]
    R['outer_inward'] = len(inward); R['outer_inward_at'] = [tuple(round(c, 3) for c in f.calc_center_median()) for f in inward[:12]]
    from collections import Counter as _C
    R['outer_inward_tags'] = dict(_C(f[tagl] for f in inward))
    # ---------------------------------------------------------------- inner shell, rims, end rims
    over = [v for v in bm.verts]; IV = {}
    for v in over:
        n = v.normal.copy()
        if n.dot(radial(v.co)) < 0: n.negate()
        e = n
        if v in AX:
            a, w = AX[v]; e = ((1-w)*n+w*a).normalized()
        IV[v] = bm.verts.new(v.co-e*(th_at(v.co)/max(e.dot(n), 0.35)))
    inner = [bm.faces.new([IV[v] for v in reversed(f.verts)]) for f in outer]
    rims = []; sharp = []
    for ov, op in loops:
        nb = len(ov)
        for m in range(nb):
            a, b = ov[m], ov[(m+1) % nb]
            rims.append((bm.faces.new([b, a, IV[a], IV[b]]), op))
            sharp += [(a, b), (IV[a], IV[b])]
    ends = []
    for i in (0, ni-1):
        ring = [GV[(i, j)] for j in range(NJ)]
        for m in range(NJ):
            a, b = ring[m], ring[(m+1) % NJ]
            ends.append(bm.faces.new([a, b, IV[b], IV[a]])); sharp += [(a, b), (IV[a], IV[b])]
    allf = list(bm.faces); bmesh.ops.recalc_face_normals(bm, faces=allf)
    if sum(1 for f in outer if f.normal.dot(radial(f.calc_center_median())) > 0) < len(outer)//2:
        for f in bm.faces: f.normal_flip()
    for a, b in sharp:
        e = bm.edges.get((a, b))
        if e: e.smooth = False
    for f in bm.faces: f.smooth = True
    for f in outer: f[part] = 0
    for f in inner: f[part] = 1
    for f, op in rims:
        f[part] = 2
        if op['kind'] == 'mlg': f.material_index = 1
    for f in ends: f[part] = 3
    # checks
    from collections import Counter
    nm = sum(1 for e in bm.edges if not e.is_manifold); bnd = sum(1 for e in bm.edges if e.is_boundary)
    types = Counter(len(f.verts) for f in bm.faces)
    VB = [Vector(p) for p in co.reshape(-1, 3)]; FBF = []
    for k in range(NR-1):
        for j in range(80):
            a = k*81+j; FBF.append((a, a+1, a+82, a+81))
    TB = BVHTree.FromPolygons(VB, FBF)
    def dev(p): q = Vector((abs(p.x), p.y, p.z)); h = TB.find_nearest(q); return h[3] if h[0] is not None else 9.0
    ov_set = set(v for f in outer for v in f.verts)
    dv = [dev(v.co) for v in ov_set]; dfc = [dev(f.calc_center_median()) for f in outer]
    th = [ (v.co-IV[v].co).length for v in ov_set if v not in AX]
    R['thin_verts'] = sum(1 for v in ov_set if th_at(v.co) < TH-1e-4)
    me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
    me.materials.append(FB.data.materials[0]); me.materials.append(bpy.data.materials.get('M_BayPrimer') or FB.data.materials[0])
    C_Q = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(C_Q)
    ob = bpy.data.objects.new(NAME, me); C_Q.objects.link(ob)
    ob['tag'] = TAG
    ob['detail'] = ("Fuselage %s STA %.2f-%.2f as a clean quad shell (exterior pass steps 1%s): sampled from FUS_Body, %d rings x %d "
                    "columns, openings as quad frames on the cutter outlines, 20 mm skin with X reveals (MLG bay: normal) - review only"
                    % ('nose + barrel' if NOSE else 'barrel', YN0, Y1, '-2' if NOSE else '', ni, NJ))
    # outer-only copy for the wire view
    mo = me.copy(); mo.name = NAME+"_Outer"; bo = bmesh.new(); bo.from_mesh(mo); pl = bo.faces.layers.int.get('fq_part')
    bmesh.ops.delete(bo, geom=[f for f in bo.faces if f[pl] != 0], context='FACES'); bo.to_mesh(mo); bo.free()
    oo = bpy.data.objects.new(NAME+"_Outer", mo); C_Q.objects.link(oo)
    # today's skin: same range (outer faces) and the rest (for in-context renders)
    dg = bpy.context.evaluated_depsgraph_get(); oe = FB.evaluated_get(dg); m2 = oe.to_mesh()
    bc = bmesh.new(); bc.from_mesh(m2); oe.to_mesh_clear(); bc.transform(FB.matrix_world)
    be = bc.copy()
    kill = []
    for f in bc.faces:
        c = f.calc_center_median()
        if not (YN0 <= c.y <= Y1) or dev(c) > 0.003 or f.normal.dot(radial(c)) <= 0: kill.append(f)
    bmesh.ops.delete(bc, geom=kill, context='FACES')
    cnt = Counter(min(len(f.verts), 9) for f in bc.faces); mx = max((len(f.verts) for f in bc.faces), default=0)
    m3 = bpy.data.meshes.new("FUSQ_Cur"); bc.to_mesh(m3); bc.free(); m3.materials.append(FB.data.materials[0])
    oc = bpy.data.objects.new("FUSQ_Cur", m3); C_Q.objects.link(oc)
    bmesh.ops.delete(be, geom=[f for f in be.faces if YN0+1e-4 < f.calc_center_median().y < Y1-1e-4], context='FACES')
    m4 = bpy.data.meshes.new("FUSQ_OldEnds"); be.to_mesh(m4); be.free()
    for mm in FB.data.materials: m4.materials.append(mm)
    oend = bpy.data.objects.new("FUSQ_OldEnds", m4); C_Q.objects.link(oend)
    mw = bpy.data.materials.get('M_TrialWire') or bpy.data.materials.new('M_TrialWire'); mw.diffuse_color = (0.02, 0.02, 0.025, 1)
    for src in (oo, oc):
        w = bpy.data.objects.new(src.name.replace('_Outer', '')+"_Wire", src.data.copy()); C_Q.objects.link(w)
        w.data.materials.clear(); w.data.materials.append(mw)
        wm = w.modifiers.new("W", 'WIREFRAME'); wm.thickness = 0.0025; wm.use_replace = True; wm.offset = 1.0
    if not globals().get('KEEP_VISIBLE'):
        C_Q.hide_render = True
        lc = bpy.context.view_layer.layer_collection.children.get(COLL)
        if lc: lc.hide_viewport = True
    bpy.context.view_layer.update()
    R.update(rings=ni, cols=NJ, sigma_lines=ns, verts=len(me.vertices), faces=len(me.polygons), types=dict(types), non_manifold=nm, boundary=bnd,
             outer_faces=len(outer), dev_vert_mm=[round(float(np.mean(dv))*1000, 2), round(float(np.max(dv))*1000, 2)],
             dev_face_mm=[round(float(np.mean(dfc))*1000, 2), round(float(np.percentile(dfc, 99))*1000, 2), round(float(np.max(dfc))*1000, 2)],
             skin_mm=[round(min(th)*1000, 2), round(max(th)*1000, 2)],
             cur_faces=sum(cnt.values()), cur_types={str(k): v for k, v in cnt.items()}, cur_max_ngon=mx,
             blocks={op['name']: dict(cells=op['cells'], loop=op['loop'], fl=op['frame_loops'], fw=op['frame_w_mm'], folded=op['folded'], y=[round(op['by'][0], 3), round(op['by'][1], 3)],
                                      margin_mm=[round((op['ylo']-op['by'][0])*1000), round((op['by'][1]-op['yhi'])*1000)]) for op in OPS},
             t=round(time.time()-T0, 1))
    return R

def install():
    # the author 2026-10-12 (review/ext_barrel_*.jpg): "Save the original as a backup and you're ok to keep the new one".  The shell goes into
    # EXT_Fuselage as FUS_Barrel (exported with the fuselage group); FUS_Body is kept whole underneath and only masked over the barrel
    # range (vertex group QUAD_Replaced + Mask modifier 'QuadReplaced' first in its stack - remove the modifier to get the old skin back).
    # Its solidify rims close the old skin at the barrel ends.  Builders that read FUS_Body over STA 4.90-16.43 must read FUS_Barrel too.
    FB = bpy.data.objects['FUS_Body']; me = bpy.data.objects[NAME].data
    ob = bpy.data.objects.get('FUS_Barrel')
    if ob:
        old = ob.data; ob.data = me
        if old.users == 0: bpy.data.meshes.remove(old)
    else:
        ob = bpy.data.objects.new('FUS_Barrel', me); bpy.data.collections['EXT_Fuselage'].objects.link(ob)
    me.name = 'FUS_Barrel'
    YLO = R.get('YN0', Y0)                                             # v2.3: the nose (step 2) installs with the barrel, from the radome joint
    ob['tag'] = TAG; ob['detail'] = bpy.data.objects[NAME]['detail'].replace(' - review only', ' - installed %s, FUS_Body masked over this range' % time.strftime('%Y-%m-%d'))
    for c in list(ob.users_collection):
        if c.name != 'EXT_Fuselage': c.objects.unlink(ob)
    vg = FB.vertex_groups.get('QUAD_Replaced') or FB.vertex_groups.new(name='QUAD_Replaced')
    vg.remove(list(range(len(FB.data.vertices))))
    vg.add([v.index for v in FB.data.vertices if YLO+1e-5 < v.co.y < Y1-1e-5], 1.0, 'REPLACE')
    md = FB.modifiers.get('QuadReplaced') or FB.modifiers.new('QuadReplaced', 'MASK')
    md.mode = 'VERTEX_GROUP'; md.vertex_group = 'QUAD_Replaced'; md.invert_vertex_group = True
    FB.modifiers.move(FB.modifiers.find('QuadReplaced'), 0)
    FB['quad_replaced'] = 'STA %.2f-%.2f -> FUS_Barrel (build_fusquad.py %s)' % (YLO, Y1, TAG)
    # the review objects are not needed once installed
    for o in [o for o in bpy.data.objects if o.name.startswith('FUSQ_')]:
        m_ = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if m_ and m_.users == 0: bpy.data.meshes.remove(m_)
    kill_coll(COLL); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); fe = FB.evaluated_get(dg)
    ys = [v.co.y for v in fe.data.vertices]
    R['installed'] = dict(barrel=ob.name, verts=len(me.vertices), body_eval_verts=len(fe.data.vertices),
                          body_gap=[round(max([y for y in ys if y < 10.0]), 4), round(min([y for y in ys if y > 10.0]), 4)],
                          body_mods=[(m.name, m.show_viewport, m.show_render) for m in FB.modifiers], range=[YLO, Y1], hidden=[ob.hide_get(), ob.hide_render])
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
FUSQUAD = result
