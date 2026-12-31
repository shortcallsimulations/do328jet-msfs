# Cabin batch B1 (2026-11-19, the author: "Sidewall + bezels"): geometry core, pure numpy - runs in the cloud tests and in background Blender.
#  - bezel_rework(): each 672-vert bezel (48 sections x 14 rings, quads) keeps rings 0-5 (lip roll + reveal, the shade slot, the tunnel joint)
#    and gets rings 6-13 rebuilt to an EGG outline (wider at the bottom, narrower top, all curves) with a slim raised bead and a smooth funnel.
#  - panel_build(): bay panels without the recessed window bay: flat (ruled) panel per bay, thin joints, rounded top corners, a hole just
#    inside the bezel outline, 6 mm returns at every real edge and hole.
import numpy as np, math, collections

EGG = dict(a0=0.175, e=0.12, b=0.265, vc=-0.020, n=2.3)   # r1 outline (kept for reference; r2 derives the outline from the opening)
# r2 (the author 2026-11-19 on the D-CIRJ same-camera comparison: "slim ring + smaller opening"): opening narrowed to 0.89 at the sides and
# the bottom (top edge / shade slot kept), ring = the opening offset by 30 mm at the sides, 25 mm at the top, 70 mm at the bottom.
OPEN_SU, OPEN_SB = 0.89, 0.89
BORD = dict(side=0.030, top=0.025, bot=0.070)
HOLE_H = 0.002          # panel hole edge = where the bezel stands 2 mm proud of the wall
HOLE_IN = 0.012          # panel hole inset from the bezel outline
RET = 0.006              # panel thickness / return depth
R_TOP = 0.06             # panel top-corner radius
# new rings 6..13: (s = fraction from ring 5 to the egg outline, h = height above the wall surface; None = blend from ring 5)
PROF = [(0.18, 0.45), (0.36, 0.72), (0.54, 0.88), (0.70, 0.97), (0.82, 'c'), (0.91, 0.0055), (0.97, 0.0025), (1.0, -0.004)]
CREST = 0.0065

def egg_pts(N=2000, shrink=0.0, P=EGG):
    t = np.linspace(0, 2 * np.pi, N, endpoint=False); c, s = np.cos(t), np.sin(t)
    a = P['a0'] * (1 - P['e'] * s)
    u = a * np.sign(c) * np.abs(c) ** (2 / P['n']); v = P['vc'] + P['b'] * np.sign(s) * np.abs(s) ** (2 / P['n'])
    pts = np.c_[u, v]
    if shrink:
        d = np.roll(pts, -1, 0) - np.roll(pts, 1, 0); nrm = np.c_[d[:, 1], -d[:, 0]]; nrm /= np.linalg.norm(nrm, axis=1)[:, None]
        cen = pts.mean(0); sgn = np.sign(((pts - cen) * nrm).sum(1))[:, None]; pts = pts - sgn * nrm * shrink
    return pts

def polar_fn(pts, c=(0.0, 0.0)):
    """radius as a function of polar angle about c (outline must be star-shaped from c)"""
    q = pts - np.asarray(c); ang = np.arctan2(q[:, 1], q[:, 0]); r = np.hypot(q[:, 0], q[:, 1]); o = np.argsort(ang)
    ang, r = ang[o], r[o]; ang = np.r_[ang[-1] - 2 * np.pi, ang, ang[0] + 2 * np.pi]; r = np.r_[r[-1], r, r[0]]
    return lambda phi: np.interp((np.asarray(phi) + np.pi) % (2 * np.pi) - np.pi, ang, r)

class Wall:
    """ruled wall X = side * f(Z) (constant along Y); f from samples (z, |x|)"""
    def __init__(self, side, zs, xs):
        o = np.argsort(zs); self.z = np.asarray(zs)[o]; self.x = np.asarray(xs)[o]; self.side = side
    def f(self, z): return np.interp(z, self.z, self.x)
    def df(self, z, h=1e-3): return (self.f(z + h) - self.f(z - h)) / (2 * h)
    def point(self, y, z): return np.array([self.side * self.f(z), y, z])
    def n_out(self, z):
        n = np.array([self.side, 0.0, -float(self.df(z))]); return n / np.linalg.norm(n)
    def hit(self, p, d, t0=-0.2, t1=0.2):
        """t with p + t d on the wall (bisection on g = |x| - f(z))"""
        g = lambda t: self.side * (p[0] + t * d[0]) - self.f(p[2] + t * d[2])
        a, b = t0, t1; ga, gb = g(a), g(b)
        if ga * gb > 0: raise ValueError('no wall hit')
        for _ in range(60):
            m = 0.5 * (a + b); gm = g(m)
            if ga * gm <= 0: b, gb = m, gm
            else: a, ga = m, gm
        return 0.5 * (a + b)

