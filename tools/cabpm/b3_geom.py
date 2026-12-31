# Cabin batch B3 (LH overwing Type III exit) r1 geometry helpers - pure numpy, reuses b1_geom (Wall, ring_mesh, rounded_rect, _returns).
# 2026-11-20 night (the author: "you can do b4 as well when you're done"); candidate only - nothing deploys without his "Deploy".
import numpy as np, math
import b1_geom as G

def rrect_all(y0, y1, z0, z1, r, step=0.03, seg=8):
    """closed CCW (y-z) outline, all four corners rounded"""
    out = []
    for (cy, cz, a0) in ((y1 - r, z0 + r, -90), (y1 - r, z1 - r, 0), (y0 + r, z1 - r, 90), (y0 + r, z0 + r, 180)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg); out.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    # densify the straight runs
    P = []
    for i in range(len(out)):
        a, b = np.array(out[i]), np.array(out[(i + 1) % len(out)]); L = np.linalg.norm(b - a); n = max(1, int(math.ceil(L / step)))
        for k in range(n): P.append(tuple(a + (b - a) * k / n))
    Q = [P[0]]
    for p in P[1:]:
        if np.hypot(p[0] - Q[-1][0], p[1] - Q[-1][1]) > 1e-6: Q.append(p)
    return Q

def polar_outline(pts, c, nb=96, smooth_k=2):
    """outermost radius per angle bin about c (gaps interpolated, circular smoothing) -> polar fn"""
    q = np.asarray(pts) - np.asarray(c); ang = np.arctan2(q[:, 1], q[:, 0]); r = np.hypot(q[:, 0], q[:, 1])
    b = ((ang + np.pi) / (2 * np.pi) * nb).astype(int) % nb; R = np.full(nb, np.nan)
    for i in range(nb):
        m = b == i
        if m.any(): R[i] = r[m].max()
    idx = np.arange(nb); ok = ~np.isnan(R)
    R = np.interp(idx, np.r_[idx[ok] - nb, idx[ok], idx[ok] + nb], np.r_[R[ok], R[ok], R[ok]])
    for _ in range(smooth_k): R = (np.roll(R, 1) + 2 * R + np.roll(R, -1)) / 4
    A = -np.pi + (idx + 0.5) * 2 * np.pi / nb
    pts2 = np.c_[c[0] + R * np.cos(A), c[1] + R * np.sin(A)]
    return G.polar_fn(pts2, c), pts2

def offset_loop(L, d):
    """offset a closed y-z loop outward by d (negative = inward)"""
    L = np.asarray(L); t = np.roll(L, -1, 0) - np.roll(L, 1, 0); n = np.c_[t[:, 1], -t[:, 0]]; n /= np.linalg.norm(n, axis=1)[:, None]
    n *= np.sign(((L - L.mean(0)) * n).sum(1))[:, None]; return L + d * n

def ring_panel(add, wall, B, hole_fn, c, hole_depth, outer_returns=True, K=5):
    """flat (wall-following) panel between outline B and a hole (polar fn about c); hole return depth per point = hole_depth(y, z)"""
    vs, fs, (h0, hn), (b0, bn) = G.ring_mesh(B, hole_fn, c, K)
    P = np.array([wall.point(y, z) for y, z in vs]); add(P, fs, 'F')
    H = [tuple(vs[h0 + i]) for i in range(hn)]
    F3 = np.array([wall.point(y, z) for y, z in H]); R3 = np.array([F3[i] + hole_depth(*H[i]) * wall.n_out(H[i][1]) for i in range(hn)])
    rf = []
    for i in range(hn):
        j = (i + 1) % hn; rf.append((i, j, hn + j, hn + i))
    add(np.vstack([F3, R3]), rf, 'R')
    if outer_returns: G._returns(add, wall, [tuple(vs[b0 + i]) for i in range(bn)], closed=True)
    return vs

def hole_cut(B, holes, step=0.02):
    """panel with several holes: returns (verts2d, faces) by a regular grid clipped to B minus the holes (cells whose centre is inside
    B and outside every hole), then each hole boundary is handled by ring meshes in the caller.  Kept simple: used for none."""
    raise NotImplementedError
