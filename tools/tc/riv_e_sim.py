# Rivet look in the sim, simulated (the author 2026-11-29: "some wavyness in the rivet lines near the nose"): a window of the FUSELAGE normal
# map is re-composed with rivet variants, put through a BC5-style block encoder (MTL_BITMAP_NORMAL: 4x4 blocks, 2 endpoints + 8 levels per
# channel, Z rebuilt in the shader), magnified bilinearly on the skin (riv_model_view.SkinView) and shaded with a low sun.
#   import riv_e_sim as E; E.base(); E.compose(variant) ...
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, '/home/claude/do328/riv')
N = 8192; K = 0.97; S = 8
X0, X1, Y0, Y1 = 520, 900, 560, 1480                        # texture window (LH nose), multiples of 4
def rivets():
    L = np.load('full/layout.npz'); Pk = np.load('full/peaks.npz'); SM = np.load('full/peaks_smask.npy')
    A = np.stack([L['x'], L['y']], 1); B = np.stack([Pk['x'], Pk['y']], 1); ns = ~Pk['streak']
    dAc, _ = cKDTree(B[ns]).query(A); sm_pts = np.stack(np.nonzero(SM)[::-1], 1).astype(float); dS_, _ = cKDTree(sm_pts).query(A)
    use_L = (dAc <= 3) | (dS_ <= 2); dB, _ = cKDTree(A).query(B); use_P = ns & (dB > 3)
    X = np.concatenate([L['x'][use_L], Pk['x'][use_P]]); Y = np.concatenate([L['y'][use_L], Pk['y'][use_P]])
    JX = np.concatenate([L['Jx'][use_L], Pk['Jx'][use_P]]) * 1000.0; JY = np.concatenate([L['Jy'][use_L], Pk['Jy'][use_P]]) * 1000.0
    return X, Y, JX, JY, SM
def base(NI, SM):
    """in-painted window (no rivets), as riv_d_compose"""
    M = 16; a0, a1 = Y0 - M, Y1 + M
    RM = np.asarray(Image.open('/home/claude/do328/fus157/r4/FUSELAGE_skin_rivets_h16.png'))[a0:a1]
    EM = np.asarray(Image.open('/home/claude/do328/fus157/r4/FUSELAGE_skin_rivets_est_h16.png'))[a0:a1]
    CL = np.load('full/fus_class.npy', mmap_mode='r'); cl = np.asarray(CL[a0:a1])
    R = (RM.astype(np.float32) / 65535 - 0.5) + (EM.astype(np.float32) / 65535 - 0.5); R[cl != 1] = 0
    mask = (ndimage.binary_dilation(R > 0.004, iterations=1) | ndimage.binary_dilation(SM[a0:a1], iterations=2)) & (cl == 1)
    v = NI[a0:a1].astype(np.float32) / 127.5 - 1.0
    w = ((~mask) & (cl != 2)).astype(np.float32)
    num = np.stack([ndimage.gaussian_filter(v[..., c] * w, 1.5) for c in range(3)], -1); den = ndimage.gaussian_filter(w, 1.5)
    fill = num / np.maximum(den, 1e-6)[..., None]; v[mask] = fill[mask]
    return v[M:-M, X0:X1], cl[M:-M, X0:X1]
def draw(v, cl, X, Y, JX, JY, prof):
    """add rivet normals into the window; prof = dict(R mm, amp, kind 'dome' | 'dome3' | 'gauss', snap 'none' | 'centre')"""
    H, W = v.shape[:2]; dev = np.zeros((H, W, 3), np.float32)
    sub = (np.arange(S) + 0.5) / S - 0.5; sx, sy = np.meshgrid(sub, sub); sx = sx.ravel(); sy = sy.ravel()
    Rm = prof['R']; AMP = prof['amp']; kind = prof.get('kind', 'dome')
    sel = np.nonzero((X > X0 - 10) & (X < X1 + 10) & (Y > Y0 - 10) & (Y < Y1 + 10))[0]
    for i in sel:
        xc, yc = X[i], Y[i]
        if prof.get('snap') == 'centre': xc, yc = np.round(xc), np.round(yc)
        jx, jy = JX[i], JY[i]; G = np.array([[jx @ jx, jx @ jy], [jx @ jy, jy @ jy]]); Gi = np.linalg.inv(G)
        ext = np.sqrt(np.diag(Gi)) * Rm * (1.6 if kind == 'gauss' else 1.0)
        for ty in range(int(np.floor(yc - ext[1])) - 1, int(np.ceil(yc + ext[1])) + 2):
            for tx in range(int(np.floor(xc - ext[0])) - 1, int(np.ceil(xc + ext[0])) + 2):
                if not (Y0 <= ty < Y1 and X0 <= tx < X1) or cl[ty - Y0, tx - X0] == 2: continue
                dx = tx + sx - xc; dy = ty + sy - yc
                wv = np.outer(dx, jx) + np.outer(dy, jy); d2 = (wv * wv).sum(1)
                if kind == 'gauss':
                    s2 = (Rm / 2.0) ** 2; f = np.where(d2 < (2.2 * Rm) ** 2, -AMP * np.exp(-d2 / (2 * s2)) / s2, 0.0)       # dh/dr / r
                else:
                    q = 1 - d2 / (Rm * Rm); m = q > 0
                    if not m.any(): continue
                    f = np.where(m, (-4 if kind == 'dome' else -6) * AMP * q ** (1 if kind == 'dome' else 2) / (Rm * Rm), 0.0)
                gx = f * (wv @ jx); gy = f * (wv @ jy)
                n = np.stack([-K * gx, -K * gy, np.ones_like(gx)], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
                dev[ty - Y0, tx - X0] += n.mean(0) - np.array([0, 0, 1.0], np.float32)
    out = v + dev; out /= np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-9)
    return np.clip(np.round((out + 1.0) * 127.5), 0, 255).astype(np.uint8)
def bc5(img):
    """BC5-style: R and G per 4x4 block quantised to 8 levels between the block min / max; B rebuilt from R, G."""
    o = img.astype(np.float32).copy(); H, W = o.shape[:2]
    for c in (0, 1):
        ch = o[..., c].reshape(H // 4, 4, W // 4, 4).transpose(0, 2, 1, 3).reshape(H // 4, W // 4, 16)
        lo = ch.min(2, keepdims=True); hi = ch.max(2, keepdims=True); rng = np.maximum(hi - lo, 1e-6)
        q = np.round((ch - lo) / rng * 7) / 7 * rng + lo
        o[..., c] = q.reshape(H // 4, W // 4, 4, 4).transpose(0, 2, 1, 3).reshape(H, W)
    x = o[..., 0] / 127.5 - 1; y = o[..., 1] / 127.5 - 1; z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    o[..., 2] = (z + 1) * 127.5
    return np.clip(np.round(o), 0, 255).astype(np.uint8)