def wall_from_verts(V, side, ymask=None, zbin=0.010, deg=8):
    """front (inboard-most) profile of a ruled wall from its vertices: min |x| per z bin, then a smooth polynomial fit"""
    V = np.asarray(V); V = V[ymask] if ymask is not None else V
    zb = np.round(V[:, 2] / zbin).astype(int); d = collections.defaultdict(lambda: 9.0)
    for k, x in zip(zb, np.abs(V[:, 0])): d[k] = min(d[k], x)
    ks = sorted(d); z = np.array([k * zbin for k in ks]); x = np.array([d[k] for k in ks])
    c = np.polyfit(z - 2.6, x, deg); zz = np.linspace(z.min() - 0.15, z.max() + 0.15, 400)
    w = Wall(side, zz, np.polyval(c, zz - 2.6)); w.fit_resid = float(np.abs(np.polyval(c, z - 2.6) - x).max()); return w

# ---------------------------------------------------------------- bezels
def components(nv, faces):
    adj = [[] for _ in range(nv)]
    for f in faces:
        for i in range(len(f)): a, b = f[i], f[(i + 1) % len(f)]; adj[a].append(b); adj[b].append(a)
    seen = [False] * nv; comps = []
    for s in range(nv):
        if seen[s]: continue
        st = [s]; seen[s] = True; c = []
        while st:
            x = st.pop(); c.append(x)
            for y in adj[x]:
                if not seen[y]: seen[y] = True; st.append(y)
        comps.append(c)
    return comps, adj

def ring_order(comp, faces_c):
    """rings of an annular quad grid: boundary loops -> BFS layers from the inner (smaller) loop"""
    ec = collections.Counter(); eadj = collections.defaultdict(set)
    for f in faces_c:
        for i in range(len(f)):
            e = tuple(sorted((f[i], f[(i + 1) % len(f)]))); ec[e] += 1; eadj[f[i]].add(f[(i + 1) % len(f)]); eadj[f[(i + 1) % len(f)]].add(f[i])
    bverts = set(); badj = collections.defaultdict(list)
    for (a, b), c in ec.items():
        if c == 1: bverts |= {a, b}; badj[a].append(b); badj[b].append(a)
    loops = []; left = set(bverts)
    while left:
        s = left.pop(); loop = [s]; prev = None; cur = s
        while True:
            nx = [x for x in badj[cur] if x != prev][0]
            if nx == s: break
            loop.append(nx); left.discard(nx); prev, cur = cur, nx
        loops.append(loop)
    assert len(loops) == 2, len(loops)
    return loops, eadj

