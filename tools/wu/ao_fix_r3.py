# Wing underside r3: maps r2 + the canoe / aileron-fairing top-edge AO fix (the author 2026-11-18 on the r2 sheet: "do you know what the circled
# black area is").  The deployed WNG COMP R (baked AO, v1.61) has a near-black, texel-stepped band along the top edge of every flap-track
# canoe and aileron fairing where it meets the wing / flap (R 3-40 vs ~170 on the part; the bake looked into the flap slot).
# Fix: on those parts' side faces (|n_sta| < 0.6, so the hidden split end faces stay as they are), within 20 cm of the top edge,
#   R = max(R, floor), floor = 0.9 x the bake's own median-vs-depth curve (1-cm bins over 3-20 cm below the top edge, monotone),
#   extended to the joint as 0.85 -> 1.0 x the 3-4 cm level  -> a smooth contact shadow; texels lighter than the floor untouched.  NORM = r2 unchanged.
#   python3 ao_fix_r3.py <maps r2 dir> <out dir>
import sys, os, json, shutil, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); N = 4096
def binned_max(u, v, step, lo, hi, minn=8):
    """max v per bin of u (top edge of a part as a function of STA), median filtered (as wu_maps)"""
    b = np.arange(lo, hi + step, step); out = np.full(len(b), np.nan)
    k = np.clip(np.round((u - lo) / step).astype(int), 0, len(b) - 1)
    for i in np.unique(k):
        m = k == i
        if m.sum() >= minn: out[i] = v[m].max()
    ok = np.isfinite(out); f = ndimage.median_filter(out[ok], 3) if ok.sum() > 3 else out[ok]
    return lambda q: np.interp(q, b[ok], f)
N = 4096
pre = '/tmp/claude-0/wu/WNG'
tid = np.fromfile(pre + '_tid.i32', np.int32); M = np.load(pre + '_meta.npz'); OBJ = M['OBJ']; objs = [str(x) for x in M['objs']]
pos = np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3); nrm = np.memmap(pre + '_nrm.f32', np.float32, 'r').reshape(-1, 3)
obj = np.full(N * N, -1, np.int32); c = tid >= 0; obj[c] = OBJ[tid[c]]
C = np.asarray(Image.open(os.path.join(SRC, 'DO328_WNG_COMP.PNG')).convert('RGB')).copy(); R = C[..., 0].reshape(-1).astype(np.float64)
rep = {}
for nm in objs:
    if not (nm.startswith('WING_FlapCanoe') or nm.startswith('WING_AilFairing')): continue
    ii = np.nonzero(obj == objs.index(nm))[0]; X = np.asarray(pos[ii], np.float64); Nn = np.asarray(nrm[ii], np.float64)
    side = (np.abs(Nn[:, 1]) < 0.6) & (np.abs(Nn[:, 0]) > 0.45)
    if side.sum() < 50: continue
    u, v = X[:, 1], X[:, 2]
    top = binned_max(u[side], v[side], 0.01, u.min(), u.max())
    d = np.maximum(top(u) - v, 0.0)
    med = float(np.median(R[ii[side]]))
    # the bake's own trend vs depth below the joint (medians of 1-cm bins over 3-20 cm, where it is sane), extended to the joint as
    # 0.85 -> 1.0 x the 3-4 cm level; floor = 0.9 x that curve -> kills the near-black / stray texels, keeps the gradient
    bc = np.arange(0.035, 0.20, 0.01); bm = []
    for b0 in bc:
        m = side & (np.abs(d - b0) < 0.005)
        bm.append(np.median(R[ii[m]]) if m.sum() >= 20 else np.nan)
    bm = np.array(bm); ok = np.isfinite(bm)
    if ok.sum() < 3: continue
    bm = np.maximum.accumulate(np.interp(bc, bc[ok], bm[ok]))          # monotone: never darker further from the joint
    curve = np.interp(d, bc, bm); r0 = bm[0]
    curve = np.where(d < 0.035, r0 * (0.85 + 0.15 * d / 0.035), curve)
    floor = 0.9 * curve
    band = side & (d < 0.20)
    old = R[ii].copy(); new = np.where(band, np.maximum(old, floor), old)
    R[ii] = new
    rep[nm] = {'_band': ii[band], 'median_R': round(med), 'band_texels': int(band.sum()), 'raised': int((new > old + 0.5).sum()),
               'min_R_band_before': int(old[band].min()) if band.any() else None, 'min_R_band_after': int(new[band].min()) if band.any() else None}
# soften the texel steps inside the bands: normalized 0.8-px Gaussian over the part's own texels only (no gutter / neighbour bleed)
BAND = np.zeros(N * N, bool); OWN = obj.copy()
for nm, info in rep.items(): BAND[info.pop('_band')] = True
Rimg = R.reshape(N, N); out = Rimg.copy()
for k in np.unique(OWN[BAND]):
    mk = (OWN == k).reshape(N, N).astype(np.float64)
    num = ndimage.gaussian_filter(Rimg * mk, 0.8); den = ndimage.gaussian_filter(mk, 0.8)
    sel = BAND.reshape(N, N) & (OWN.reshape(N, N) == k)
    out[sel] = num[sel] / np.maximum(den[sel], 1e-6)
R = out.reshape(-1)
C[..., 0] = np.clip(np.round(R.reshape(N, N)), 0, 255).astype(np.uint8)
Image.fromarray(C).save(os.path.join(OUT, 'DO328_WNG_COMP.PNG'))
for f in ('DO328_WNG_NORM.PNG', 'DO328_NAC_NORM.PNG', 'DO328_NAC_COMP.PNG'): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, f))
json.dump(rep, open(os.path.join(OUT, 'ao_fix_r3_report.json'), 'w'), indent=1)
for k, v in rep.items(): print(k, v)
