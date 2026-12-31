# per-object summary of silhouette / occluding-contour offsets across shots (cloud, private data -> numbers only)
import sys, os, json, numpy as np
PD, BD, CD, IDJ = sys.argv[1:5]; NAMES = sys.argv[5:]
IDS = {int(k): v['o'] for k, v in json.load(open(IDJ)).items()}
SKIP = ('GSE_', 'BAKE_', 'INT_', 'CKPT_', 'CAB_', 'OH_', 'PED_', 'BAG_', 'LAV_')
AGG = {}
for name in NAMES:
    P = np.load(os.path.join(PD, name + '_pts.npz')); ys, xs, idv, oth, nx, ny, t = (P[k] for k in ('ys', 'xs', 'idv', 'oth', 'nx', 'ny', 't'))
    cam = json.load(open(os.path.join(CD, 'cam_%s.json' % name))); Rm = np.array(cam['R']); C = np.array(cam['C']); f = cam['f']; H, W = cam['H'], cam['W']
    B = np.load(os.path.join(BD, name + '_bx.npz')); z = np.full((H, W), np.nan, np.float32); ok = np.isfinite(B['X'][:, 0]); z[B['v'][ok], B['u'][ok]] = (B['X'][ok] - C) @ Rm[2]
    zo = z[ys, xs]; zn = np.full(len(ys), np.nan, np.float32)
    for st in (1, 2, 3):
        qy = np.clip(np.rint(ys + ny * st).astype(int), 0, H - 1); qx = np.clip(np.rint(xs + nx * st).astype(int), 0, W - 1); zz = z[qy, qx]; m = np.isnan(zn) & np.isfinite(zz); zn[m] = zz[m]
    jump = np.maximum(0.05, 0.02 * np.nan_to_num(zo, nan=10)); cont = (oth == 0) | ((oth != 0) & (zn - zo > jump))
    mm = t * np.maximum(np.nan_to_num(zo, nan=np.nanmedian(zo)), 0.05) / f * 1000
    for k in np.unique(idv[cont]):
        o = IDS.get(int(k), '?')
        if o.startswith(SKIP): continue
        s = cont & (idv == k); tt = t[s]; okk = ~np.isnan(tt)
        if okk.sum() < 15: continue
        a = AGG.setdefault(o, {})
        a[name] = {'n': int(s.sum()), 'mf': round(float(okk.mean()), 2), 'med_px': round(float(np.median(tt[okk])), 1), 'med_mm': round(float(np.median(mm[s][okk])), 0),
                   'p_out3': round(float((tt[okk] > 3).mean()), 2), 'p_in3': round(float((tt[okk] < -3).mean()), 2)}
json.dump(AGG, open('agg.json', 'w'), indent=0)
rows = []
for o, d in AGG.items():
    big = [(n, v) for n, v in d.items() if max(v['p_out3'], v['p_in3']) >= 0.35 and v['n'] >= 30]
    if big: rows.append((sum(max(v['p_out3'], v['p_in3']) * np.sqrt(v['n']) for n, v in big), o, d))
rows.sort(key=lambda r: -r[0])
for sc, o, d in rows[:70]:
    print('%-28s %5.1f ' % (o, sc) + ' | '.join('%s n%d mf%.2f med%+.1fpx %+dmm out%.2f in%.2f' % (n, v['n'], v['mf'], v['med_px'], v['med_mm'], v['p_out3'], v['p_in3']) for n, v in d.items()))