def bezel_rework(V, faces, wall_for, liner_for=None, glass_for=None, clamp_for=None, verbose=False):
    """V: (n,3) world verts of CAB_WinBezels; faces: list; wall_for(centre)->Wall.  Returns new V (copy) + report"""
    V = np.array(V, float); comps, _ = components(len(V), faces)
    fidx = collections.defaultdict(list)
    vcomp = np.empty(len(V), int)
    for ci, c in enumerate(comps): vcomp[c] = ci
    for f in faces: fidx[vcomp[f[0]]].append(f)
    egg = egg_pts(); R_egg = polar_fn(egg); rep = []; FR = {}
    for ci, c in enumerate(comps):
        if len(c) != 672: continue
        P = V[c]; cen = P.mean(0); U, S, Wt = np.linalg.svd(P - cen); n = Wt[2]
        side = 1 if cen[0] > 0 else -1
        if n[0] * side > 0: n = -n                                   # inboard
        ey = np.array([0, 1.0, 0]); ey -= n * ey.dot(n); ey /= np.linalg.norm(ey); ez = np.cross(n, ey)
        if ez[2] < 0: ez = -ez
        loops, eadj = ring_order(c, fidx[ci])
        rad = [np.mean(np.hypot((V[l] - cen) @ ey, (V[l] - cen) @ ez)) for l in loops]
        inner = loops[int(np.argmin(rad))]
        rings = [inner]; seen = set(inner)
        while len(seen) < len(c):
            nxt = []
            for v in rings[-1]:
                cand = [x for x in eadj[v] if x not in seen]
                assert len(cand) == 1, ('ring walk', len(cand)); nxt.append(cand[0])
            seen |= set(nxt); rings.append(nxt)
        assert len(rings) == 14, len(rings)
        W = wall_for(cen)
        # 1) opening: rings 0-5 narrowed in the bezel frame (sides x OPEN_SU, bottom half x OPEN_SB with a smooth blend; top / slot kept)
        for k in range(6):
            for i in rings[k]:
                q = V[i] - cen; u, v, w = q @ ey, q @ ez, q @ n
                if v < 0:
                    t = min(1.0, -v / 0.12); t = t * t * (3 - 2 * t); v = v * (1 - (1 - OPEN_SB) * t)
                V[i] = cen + OPEN_SU * u * ey + v * ez + w * n
        # 2) outline: lip edge (ring 3) offset outward by the border
        R3 = np.array([[(V[i] - cen) @ ey, (V[i] - cen) @ ez] for i in rings[3]])
        oc = np.array([0.0, 0.5 * (R3[:, 1].max() + R3[:, 1].min())])
        tg = np.roll(R3, -1, 0) - np.roll(R3, 1, 0); nr = np.c_[tg[:, 1], -tg[:, 0]]; nr /= np.linalg.norm(nr, axis=1)[:, None]
        nr *= np.sign(((R3 - oc) * nr).sum(1))[:, None]
        sp = (R3[:, 1] - oc[1]) / np.hypot(R3[:, 0], R3[:, 1] - oc[1])
        d = BORD['side'] + (BORD['top'] - BORD['side']) * np.clip(sp, 0, 1) ** 1.5 + (BORD['bot'] - BORD['side']) * np.clip(-sp, 0, 1) ** 1.5
        O = R3 + d[:, None] * nr
        for _ in range(2): O = 0.25 * np.roll(O, 1, 0) + 0.5 * O + 0.25 * np.roll(O, -1, 0)
        def wall_w(u, v):
            base = cen + u * ey + v * ez; return W.hit(base, n)
        # r3 (the author 2026-11-19: "the bezel is actually depth in the sidewall / difference between inner and outer pane"): no raised frame -
        # a recessed REVEAL.  Mouth = the r2 outline flush with the wall (rounded edge + 1.5 mm rim tucked into the panel), then a sill that
        # stays just in front of the lining until the lining's own window cut-out, then the deep wall down to a small seal just in front of
        # the outer glass.  The shade (cylinder ~35 mm behind the wall) now hangs inside the reveal like the real one.
        LN = liner_for(cen) if liner_for else None        # (u, v) -> w of the lining along n, or None inside its cut-out
        CL = bool(clamp_for(cen)) if clamp_for else False  # wall IS the lining (LH exit zone): mouth clamped to the lining cut-out
        GL = glass_for(cen) if glass_for else None        # (u, v) -> w of the outer glass along n
        hole = []; tls = []; Ofin = []
        for j in range(48):
            P = R3[j]; Oj = O[j]; d = Oj - P; L = float(np.hypot(*d)); N = d / L
            pt = lambda t: P + t * d
            # lining cut-out crossing along the section
            tL = None
            if LN is not None:
                for t in np.linspace(1.0, 0.0, 61):
                    if LN(*pt(t)) is None: tL = float(t) + 1.0 / 60; break
            clamped = False
            if CL and tL is not None and tL < 0.999:
                Oj = pt(tL - 1.0 / 60) - 0.003 * N; d = Oj - P; L = float(np.hypot(*d)); N = d / L
                pt = lambda t, P=P, d=d: P + t * d; clamped = True
            if tL is None or tL > 0.97: tL = 0.6 if LN is None else min(tL or 0.6, 0.97)
            if clamped: tL = 0.90
            tls.append(tL)
            wl = (LN(*pt(tL)) if (LN is not None and not clamped) else None)
            if wl is None: wl = wall_w(*pt(tL)) - 0.015
            wg = GL(*P) if GL is not None else None
            if wg is None: wg = wall_w(*P) - 0.088
            w8 = max(wl + 0.003, wg + 0.03)
            spec = []
            spec.append((P + 0.008 * N, wg + 0.004)); spec.append((P + 0.003 * N, wg + 0.008)); spec.append((P, wg + 0.014))
            spec.append((pt(0.04 * tL), wg + 0.019))
            for f in (0.15, 0.32, 0.55, 0.78):                                    # rings 4-7: the deep wall
                t = 0.04 * tL + f * (tL - 0.04 * tL); ww = (wg + 0.019) + (w8 - (wg + 0.019)) * (f ** 0.85)
                spec.append((pt(t), ww))
            spec.append((pt(tL), w8))                                            # ring 8: at the lining cut-out
            for f in (0.40, 0.78):                                               # rings 9-10: sill / rounded mouth edge
                t = tL + f * (1 - tL); wt = wall_w(*pt(t)) + 0.0015
                if clamped:
                    spec.append((pt(t), wt - (0.012 if f < 0.5 else 0.004))); continue
                e = 1 - math.cos((1 - f) * math.pi / 2)                          # 0 at the mouth -> 1 at the cut-out
                spec.append((pt(t), max(wt - (wt - w8) * e, (LN(*pt(t)) or -9) + 0.003 if LN is not None else -9)))
            spec.append((Oj, wall_w(*Oj) + 0.0015))                              # ring 11: mouth edge
            q = Oj + 0.005 * N; spec.append((q, wall_w(*q) + 0.0015))            # ring 12: rim
            q = Oj + 0.011 * N; spec.append((q, wall_w(*q) - 0.003))             # ring 13: tucked into the panel
            for k, ((u, v), w) in enumerate(spec):
                V[rings[k][j]] = cen + u * ey + v * ez + w * n
            hole.append(tuple(Oj + 0.003 * N)); Ofin.append(tuple(Oj))
        rep.append(dict(c=[round(x, 4) for x in cen], n=[round(x, 4) for x in n], side=side,
                        outer_w=round(float(O[:, 0].max() - O[:, 0].min()), 4), outer_h=round(float(O[:, 1].max() - O[:, 1].min()), 4),
                        open_w=round(float(R3[:, 0].max() - R3[:, 0].min()), 4), open_h=round(float(R3[:, 1].max() - R3[:, 1].min()), 4),
                        tL=[round(min(tls), 3), round(max(tls), 3)]))
        FR[(side, round(float(cen[1]), 3))] = (cen, n, ey, ez, np.array(hole), np.array(Ofin) if Ofin else O)
    return V, rep, FR

