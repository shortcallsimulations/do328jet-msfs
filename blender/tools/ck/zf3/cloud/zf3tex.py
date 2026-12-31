"""zf3: hatch-outline texture clean-up helpers (cloud).  UV_TEX triangles from Blender (v up), images row 0 = top (v = 1)."""
import numpy as np
from scipy.spatial import cKDTree

def raster_tris(T, X, W, H, pad=0.0):
    """T (n,3,2) uv, X (n,3,3) xyz -> dict texel_index -> xyz (texel centres inside each triangle; pad in texels)"""
    out_idx = []; out_xyz = []
    for t, x in zip(T, X):
        px = t[:, 0] * W; py = (1.0 - t[:, 1]) * H                      # texel space (continuous), centres at k+0.5
        x0 = int(np.floor(px.min() - pad)); x1 = int(np.ceil(px.max() + pad)); y0 = int(np.floor(py.min() - pad)); y1 = int(np.ceil(py.max() + pad))
        x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, W - 1); y1 = min(y1, H - 1)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        gx = gx.ravel(); gy = gy.ravel()
        a = np.array([px[0], py[0]]); b = np.array([px[1], py[1]]); c = np.array([px[2], py[2]])
        v0 = b - a; v1 = c - a; d00 = v0 @ v0; d01 = v0 @ v1; d11 = v1 @ v1; den = d00 * d11 - d01 * d01
        if abs(den) < 1e-12: continue
        v2x = gx - a[0]; v2y = gy - a[1]
        d20 = v2x * v0[0] + v2y * v0[1]; d21 = v2x * v1[0] + v2y * v1[1]
        l1 = (d11 * d20 - d01 * d21) / den; l2 = (d00 * d21 - d01 * d20) / den; l0 = 1 - l1 - l2
        if pad > 0:
            # conservative: accept texels whose centre is within pad texels of the triangle (barycentric slack scaled by edge lengths)
            s = pad / max(np.sqrt(min(d00, d11)), 1e-6)
            m = (l0 >= -s) & (l1 >= -s) & (l2 >= -s)
        else:
            m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
        if not m.any(): continue
        L = np.stack([l0[m], l1[m], l2[m]], 1)
        xyz = L @ x
        idx = (gy[m] - 0.5).astype(np.int64) * W + (gx[m] - 0.5).astype(np.int64)
        out_idx.append(idx); out_xyz.append(xyz)
    if not out_idx: return np.zeros(0, np.int64), np.zeros((0, 3))
    return np.concatenate(out_idx), np.concatenate(out_xyz)

def texel_dist(idx, xyz, bnd):
    """unique texels -> min 3D distance (m) to the boundary points"""
    kd = cKDTree(bnd); d, _ = kd.query(xyz)
    order = np.lexsort((d, idx)); idx = idx[order]; d = d[order]
    u, first = np.unique(idx, return_index=True)
    return u, d[first]

def occupancy(Tall, W, H):
    from PIL import Image, ImageDraw
    im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
    P = np.empty_like(Tall); P[..., 0] = Tall[..., 0] * W; P[..., 1] = (1 - Tall[..., 1]) * H
    for t in P: dr.polygon([tuple(t[0]), tuple(t[1]), tuple(t[2])], fill=255)
    return np.asarray(im) > 0
