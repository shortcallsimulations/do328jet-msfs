# Rivet re-draw step D: compose the new FUSELAGE normal map (8K) from the deployed one.
#   rivets = layout rivets confirmed by an old rivet (<= 3 px) or replacing a UV-smeared one (<= 2 px from a smear blob)
#            + old clean rivets the layout does not reproduce (kept where they were)
#   old rivet texels (+1 px) and smear blobs (+2 px) on the outer skin are in-painted from their neighbours, then every rivet is drawn as
#   a DIA mm dome (h = AMP (1 - (d/R)^2)^2, d measured ON THE SKIN through the triangle Jacobian -> round on the model however the UVs
#   are stretched), normals averaged over SxS subsamples per texel, tangent convention of the deployed map (n_xy = -K dh/dpx).
#   python3 riv_d_compose.py <raster prefix> <layout npz> <peaks npz> <deployed NORM png> <out png> <report json> [DIA AMP]
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
Image.MAX_IMAGE_PIXELS = None
PRE, LAY, PKS, NIN, NOUT, REP = sys.argv[1:7]
DIA = float(sys.argv[7]) if len(sys.argv) > 7 else 8.0; AMP = float(sys.argv[8]) if len(sys.argv) > 8 else 0.40
N = 8192; K = 0.97; S = 8; Rm = DIA / 2.0
L = np.load(LAY); Pk = np.load(PKS); SM = np.load(PKS.replace('.npz', '_smask.npy'))
A = np.stack([L['x'], L['y']], 1); B = np.stack([Pk['x'], Pk['y']], 1); st = Pk['streak']; ns = ~st
dA, _ = cKDTree(B).query(A)                                       # layout -> nearest old rivet (any)
dAc, _ = cKDTree(B[ns]).query(A)                                  # layout -> nearest clean old rivet
sm_pts = np.stack(np.nonzero(SM)[::-1], 1).astype(float)
dS_, _ = cKDTree(sm_pts).query(A) if len(sm_pts) else (np.full(len(A), 99.0), None)
use_L = (dAc <= 3) | (dS_ <= 2)
dB, _ = cKDTree(A).query(B)
use_P = ns & (dB > 3)
X = np.concatenate([L['x'][use_L], Pk['x'][use_P]]); Y = np.concatenate([L['y'][use_L], Pk['y'][use_P]])
JX = np.concatenate([L['Jx'][use_L], Pk['Jx'][use_P]]) * 1000.0; JY = np.concatenate([L['Jy'][use_L], Pk['Jy'][use_P]]) * 1000.0   # mm / px
src = np.concatenate([np.full(use_L.sum(), 0), np.full(use_P.sum(), 1)])
rep = dict(layout_used=int(use_L.sum()), layout_dropped=int((~use_L).sum()), layout_smear=int(((dS_ <= 2) & (dAc > 3)).sum()), old_kept=int(use_P.sum()),
           rivets=int(len(X)), dia_mm=DIA, amp=AMP, k=K, subsamples=S)
print(rep, flush=True)
RM = np.asarray(Image.open('/home/claude/do328/fus157/r4/FUSELAGE_skin_rivets_h16.png'))
EM = np.asarray(Image.open('/home/claude/do328/fus157/r4/FUSELAGE_skin_rivets_est_h16.png'))
CL = np.load(PRE + '_class.npy', mmap_mode='r')
NI = np.asarray(Image.open(NIN).convert('RGB')); NO = NI.copy()
sub = (np.arange(S) + 0.5) / S - 0.5; sx, sy = np.meshgrid(sub, sub); sx = sx.ravel(); sy = sy.ravel()
BAND = 512; M = 16; ndone = 0; changed = 0
for y0 in range(0, N, BAND):
    a0, a1 = max(0, y0 - M), min(N, y0 + BAND + M); H = a1 - a0
    cl = np.asarray(CL[a0:a1]); R = (RM[a0:a1].astype(np.float32) / 65535 - 0.5) + (EM[a0:a1].astype(np.float32) / 65535 - 0.5)
    R[cl != 1] = 0
    mask = (ndimage.binary_dilation(R > 0.004, iterations=1) | ndimage.binary_dilation(SM[a0:a1], iterations=2)) & (cl == 1)
    v = NI[a0:a1].astype(np.float32) / 127.5 - 1.0
    if mask.any():
        w = ((~mask) & (cl != 2)).astype(np.float32)
        num = np.stack([ndimage.gaussian_filter(v[..., c] * w, 1.5) for c in range(3)], -1); den = ndimage.gaussian_filter(w, 1.5)
        fill = num / np.maximum(den, 1e-6)[..., None]; v[mask] = fill[mask]
    dev = np.zeros((H, N, 3), np.float32); hit = np.zeros((H, N), bool)
    sel = np.nonzero((Y >= a0 - 8) & (Y < a1 + 8))[0]
    for i in sel:
        jx, jy = JX[i], JY[i]
        G = np.array([[jx @ jx, jx @ jy], [jx @ jy, jy @ jy]]); Gi = np.linalg.inv(G)
        ext = np.sqrt(np.diag(Gi)) * Rm                                   # half extent in px of the dome ellipse
        x0_, x1_ = int(np.floor(X[i] - ext[0])) - 1, int(np.ceil(X[i] + ext[0])) + 1
        yy0, yy1 = int(np.floor(Y[i] - ext[1])) - 1, int(np.ceil(Y[i] + ext[1])) + 1
        for ty in range(max(yy0, a0), min(yy1, a1 - 1) + 1):
            for tx in range(max(x0_, 0), min(x1_, N - 1) + 1):
                if cl[ty - a0, tx] == 2: continue
                dx = tx + sx - X[i]; dy = ty + sy - Y[i]
                wv = np.outer(dx, jx) + np.outer(dy, jy); d2 = (wv * wv).sum(1); q = 1 - d2 / (Rm * Rm); m = q > 0
                if not m.any(): continue
                f = np.where(m, -4 * AMP * q / (Rm * Rm), 0.0)
                gx = f * (wv @ jx); gy = f * (wv @ jy)
                n = np.stack([-K * gx, -K * gy, np.ones_like(gx)], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
                dev[ty - a0, tx] += n.mean(0) - np.array([0, 0, 1.0], np.float32); hit[ty - a0, tx] = True
    out = v + dev; out /= np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-9)
    o8 = np.clip(np.round((out + 1.0) * 127.5), 0, 255).astype(np.uint8)
    upd = mask | hit; r0, r1 = y0 - a0, y0 - a0 + min(BAND, N - y0)
    blk = NO[y0:y0 + (r1 - r0)]; u = upd[r0:r1]; blk[u] = o8[r0:r1][u]; changed += int(u.sum())
    ndone += len(sel); print(y0, len(sel), int(u.sum()), flush=True)
Image.fromarray(NO).save(NOUT, optimize=False)
rep['texels_changed'] = changed; json.dump(rep, open(REP, 'w'), indent=1); print(rep)
