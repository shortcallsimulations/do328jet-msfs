# Fan-blade unwrap r1, step 5 (cloud): carry the shipped ENGINE paint over to the new fan UVs, so the new layout can ship with today's
# look before the Painter fan repaint.  For every texel of a new fan island: triangle + barycentrics -> the same point's OLD UV_TEX
# (ENG_Fan_L's shipped layout) -> bilinear sample of the shipped map.  r1c: blade texels take the per-channel MEDIAN over all 44 shipped
# blades (22 per fan, L and R: each was painted / baked on its own small islands, and blade 0 alone carried AO specks the others don't);
# hub / spinner / tip parts read ENG_Fan_L.  Islands are then grown 3 px into their margin.  Every other texel (incl. the old, now
# unused fan islands) is unchanged.
#   python3 fan_tex_transfer.py in/fan_uv_dump.npz isl.npz fan_plan_r1.npz <in dir> <out dir>
import sys, os, subprocess, numpy as np
from PIL import Image
from scipy import ndimage
DUMP, ISLF, PLAN, IND, OUTD = sys.argv[1:6]; os.makedirs(OUTD, exist_ok=True)
Z = np.load(DUMP); I = np.load(ISLF); P = np.load(PLAN)
lv, ls, lt = Z['L_lv'], Z['L_ls'], Z['L_lt']; old = Z['L_uv'].astype(np.float64); oldR = Z['R_uv'].astype(np.float64); new = P['uv'].astype(np.float64)
# blade-0 loop -> its 22 copies (blade order), from the unwrap's copy map (blade k loop -> blade 0 loop)
cs, cd = I['copy_src'], I['copy_dst']; lpoly = np.repeat(np.arange(len(ls)), lt)
grp = {}
for s_, d_ in zip(cs, cd): grp.setdefault(int(d_), []).append(int(s_))
for d_ in grp: grp[d_] = [d_] + sorted(grp[d_], key=lambda l: (lpoly[l], l))
polys = np.unique(np.concatenate([I['P_' + str(n)] for n in I['names']]))      # source polygons (blade 0, hub, tips)
TL = []
for p in polys:
    for k in range(1, lt[p] - 1): TL.append((ls[p], ls[p] + k, ls[p] + k + 1))
TL = np.array(TL); N = 4096
tmp = '/tmp/claude-0/fan_tt.f32'; new[TL].astype(np.float32).reshape(-1, 6).tofile(tmp)
subprocess.run(['./trimask', str(N), tmp, str(len(TL)), tmp + '.tid'], check=True)
tid = np.fromfile(tmp + '.tid', np.int32).reshape(N, N); cov = tid >= 0
ry, rx = np.nonzero(cov); t = tid[ry, rx]
px = rx + 0.5; py = ry + 0.5
A = new[TL[t, 0]]; B = new[TL[t, 1]]; Cc = new[TL[t, 2]]
ax, ay = A[:, 0] * N, (1 - A[:, 1]) * N; bx, by = B[:, 0] * N, (1 - B[:, 1]) * N; cx, cy = Cc[:, 0] * N, (1 - Cc[:, 1]) * N
den = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
w0 = ((bx - px) * (cy - py) - (by - py) * (cx - px)) / den; w1 = ((cx - px) * (ay - py) - (cy - py) * (ax - px)) / den; w2 = 1 - w0 - w1
OU = w0[:, None] * old[TL[t, 0]] + w1[:, None] * old[TL[t, 1]] + w2[:, None] * old[TL[t, 2]]
sx = OU[:, 0] * N - 0.5; sy = (1 - OU[:, 1]) * N - 0.5
# blade texels: the 44 shipped blades' UVs for the same point
isb = np.array([int(TL[k, 0]) in grp for k in range(len(TL))])[t]
G = {}
for k in np.unique(t[isb]):
    G[k] = np.array([grp[int(TL[k, c])] for c in range(3)])            # (3, 22) loops, blade-ordered
bt = np.nonzero(isb)[0]
GL = np.stack([G[k] for k in t[bt]])                                    # (nb, 3, 22)
BU = []
for src in (old, oldR):
    BU.append(w0[bt, None, None] * src[GL[:, 0]] + w1[bt, None, None] * src[GL[:, 1]] + w2[bt, None, None] * src[GL[:, 2]])   # (nb, 22, 2)
BU = np.concatenate(BU, 1)                                              # (nb, 44, 2)
bsx = BU[..., 0] * N - 0.5; bsy = (1 - BU[..., 1]) * N - 0.5
print('blade texels', len(bt), 'samples each', BU.shape[1], flush=True)
def bilinear(img, x, y):
    x0 = np.clip(np.floor(x).astype(int), 0, N - 2); y0 = np.clip(np.floor(y).astype(int), 0, N - 2); fx = np.clip(x - x0, 0, 1)[:, None]; fy = np.clip(y - y0, 0, 1)[:, None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
idx = ndimage.distance_transform_edt(~cov, return_distances=False, return_indices=True); dist = ndimage.distance_transform_edt(~cov)
grow = (~cov) & (dist <= 3.0)
rep = {}
for name in ('DO328_ENG_ALBD.PNG', 'DO328_ENG_COMP.PNG'):
    im = Image.open(os.path.join(IND, name)); mode = im.mode; a = np.asarray(im).copy(); assert a.shape[:2] == (N, N)
    src = a.astype(np.float64)
    if 'ALBD' in name:            # filter in linear light
        s2l = lambda c: np.where(c <= 0.04045 * 255, c / 255 / 12.92, ((c / 255 + 0.055) / 1.055) ** 2.4)
        l2s = lambda c: np.round(255 * np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055))
        srcl = s2l(src[..., :3]); lin = bilinear(srcl, sx, sy)
        for c0 in range(0, len(bt), 200000):
            cc = bt[c0:c0 + 200000]; xs, ys = bsx[c0:c0 + 200000].ravel(), bsy[c0:c0 + 200000].ravel()
            lin[cc] = np.median(bilinear(srcl, xs, ys).reshape(len(cc), -1, 3), 1)
        del srcl
        val = l2s(lin); out = a.copy(); out[ry, rx, :3] = np.clip(val, 0, 255).astype(np.uint8)
        if a.shape[-1] == 4: out[ry, rx, 3] = np.clip(np.round(bilinear(src[..., 3:4], sx, sy))[:, 0], 0, 255).astype(np.uint8)
    else:
        val = bilinear(src, sx, sy)
        for c0 in range(0, len(bt), 200000):
            cc = bt[c0:c0 + 200000]; xs, ys = bsx[c0:c0 + 200000].ravel(), bsy[c0:c0 + 200000].ravel()
            val[cc] = np.median(bilinear(src, xs, ys).reshape(len(cc), -1, src.shape[-1]), 1)
        out = a.copy(); out[ry, rx] = np.clip(np.round(val), 0, 255).astype(np.uint8)
    gy, gx = np.nonzero(grow); out[gy, gx] = out[idx[0][gy, gx], idx[1][gy, gx]]
    Image.fromarray(out, mode).save(os.path.join(OUTD, name), compress_level=6)
    rep[name] = dict(mode=mode, texels_new=int(cov.sum()), grown=int(grow.sum()), changed=int((out != a).any(-1).sum()))
print(rep)
np.save(os.path.join(OUTD, 'cov_new.npy'), cov)
