# Rivet re-draw helpers (2026-11-29, the author: "yes please for the rivets").  Cloud, numpy only.
#  * centres(R): rivet centres (sub-pixel) from the r4 skin rivet height layers (point-sampled Gaussians, sigma 1.3 mm ~ 0.5 px) by a
#    3-point log-parabola fit per axis (exact for a Gaussian)
#  * dome_normals(...): anti-aliased dome normals - every rivet the same smooth head (radius rp px), normals averaged over SxS subsamples
#    per texel (normal filtering, not height filtering), tangent-space convention of the deployed map (n_xy = -k * dh/dpx, fitted k ~ 0.97)
#  * inpaint(N, mask): old rivet texels replaced by the Gaussian-weighted average of the unmasked neighbours (normalised convolution)
import numpy as np
from scipy import ndimage

def centres(R, thr=0.02):
    mx = ndimage.maximum_filter(R, size=3, mode='constant')
    pk = (R == mx) & (R > thr)
    ys, xs = np.nonzero(pk)
    keep = (ys > 0) & (xs > 0) & (ys < R.shape[0] - 1) & (xs < R.shape[1] - 1)
    ys, xs = ys[keep], xs[keep]
    lg = np.log(np.maximum(R, 1e-6))
    def off(a, c, b):
        den = a - 2 * c + b
        return np.where(np.abs(den) > 1e-9, 0.5 * (a - b) / den, 0.0)
    dx = np.clip(off(lg[ys, xs - 1], lg[ys, xs], lg[ys, xs + 1]), -0.5, 0.5)
    dy = np.clip(off(lg[ys - 1, xs], lg[ys, xs], lg[ys + 1, xs]), -0.5, 0.5)
    return np.stack([xs + dx, ys + dy], 1), R[ys, xs]

def dome_normals(shape, C, rp, amp, k=0.97, S=8, x0=0, y0=0):
    """C (n,2) centres in px (image x right, y down) -> (nx, ny, nz) averaged per texel; h(d) = amp (1 - (d/rp)^2)^2"""
    H, W = shape
    acc = np.zeros((H, W, 3)); acc[..., 2] = 0.0
    cnt = np.zeros((H, W))
    sub = (np.arange(S) + 0.5) / S - 0.5
    sx, sy = np.meshgrid(sub, sub)
    R_ = int(np.ceil(rp + 1))
    for cx, cy in C:
        ix, iy = int(np.floor(cx)) - x0, int(np.floor(cy)) - y0
        for ty in range(iy - R_, iy + R_ + 1):
            if ty < 0 or ty >= H: continue
            for tx in range(ix - R_, ix + R_ + 1):
                if tx < 0 or tx >= W: continue
                px = (tx + x0) + sx - cx; py = (ty + y0) + sy - cy      # texel centre at integer coords (as the rasteriser)
                d2 = px * px + py * py; q = 1 - d2 / (rp * rp); m = q > 0
                if not m.any(): continue
                gx = np.where(m, -4 * amp * q * px / (rp * rp), 0.0); gy = np.where(m, -4 * amp * q * py / (rp * rp), 0.0)
                n = np.stack([-k * gx, -k * gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
                acc[ty, tx] += n.reshape(-1, 3).sum(0) - np.array([0, 0, 1.0]) * (S * S)   # deviation from flat
                cnt[ty, tx] = 1
    return acc / (S * S), cnt > 0     # mean deviation from (0,0,1) per texel

def inpaint(N, mask, sig=1.5):
    w = (~mask).astype(float)
    out = N.copy()
    num = np.stack([ndimage.gaussian_filter(N[..., c] * w, sig) for c in range(3)], -1); den = ndimage.gaussian_filter(w, sig)
    fill = num / np.maximum(den, 1e-6)[..., None]
    out[mask] = fill[mask]
    return out

def to_vec(N8):
    v = N8.astype(np.float64) / 127.5 - 1.0; return v
def to_u8(v):
    v = v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
    return np.clip(np.round((v + 1.0) * 127.5), 0, 255).astype(np.uint8)

def streaks(R, thr=0.008, max_area=14, max_ratio=3.0):
    """rivet blobs smeared by stretched skin UVs (window-bottom fans): label (R > thr) components, flag big / elongated ones"""
    lab, n = ndimage.label(R > thr)
    bad = np.zeros(n + 1, bool)
    if n == 0: return np.zeros(R.shape, bool), 0
    idx = np.arange(1, n + 1)
    area = ndimage.sum(np.ones_like(R), lab, idx)
    ys, xs = np.indices(R.shape)
    my = ndimage.mean(ys, lab, idx); mx = ndimage.mean(xs, lab, idx)
    syy = ndimage.mean(ys * ys, lab, idx) - my * my; sxx = ndimage.mean(xs * xs, lab, idx) - mx * mx
    sxy = ndimage.mean(xs * ys, lab, idx) - mx * my
    tr = sxx + syy; det = sxx * syy - sxy * sxy; disc = np.sqrt(np.maximum(tr * tr / 4 - det, 0))
    l1 = tr / 2 + disc; l2 = np.maximum(tr / 2 - disc, 1e-3)
    bad[1:] = (area > max_area) | (np.sqrt(l1 / l2) > max_ratio)
    return bad[lab], int(bad.sum())
