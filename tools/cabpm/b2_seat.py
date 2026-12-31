# Cabin batch B2 (seats, S3) r1 geometry core - pure numpy (cloud tests + background Blender).  2026-11-19 night (the author: "continue
# working, I'll see in the morning"); candidate only - nothing deploys without his "Deploy".
#  1. side supports: every M_SeatFrame J-strip (armrest side, 440 v) and plain side bar (wall / box side, 200 v) becomes a solid curved
#     "spoon" plate (same thickness and x position), as the photos: cast side plates from the armrest pivot down and forward under the
#     cushion, ~7 cm tall, big rounded rear-bottom corner.
#  2. headrest roll: the backrest front above the headrest seam (z > 0.89 local) pushed forward up to 30 mm (roll), weighted by how
#     much the vertex faces forward, so the top of the back reads thick and padded.
#  3. rear pocket: the hard box pocket's aft face becomes a soft pouch (bulges aft up to 25 mm, lowest third, elastic lip unchanged).
import numpy as np, math, collections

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
    return comps

def classify(V, F, FM, mats):
    """islands with their main material"""
    comps = components(len(V), F); vm = np.full(len(V), -1)
    for f, mi in zip(F, FM):
        for i in f: vm[i] = mi
    out = []
    for c in comps:
        m = vm[c][vm[c] >= 0]; mat = mats[np.bincount(m).argmax()] if len(m) else None
        P = V[c]; out.append(dict(v=c, n=len(c), mat=mat, mn=P.min(0), mx=P.max(0)))
    return out

def smooth(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- 1. side plates
def rounded_poly(pts, rads, seg=8):
    """polygon with per-corner fillet radii (0 = sharp)"""
    P = np.asarray(pts, float); n = len(P); out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; r = rads[i]
        if r <= 0: out.append(b); continue
        u = (a - b) / np.linalg.norm(a - b); w = (c - b) / np.linalg.norm(c - b)
        ang = math.acos(max(-1, min(1, float(u @ w)))); t = r / math.tan(ang / 2)
        p0 = b + u * t; p1 = b + w * t
        bis = (u + w) / np.linalg.norm(u + w); cen = b + bis * (r / math.sin(ang / 2))
        a0 = math.atan2(*(p0 - cen)[::-1]); a1 = math.atan2(*(p1 - cen)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(seg + 1): aa = a0 + da * k / seg; out.append(cen + r * np.array([math.cos(aa), math.sin(aa)]))
    return np.array(out)

def earclip(P):
    """triangulate a simple polygon (counter-clockwise)"""
    P = np.asarray(P); idx = list(range(len(P))); tris = []
    def area2(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if sum(area2(P[0], P[i], P[i + 1]) for i in range(1, len(P) - 1)) < 0: idx = idx[::-1]
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1; n = len(idx)
        for k in range(n):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % n]
            a, b, c = P[i0], P[i1], P[i2]
            if area2(a, b, c) <= 1e-12: continue
            ok = True
            for j in idx:
                if j in (i0, i1, i2): continue
                p = P[j]
                if area2(a, b, p) >= 0 and area2(b, c, p) >= 0 and area2(c, a, p) >= 0: ok = False; break
            if ok: tris.append((i0, i1, i2)); idx.pop(k); break
        else: break
    if len(idx) == 3: tris.append(tuple(idx))
    return tris

def plate_outline(kind):
    """y-z outline of the side plate in seat-local coords (y aft from the cushion front, z up from the floor)"""
    if kind == 'J':      # armrest side: riser up to the armrest pivot
        pts = [(0.030, 0.258), (0.030, 0.334), (0.330, 0.334), (0.452, 0.420), (0.452, 0.593), (0.492, 0.593), (0.492, 0.350), (0.430, 0.258)]
        rad = [0.004, 0.012, 0.075, 0.03, 0.008, 0.008, 0.10, 0.03]
    else:                # wall / box side: low plate only
        pts = [(0.030, 0.258), (0.030, 0.330), (0.300, 0.330), (0.440, 0.372), (0.440, 0.300), (0.400, 0.258)]
        rad = [0.004, 0.012, 0.06, 0.012, 0.03, 0.03]
    return rounded_poly(pts, rad)

def plate_mesh(x0, x1, kind):
    O = plate_outline(kind); T = earclip(O); n = len(O)
    V = [(x0, y, z) for y, z in O] + [(x1, y, z) for y, z in O]
    F = [(a, c, b) for a, b, c in T] + [(a + n, b + n, c + n) for a, b, c in T]          # outer faces (normals checked in Blender)
    F += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    sharp_ring = list(range(n))
    return np.array(V), F

# ---------------------------------------------------------------- 2. headrest roll / 3. pouch
def headrest_roll(V, N, island, z0=0.89, z1=0.97, d=0.030):
    V = V.copy(); idx = np.array(island)
    for i in idx:
        z = V[i, 2]
        if z <= z0: continue
        w = smooth((z - z0) / (z1 - z0)) * max(0.0, -N[i, 1]) ** 0.7
        if w > 0: V[i, 1] -= d * w
    return V

def pouch(V, N, island, bulge=0.025):
    V = V.copy(); idx = np.array(island); P = V[idx]
    y0, y1 = P[:, 1].min(), P[:, 1].max(); z0, z1 = P[:, 2].min(), P[:, 2].max(); xc = 0.5 * (P[:, 0].min() + P[:, 0].max()); hw = 0.5 * (P[:, 0].max() - P[:, 0].min())
    for i in idx:
        if N[i, 1] < 0.5: continue                                                           # aft face only (faces aft)
        t = (V[i, 2] - z0) / (z1 - z0)
        if t > 0.85: continue                                                                # lip stays
        prof = math.sin(math.pi * min(1.0, t / 0.85)) ** 0.8 * (1.0 - 0.35 * t)               # sag: fullest low
        side = max(0.0, 1.0 - (abs(V[i, 0] - xc) / hw) ** 4)
        V[i, 1] += bulge * prof * side
    return V

def pouch_mesh(P, Nn, nu=18, nv=11):
    """soft literature pouch replacing the hard box pocket (P / Nn = the box island's verts / normals, seat-local).  A lofted sheet:
    sewn to the seat back along the sides and bottom, bulging aft (fullest a third of the way up), its top edge at the old box's top
    (under the unchanged elastic lip)."""
    fr = Nn[:, 1] < -0.5                                     # box front face = against the seat back
    A = np.c_[np.ones(fr.sum()), P[fr, 2]]; a, b = np.linalg.lstsq(A, P[fr, 1], rcond=None)[0]      # y = a + b z on the seat back
    x0, x1 = P[:, 0].min() + 0.004, P[:, 0].max() - 0.004; z0, z1 = P[:, 2].min() + 0.002, P[:, 2].max() - 0.004
    ytop = P[:, 1].max() - (a + b * z1)                       # old box depth at the top (aft face)
    def D(v):                                                 # pouch depth (m) up the pouch
        knots = [(0.0, 0.004), (0.12, 0.022), (0.38, ytop * 0.95), (0.75, ytop * 0.88), (1.0, ytop * 0.9)]
        return float(np.interp(v, [k[0] for k in knots], [k[1] for k in knots]))
    V = []
    for j in range(nv):
        v = j / (nv - 1); z = z0 + (z1 - z0) * v; base = a + b * z + 0.002
        for i in range(nu):
            u = i / (nu - 1); x = x0 + (x1 - x0) * u
            dep = D(v) * (1 - abs(2 * u - 1) ** 4)
            V.append((x, base + dep, z))
    F = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]
    return np.array(V), F
