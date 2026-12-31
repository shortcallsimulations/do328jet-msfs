# UV checks per set: every loop finite and inside 0..1, flipped UV triangles (vs the 3D facing), texel overlaps (4096: texel centres covered
# by more than one triangle), density per class
import sys, json, numpy as np
sys.path.insert(0, '.')
from wtn_lib import Geo
g = Geo('wtn_geo.npz'); d = np.load(sys.argv[1]); UV = d['UV'].astype(np.float64); N = 4096
R = {}
for s in ('WINGS', 'TAIL', 'NACELLES'):
    objs = [i for i, m in enumerate(g.meta) if m['set'] == s]; P = np.concatenate([np.arange(g.OP[i], g.OP[i + 1]) for i in objs])
    sel = np.isin(g.TP, P); TT = g.TL[sel]; tp = g.TP[sel]; U = UV[TT] * N; X = g.V[g.LV[TT]]
    a3 = 0.5 * np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1)
    f1 = U[:, 1] - U[:, 0]; f2 = U[:, 2] - U[:, 0]; a2 = 0.5 * (f1[:, 0] * f2[:, 1] - f1[:, 1] * f2[:, 0])
    r = {'loops_finite': bool(np.isfinite(UV[np.isin(g.LP, P)]).all()), 'in_0_1': bool(((UV[np.isin(g.LP, P)] >= 0) & (UV[np.isin(g.LP, P)] <= 1)).all())}
    big = a3 > 1e-6
    r['flipped_tris'] = int((a2[big] < 0).sum()); r['flipped_area_m2'] = float(a3[big & (a2 < 0)].sum()); r['zero_uv_tris'] = int((np.abs(a2[big]) < 1e-6).sum())
    # coverage count at texel centres
    cnt = np.zeros((N, N), np.int16)
    Xs = U[:, :, 0] - 0.5; Ys = U[:, :, 1] - 0.5
    x0 = np.clip(np.ceil(Xs.min(1)), 0, N - 1).astype(np.int64); x1 = np.clip(np.floor(Xs.max(1)), 0, N - 1).astype(np.int64)
    y0 = np.clip(np.ceil(Ys.min(1)), 0, N - 1).astype(np.int64); y1 = np.clip(np.floor(Ys.max(1)), 0, N - 1).astype(np.int64)
    nx = np.maximum(x1 - x0 + 1, 0); ny = np.maximum(y1 - y0 + 1, 0); c = nx * ny; ok = c > 0
    idx = np.nonzero(ok)[0]; st = 0; LIM = 5_000_000; owner = np.full((N, N), -1, np.int64); multi = np.zeros((N, N), bool)
    while st < len(idx):
        cc = np.cumsum(c[idx[st:]]); en = st + max(1, int(np.searchsorted(cc, LIM))); s_ = idx[st:en]; st = en
        cs = c[s_]; t = np.repeat(np.arange(len(s_)), cs); off = np.arange(cs.sum()) - np.repeat(np.cumsum(cs) - cs, cs)
        ix = x0[s_][t] + off % nx[s_][t]; iy = y0[s_][t] + off // nx[s_][t]
        ax, ay = Xs[s_, 0][t], Ys[s_, 0][t]; bx, by = Xs[s_, 1][t], Ys[s_, 1][t]; cx, cy = Xs[s_, 2][t], Ys[s_, 2][t]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        w0 = ((by - cy) * (ix - cx) + (cx - bx) * (iy - cy)) / den; w1 = ((cy - ay) * (ix - cx) + (ax - cx) * (iy - cy)) / den; w2 = 1 - w0 - w1
        e = 1e-7; ins = (w0 > e) & (w1 > e) & (w2 > e)
        ix, iy, tt = ix[ins], iy[ins], s_[t[ins]]
        np.add.at(cnt, (iy, ix), 1)
        prev = owner[iy, ix]; diff = (prev >= 0) & (tp[np.maximum(prev, 0)] != tp[tt])
        multi[iy[diff], ix[diff]] = True; owner[iy, ix] = tt
    r['covered_texels'] = int((cnt > 0).sum()); r['overlap_texels'] = int(((cnt > 1)).sum()); r['overlap_texels_diff_poly'] = int(multi.sum())
    op = np.unique(tp[owner[multi]]) if multi.any() else np.zeros(0, np.int64)
    from collections import Counter
    r['overlap_objects'] = Counter(g.names[g.POBJ[p]] for p in op).most_common(12)
    from PIL import Image
    base = np.asarray(Image.open('tex_%s_test.png' % s).convert('RGB')).copy() // 2
    mm = np.flipud(multi)    # texel row 0 = v 0 -> image bottom
    from scipy.ndimage import binary_dilation
    mm = binary_dilation(mm, iterations=3); base[mm] = (255, 255, 0)
    Image.fromarray(base).resize((2048, 2048), Image.BOX).save('ovl_%s.png' % s)
    R[s] = r; print(s, json.dumps(r), flush=True)
json.dump(R, open(sys.argv[1].replace('.npz', '_verify.json'), 'w'), indent=1)
