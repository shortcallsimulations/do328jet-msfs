# Exterior photo-match audit (CLOUD, private): rank boundary offsets (pa_match.py *_pts.npz) into candidate squawks.
# Boundary classes: 'sil' = against the background; 'occ' = our part in FRONT of its neighbour by a depth jump (ray-cast 3D points,
# pa_render r2 *_bx.npz) = a true contour; 'feat' = coplanar outline (window, door, light) - only kept when the photo edge is found
# for >= 85 % of it with a tight spread.  Boundaries of a part BEHIND its neighbour are skipped (the contour belongs to the front part).
# Grid cells of one object / class / sign that touch are merged; score = |offset mm| x sqrt(points).  PRIVATE crops for checking.
#   python3 pa_rank.py <pts dir> <bx dir> <cams dir> <ids.json> <centers json> <out dir> name ...
import sys, os, json, math, numpy as np, cv2
PD, BD, CD, IDJ, CENJ, OD = sys.argv[1:7]; NAMES = sys.argv[7:]; os.makedirs(OD, exist_ok=True)
IDS = {int(k): v['o'] for k, v in json.load(open(IDJ)).items()}
CEN = {k: v['center'] for k, v in json.load(open(CENJ))['objects'].items()}
SKIP = ('GSE_', 'BAKE_', 'INT_', 'CKPT_', 'CAB_', 'OH_', 'PED_', 'BAG_', 'LAV_')
ALL = []
for name in NAMES:
    P = np.load(os.path.join(PD, name + '_pts.npz')); ys, xs, idv, oth, nx, ny, t = (P[k] for k in ('ys', 'xs', 'idv', 'oth', 'nx', 'ny', 't'))
    cam = json.load(open(os.path.join(CD, 'cam_%s.json' % name))); Rm = np.array(cam['R']); C = np.array(cam['C']); f = cam['f']
    B = np.load(os.path.join(BD, name + '_bx.npz')); z = np.full((cam['H'], cam['W']), np.nan, np.float32)
    ok = np.isfinite(B['X'][:, 0]); z[B['v'][ok], B['u'][ok]] = (B['X'][ok] - C) @ Rm[2]
    zo = z[ys, xs]
    zn = np.full(len(ys), np.nan, np.float32)
    for st in (1, 2, 3):
        qy = np.clip(np.rint(ys + ny * st).astype(int), 0, cam['H'] - 1); qx = np.clip(np.rint(xs + nx * st).astype(int), 0, cam['W'] - 1)
        zz = z[qy, qx]; m = np.isnan(zn) & np.isfinite(zz); zn[m] = zz[m]
    cls = np.full(len(ys), 'skip', object); cls[oth == 0] = 'sil'
    part = oth != 0; jump = np.maximum(0.05, 0.02 * np.nan_to_num(zo, nan=10))
    cls[part & (zn - zo > jump)] = 'occ'; cls[part & (np.abs(zn - zo) <= jump)] = 'feat'
    mmpp = np.array([(max(float(Rm[2] @ (np.array(CEN[IDS.get(int(k), '')]) - C)), 0.05) if IDS.get(int(k), '') in CEN else np.nan) for k in idv]) / f * 1000
    mmpp = np.where(np.isfinite(zo), np.maximum(zo, 0.05) / f * 1000, mmpp)
    G = max(24, int(cam['W'] / 60)); cells = {}
    for i in range(len(ys)):
        if cls[i] == 'skip': continue
        o = IDS.get(int(idv[i]), '?')
        if o.startswith(SKIP): continue
        cells.setdefault((o, cls[i], int(ys[i] // G), int(xs[i] // G)), []).append(i)
    rows = []
    for (o, c, cy, cx), ix in cells.items():
        ix = np.array(ix); tt = t[ix]; okk = ~np.isnan(tt)
        if len(ix) < 8 or okk.sum() < 6: continue
        mt = float(np.median(tt[okk])); iqr = float(np.subtract(*np.percentile(tt[okk], [75, 25]))); mf = float(okk.mean())
        if c == 'feat' and (mf < 0.85 or iqr > max(1.5, 0.3 * abs(mt))): continue
        if c != 'feat' and (mf < 0.6 or iqr > max(2.5, 0.5 * abs(mt))): continue
        rows.append({'obj': o, 'cls': c, 'cell': (cx, cy), 'n': len(ix), 'mf': mf, 't': mt, 'mm': mt * float(np.nanmedian(mmpp[ix])),
                     'xy': (float(np.median(xs[ix])), float(np.median(ys[ix]))), 'nd': (float(np.mean(nx[ix])), float(np.mean(ny[ix])))})
    cand = [r for r in rows if abs(r['t']) >= 3.0 and abs(r['mm']) >= 15]
    key = {}
    for i, r in enumerate(cand): key.setdefault((r['obj'], r['cls'], int(np.sign(r['t']))), []).append(i)
    for (o, c, sg), ix in key.items():
        left = set(ix)
        while left:
            st = [left.pop()]; grp = list(st)
            while st:
                i = st.pop()
                for j in list(left):
                    if max(abs(cand[i]['cell'][0] - cand[j]['cell'][0]), abs(cand[i]['cell'][1] - cand[j]['cell'][1])) <= 1:
                        left.remove(j); st.append(j); grp.append(j)
            cs = [cand[i] for i in grp]; n = sum(r['n'] for r in cs); w = [r['n'] for r in cs]
            tpx = float(np.average([r['t'] for r in cs], weights=w)); mm = float(np.average([r['mm'] for r in cs], weights=w))
            xs_ = [r['xy'][0] for r in cs]; ys_ = [r['xy'][1] for r in cs]
            ALL.append({'shot': name, 'obj': o, 'cls': c, 'sign': sg, 'n': n, 'cells': len(cs), 't_px': round(tpx, 1), 't_mm': round(mm, 1),
                        'xy': [round(float(np.mean(xs_))), round(float(np.mean(ys_)))], 'bbox': [min(xs_) - G, min(ys_) - G, max(xs_) + G, max(ys_) + G],
                        'ndir': [round(float(np.average([r['nd'][0] for r in cs], weights=w)), 2), round(float(np.average([r['nd'][1] for r in cs], weights=w)), 2)],
                        'score': round(abs(mm) * math.sqrt(n) / 10 * (1.0 if c != 'feat' else 0.7), 1)})
ALL.sort(key=lambda a: -a['score'])
for i, a in enumerate(ALL): a['k'] = i
json.dump(ALL, open(os.path.join(OD, 'cands.json'), 'w'), indent=0)
ov = {}
tiles = []
for a in ALL[:int(os.environ.get('NTOP', 48))]:
    if a['shot'] not in ov: ov[a['shot']] = cv2.imread(os.path.join(PD, a['shot'] + '_PRIV_ov.jpg'))
    im = ov[a['shot']]; H, W = im.shape[:2]; x0, y0, x1, y1 = a['bbox']; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    s = max(x1 - x0, y1 - y0, 140) * 1.4; x0, x1 = int(max(cx - s / 2, 0)), int(min(cx + s / 2, W)); y0, y1 = int(max(cy - s / 2, 0)), int(min(cy + s / 2, H))
    c = im[y0:y1, x0:x1]; sc = 400 / max(c.shape[0], c.shape[1]); c = cv2.resize(c, (int(c.shape[1] * sc), int(c.shape[0] * sc)), interpolation=cv2.INTER_NEAREST)
    t = np.zeros((440, 400, 3), np.uint8); t[:c.shape[0], :c.shape[1]] = c
    cv2.putText(t, '%d %s %s' % (a['k'], a['shot'], a['obj'][:28]), (4, 418), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1)
    cv2.putText(t, '%s %+.1fpx %+.0fmm n%d' % (a['cls'], a['t_px'], a['t_mm'], a['n']), (4, 435), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (200, 200, 255), 1)
    tiles.append(t)
for p in range(0, len(tiles), 12):
    T = tiles[p:p + 12]; rows = [np.hstack(T[r:r + 4] + [np.zeros((440, 400, 3), np.uint8)] * (4 - len(T[r:r + 4]))) for r in range(0, len(T), 4)]
    cv2.imwrite(os.path.join(OD, 'PRIV_crops_%02d.jpg' % (p // 12)), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
from collections import Counter
print(len(ALL), 'candidates', Counter(a['cls'] for a in ALL))
for a in ALL[:60]: print(a['k'], a['shot'], a['obj'], a['cls'], a['t_px'], a['t_mm'], a['n'], a['cells'], a['xy'], a['score'])