# ---------------------------------------------------------------- panels
def rounded_rect(y0, y1, z0, z1, round_l, round_r, r=R_TOP, step=0.045, zfix=None):
    """closed boundary (counter-clockwise in y-z) with optional rounded top corners; vertical edges sampled at zfix when given"""
    def seg(a, b, n=None):
        L = np.hypot(*(np.subtract(b, a))); n = n or max(1, int(math.ceil(L / step)))
        return [tuple(np.add(a, np.multiply(np.subtract(b, a), i / n))) for i in range(n)]
    pts = []
    pts += seg((y0, z0), (y1, z0))                                                   # bottom, left -> right
    zt_r = z1 - (r if round_r else 0)
    if zfix is not None and not round_r: pts += [(y1, z) for z in zfix if z0 <= z < z1]
    else: pts += seg((y1, z0), (y1, zt_r))
    if round_r: pts += [(y1 - r + r * math.cos(a), zt_r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, 9)[:-1]]
    yl = y0 + (r if round_l else 0); yr = y1 - (r if round_r else 0)
    pts += seg((yr, z1), (yl, z1))
    zt_l = z1 - (r if round_l else 0)
    if round_l: pts += [(y0 + r + r * math.cos(a), zt_l + r * math.sin(a)) for a in np.linspace(math.pi / 2, math.pi, 9)[:-1]]
    if zfix is not None and not round_l: pts += [(y0, z) for z in sorted(zfix, reverse=True) if z0 < z <= z1]
    else: pts += seg((y0, zt_l), (y0, z0))
    out = []
    for p in pts:
        if not out or np.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-6: out.append(p)
    if np.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-6: out.pop()
    return out

