# Texel -> 3D position raster for the FUSELAGE 8K sheet in a region (outer skin of FUS_Fuselage), from fus157/fus_tex_v157.npz
# (Blender world coords: X = BL +left, Y = STA, Z = WL; UV v up, image row = (1 - v) * N).
import numpy as np
NPZ = '/home/claude/do328/fus157/fus_tex_v157.npz'
def region_raster(side, ylim, zlim, N=8192, pad=0.15, cluster=600):
    z = np.load(NPZ, allow_pickle=True)
    P = z['P'].astype(np.float64); UV = z['UV'].astype(np.float64); part = z['PART']; names = list(z['names'])
    sx = 1 if side == 'L' else -1
    m = part == names.index('FUS_Fuselage'); C = P.mean(1)
    Nn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12
    sel = m & (C[:, 1] > ylim[0] - pad) & (C[:, 1] < ylim[1] + pad) & (C[:, 2] > zlim[0] - pad) & (C[:, 2] < zlim[1] + pad) & (C[:, 0] * sx > 0.3) & (Nn[:, 0] * sx > 0.3)
    if cluster:                                  # keep the main island: drop triangles far (px) from the median UV of the selection
        cu = UV[sel].mean(1) * N; med = np.median(cu, axis=0); far = np.abs(cu - med).max(1) > cluster + 0.5 * np.ptp(cu, axis=0).min()
        idx = np.nonzero(sel)[0]; d = np.linalg.norm(cu - med, axis=1); keep = d < np.percentile(d, 90) * 1.6
        sel = sel.copy(); sel[idx[~keep]] = False
    T = P[sel]; U = UV[sel].copy(); U[..., 0] *= N; U[..., 1] = (1 - U[..., 1]) * N        # pixel coords (col, row)
    c0, r0 = int(np.floor(U[..., 0].min())), int(np.floor(U[..., 1].min())); c1, r1 = int(np.ceil(U[..., 0].max())) + 1, int(np.ceil(U[..., 1].max())) + 1
    H, W = r1 - r0, c1 - c0
    X = np.full((H, W, 3), np.nan, np.float32)
    for t in range(len(T)):
        a, b, c = U[t]
        lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
        cs = np.arange(lo[0], hi[0] + 1); rs = np.arange(lo[1], hi[1] + 1)
        cc, rr = np.meshgrid(cs + 0.5, rs + 0.5)
        v0, v1 = b - a, c - a; d = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(d) < 1e-12: continue
        px, py = cc - a[0], rr - a[1]
        l1 = (px * v1[1] - v1[0] * py) / d; l2 = (v0[0] * py - px * v0[1]) / d; l0 = 1 - l1 - l2
        ins = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        if not ins.any(): continue
        pos = l0[..., None] * T[t, 0] + l1[..., None] * T[t, 1] + l2[..., None] * T[t, 2]
        ri, ci = (rr[ins] - 0.5).astype(int) - r0, (cc[ins] - 0.5).astype(int) - c0
        X[ri, ci] = pos[ins]
    return X, (r0, c0), int(sel.sum())