def ring_mesh(B, hole_fn, c, K=5):
    """quad rings between boundary B (list of (y,z)) and the hole (polar fn about c)"""
    B = np.asarray(B); q = B - c; phi = np.arctan2(q[:, 1], q[:, 0]); rh = hole_fn(phi)
    H = np.c_[c[0] + rh * np.cos(phi), c[1] + rh * np.sin(phi)]
    ts = [(k / K) ** 1.35 for k in range(K + 1)]
    rows = [H + t * (B - H) for t in ts]                 # row 0 = hole, row K = boundary
    N = len(B); verts = np.vstack(rows); faces = []
    for k in range(K):
        for i in range(N):
            a = k * N + i; b = k * N + (i + 1) % N; faces.append((a, b, b + N, a + N))
    return verts, faces, (0, N), (K * N, N)              # hole ring / boundary ring index ranges

def grid_rect(y0, y1, z0, z1, zfix_right=None, step=0.045):
    ny = max(1, int(math.ceil((y1 - y0) / step)))
    zs = sorted(set([z for z in (zfix_right or []) if z0 - 1e-9 <= z <= z1 + 1e-9] + [z0, z1])) if zfix_right else list(np.linspace(z0, z1, max(2, int(math.ceil((z1 - z0) / step)) + 1)))
    ys = list(np.linspace(y0, y1, ny + 1)); verts = [(y, z) for z in zs for y in ys]; faces = []
    for j in range(len(zs) - 1):
        for i in range(ny):
            a = j * (ny + 1) + i; faces.append((a, a + 1, a + ny + 2, a + ny + 1))
    return np.asarray(verts), faces

def build_side_panels(domains, wall, frames):
    """domains: dicts y0,y1,z0,z1,round_l,round_r,zfix,win (list of bezel centre y) or kind='notch' (+ notch params).
    frames: {round(yc,3): (cen, n, ey, ez)} from bezel_rework.  Returns verts3d, faces, face_kind ('F' front / 'R' return)"""
    allv = []; allf = []; kind = []
    def add(vs, fs, k):
        base = len(allv); allv.extend([tuple(v) for v in vs]); allf.extend([tuple(base + i for i in f) for f in fs]); kind.extend([k] * len(fs)); return base
    for D in domains:
        y0, y1, z0, z1 = D['y0'], D['y1'], D['z0'], D['z1']
        if D.get('kind') == 'notch':
            ny0, ny1, nz = D['ny0'], D['ny1'], D['nz']
            parts = [grid_rect(y0, ny0, nz, z1), grid_rect(y0, y1, z0, nz, zfix_right=[z for z in D['zfix'] if z <= nz + 1e-9]), grid_rect(ny1, y1, nz, z1, zfix_right=[z for z in D['zfix'] if z >= nz - 1e-9])]
            outline = [((y0, z0), (y1, z0), (0, -1)), ((y0, z0), (y0, z1), (-1, 0)), ((y0, z1), (ny0, z1), (0, 1)), ((ny0, z1), (ny0, nz), (1, 0)),
                       ((ny0, nz), (ny1, nz), (0, 1)), ((ny1, nz), (ny1, z1), (-1, 0)), ((ny1, z1), (y1, z1), (0, 1))]
            for vs, fs in parts:
                P = np.array([wall.point(y, z) for y, z in vs]); add(P, fs, 'F')
            for (a, b, aw) in outline:
                L = np.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, int(math.ceil(L / 0.045)))
                pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
                _returns(add, wall, pts, closed=False, away=lambda i, aw=aw: aw)
            continue
        assert len(D['win']) == 1
        yc = D['win'][0]; cen, n, ey, ez, hole_uv, _ = frames[round(yc, 3)]
        H3 = []
        for u, v in hole_uv:
            base = cen + u * ey + v * ez; t = wall.hit(base, n); H3.append(base + t * n)
        H3 = np.array(H3); c = np.array([yc, float(np.mean(H3[:, 2]))])
        hole_fn = polar_fn(H3[:, 1:3], c)
        B = rounded_rect(y0, y1, z0, z1, D['round_l'], D['round_r'], zfix=D.get('zfix'))
        vs, fs, (h0, hn), (b0, bn) = ring_mesh(B, hole_fn, c)
        P = np.array([wall.point(y, z) for y, z in vs]); base = add(P, fs, 'F')
        # hole return (closed loop)
        _returns(add, wall, [tuple(vs[h0 + i]) for i in range(hn)], closed=True, away=-1)
        # outer returns, skipping split edges
        Bl = [tuple(vs[b0 + i]) for i in range(bn)]
        splits = [y for y, flag in ((y0, D['round_l']), (y1, D['round_r'])) if not flag and D.get('zfix') is not None]
        isplit = [any(abs(Bl[i][0] - s) < 1e-7 and abs(Bl[(i + 1) % bn][0] - s) < 1e-7 for s in splits) for i in range(bn)]
        if not any(isplit): _returns(add, wall, Bl, closed=True)
        else:
            st = (isplit.index(True) + 1) % bn; run = []
            for k in range(bn):
                i = (st + k) % bn
                if isplit[i]:
                    if len(run) > 1: _returns(add, wall, run, closed=False)
                    run = []
                else:
                    if not run: run.append(Bl[i])
                    run.append(Bl[(i + 1) % bn])
            if len(run) > 1: _returns(add, wall, run, closed=False)
    V = np.array(allv); return V, allf, kind

def _returns(add, wall, pts, closed, away=+1):
    pts = list(pts); m = len(pts)
    F3 = np.array([wall.point(y, z) for y, z in pts]); R3 = np.array([F3[i] + RET * wall.n_out(pts[i][1]) for i in range(m)])
    vs = np.vstack([F3, R3]); fs = []
    for i in range(m if closed else m - 1):
        j = (i + 1) % m
        dy, dz = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
        want = np.array(away(i) if callable(away) else (away * dz, -away * dy))     # CCW outer loop: right-hand normal
        f = (i, j, m + j, m + i)
        nrm = np.cross(vs[f[1]] - vs[f[0]], vs[f[3]] - vs[f[0]])
        if nrm[1] * want[0] + nrm[2] * want[1] < 0: f = f[::-1]
        fs.append(f)
    add(vs, fs, 'R')

def merge_verts(V, faces, tol=1e-6):
    key = {}; remap = np.empty(len(V), int); out = []
    q = np.round(np.asarray(V) / tol).astype(np.int64)
    for i, k in enumerate(map(tuple, q)):
        if k in key: remap[i] = key[k]
        else: key[k] = len(out); remap[i] = key[k]; out.append(V[i])
    F = []; kept = []
    for fi, f in enumerate(faces):
        g = [int(remap[i]) for i in f]; g2 = [x for k, x in enumerate(g) if x != g[k - 1]]
        if len(set(g2)) >= 3: F.append(tuple(g2)); kept.append(fi)
    return np.array(out), F, kept

def orient_front(V, F, kind, wall):
    """front faces must face inboard (against the wall's outward normal)"""
    out = []; nflip = 0
    for f, k in zip(F, kind):
        if k == 'F':
            P = V[list(f)]; nrm = np.cross(P[1] - P[0], P[2] - P[0]) if len(f) == 3 else np.cross(P[2] - P[0], P[3] - P[1])
            if nrm @ wall.n_out(P[:, 2].mean()) > 0: f = tuple(f[::-1]); nflip += 1
        out.append(f)
    return out, nflip

def mkdomains(side):
    z1 = 3.184 if side > 0 else 3.152; z0 = 2.06
    zf = [round(z, 6) for z in np.linspace(z0, z1, 26)]; D = []
    def P(y0, y1, w, rl=True, rr=True, zfix=None): D.append(dict(y0=y0, y1=y1, z0=z0, z1=z1, round_l=rl, round_r=rr, zfix=zfix, win=[w]))
    if side > 0:
        P(6.040, 7.002, 6.608); P(7.005, 7.792, 7.399); P(7.795, 8.582, 8.188); P(8.585, 9.386, 8.979)
        P(9.389, 10.0585, 9.796, True, False, zf); P(10.0585, 10.768, 10.321, False, True, zf)
        P(13.423, 14.354, 13.982); P(14.357, 15.300, 14.729)
    else:
        zfn = sorted(set(zf + [2.195]))
        D.append(dict(kind='notch', y0=5.022, y1=5.80, z0=z0, z1=z1, ny0=5.16, ny1=5.74, nz=2.195, zfix=zfn))
        P(5.80, 7.002, 6.608, False, True, zfn)
        P(7.005, 7.792, 7.399); P(7.795, 8.582, 8.188); P(8.585, 9.386, 8.979)
        P(9.389, 10.0585, 9.796, True, False, zf); P(10.0585, 10.768, 10.321, False, True, zf)
        P(10.771, 11.6275, 11.218); P(11.6305, 12.449, 12.04); P(12.452, 13.33, 12.861)
    return D
