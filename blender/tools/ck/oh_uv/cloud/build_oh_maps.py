# Texture set 'OH' (overhead panel plates, push-button frames / back plates, Dzus, screws) - procedural maps from the UV build.
# Inputs (from tools/ck/oh_uv): _oh_uv_tris.npz (TEX triangles: UV, world pos, normal, material, panel, hidden), _oh_uv_ctl.json
# (controls + panel frames), _oh_uv_build.json (px/mm), OH_AO_2048.png (Cycles AO bake, 20 mm).
# Outputs: DO328_OH_ALBD.PNG (sRGB) + DO328_OH_COMP.PNG (R AO, G roughness, B metallic) + .xml, debug maps.
# Look (the author 2026-10-22): the darker blue of the reference photos; a little more wear on / around the most-used controls.
#   paint      : navy sRGB BASE (photo median ~ (58,68,92) flash-lit), satin, low-frequency mottling, AO grime
#   wear       : per control usage weight w (table USE) -> zone around the control footprint, stronger on the aft (crew) side;
#                polished / lighter paint, a few thumbnail scratches along the approach direction, rare chips to bare aluminium
#   plate edges: a light rub along the outline, a little more at the corners
#   frames     : satin black; worn top edge on used buttons
#   Dzus/screws: bare metal
# usage: python3 build_oh_maps.py <indir> <ao.png> <outdir> [variant json overrides]
import sys, os, json, re, numpy as np
from PIL import Image
from scipy import ndimage
IND, AOP, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
OV = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
S = 4096; rng = np.random.default_rng(328)
def lin(c): c = np.asarray(c, np.float64) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)
P = dict(BASE=(50, 63, 96), RUB=(74, 84, 110), CHIP=(142, 144, 148), BLACK=(22, 22, 25), FRAME=(30, 30, 33), BACK=(12, 12, 14),
         DZUS=(196, 198, 202), SLOT=(30, 30, 32), SCREW=(200, 201, 204), ROUGH=0.58, WEAR=1.0, LAMBDA_MM=7.0)
P.update(OV)
Z = np.load(os.path.join(IND, '_oh_uv_tris.npz')); CTL = json.load(open(os.path.join(IND, '_oh_uv_ctl.json'))); LOGB = json.load(open(os.path.join(IND, '_oh_uv_build.json')))
TEX = CTL['tex']; PAN = CTL['panels']; MI = {n: i for i, n in enumerate(TEX)}
uv, pos, nrm, mat, obj, hid = Z['uv'], Z['pos'].astype(np.float64), Z['nrm'], Z['mat'], Z['obj'], Z['hid']
# ---------------- rasterise (pixel centres; image row 0 = v 1)
MAT = np.full((S, S), -1, np.int16); OBJ = np.full((S, S), -1, np.int16); HID = np.zeros((S, S), bool)
POS = np.zeros((S, S, 3), np.float32); FRT = np.zeros((S, S), bool)
FN = {k: np.array(v['n']) for k, v in CTL['frames'].items()}
for t in range(len(mat)):
    q = uv[t].astype(np.float64) * S; q[:, 1] = S - q[:, 1]
    x0, y0 = np.floor(q.min(0) - 0.5).astype(int); x1, y1 = np.ceil(q.max(0) + 0.5).astype(int)
    x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, S - 1); y1 = min(y1, S - 1)
    if x1 < x0 or y1 < y0: continue
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    (ax, ay), (bx, by), (cx, cy) = q
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(den) < 1e-12: continue
    l0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den; l1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den; l2 = 1 - l0 - l1
    m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
    if not m.any(): continue
    yy, xx = np.nonzero(m); yy = yy + y0; xx = xx + x0
    MAT[yy, xx] = mat[t]; OBJ[yy, xx] = obj[t]; HID[yy, xx] = hid[t]
    pw = l0[m][:, None] * pos[t, 0] + l1[m][:, None] * pos[t, 1] + l2[m][:, None] * pos[t, 2]; POS[yy, xx] = pw
    if TEX[mat[t]] in ('M_OH_Panel', 'M_OH_PanelBlack') and float(np.dot(nrm[t], FN[PAN[obj[t]]])) > 0.9: FRT[yy, xx] = True
COV = MAT >= 0
print('coverage %.1f %%' % (COV.mean() * 100), 'front plate px', int(FRT.sum()))
# ---------------- per-texel panel-plane coordinates
R_ = np.zeros((S, S), np.float32); A_ = np.zeros((S, S), np.float32); H_ = np.zeros((S, S), np.float32)
FR = {}
for k, pn in enumerate(PAN):
    f = CTL['frames'][pn]; n = np.array(f['n']); aft = np.array(f['aft']); c = np.array(f['c']); rt = np.cross(aft, n)
    FR[pn] = (n, aft, c, rt); m = OBJ == k
    d = POS[m] - c; R_[m] = d @ rt; A_[m] = d @ aft; H_[m] = d @ n
# ---------------- noise (UV space; islands are uniformly scaled)
pxmm = np.median([v['px_per_mm'] for v in LOGB['panels'].values() if v['px_per_mm']]); print('px/mm', pxmm)
def fnoise(sig_mm, seed, aniso=None):
    s = sig_mm * pxmm; rg = np.random.default_rng(seed)
    if aniso is None and s > 6:                      # large scales: make it small and zoom up (gaussian cost)
        f = int(s // 3); n = S // f
        g = ndimage.gaussian_filter(rg.standard_normal((n, n)).astype(np.float32), s / f, mode='wrap')
        g = ndimage.zoom(g, S / n, order=1, mode='grid-wrap', grid_mode=True)[:S, :S]
    else:
        sig = (s, s) if aniso is None else aniso
        g = ndimage.gaussian_filter(rg.standard_normal((S, S)).astype(np.float32), sig, mode='wrap')
    g = g.astype(np.float32); g -= g.mean(); g /= (g.std() + 1e-9); return g
n_big = fnoise(40, 1); n_mid = fnoise(6, 2); n_sm = fnoise(1.2, 3); n_fine = fnoise(0.25, 4)
# scratches: long along 'aft', thin across; UV axis of 'aft' per panel
scr_x = fnoise(0, 5, aniso=(0.35 * pxmm, 5.0 * pxmm)); scr_y = fnoise(0, 6, aniso=(5.0 * pxmm, 0.35 * pxmm))
AX = {}
for k, pn in enumerate(PAN):
    sel = np.nonzero((obj == k) & ~hid & (mat == MI['M_OH_Panel']))[0]
    if len(sel) == 0: AX[k] = 0; continue
    t = sel[np.argmax([np.linalg.norm(np.cross(pos[i, 1] - pos[i, 0], pos[i, 2] - pos[i, 0])) for i in sel])]
    Pm = np.stack([pos[t, 1] - pos[t, 0], pos[t, 2] - pos[t, 0]], 1); U = np.stack([uv[t, 1] - uv[t, 0], uv[t, 2] - uv[t, 0]], 1).astype(np.float64)
    J = U @ np.linalg.pinv(Pm)                     # d uv / d pos
    g = J @ FR[pn][1]; AX[k] = 0 if abs(g[0]) > abs(g[1]) else 1   # 0: aft runs along image x
SCR = np.where(np.isin(OBJ, [k for k, v in AX.items() if v == 1]), scr_y, scr_x)
# ---------------- controls + usage
USE = [(r'_BAT_\d|_GEN_(LH|RH|APU)$|_EXT_DC$', 1.0), (r'APU_MASTER|APU_START|ENG_START', 1.0), (r'_LT_(ANTICOLL|NAV|STROBE|LAND|TAXI|LOGO|WING)', 0.9),
       (r'SIGN_(SEATBELT|NOSMOKING)', 0.9), (r'CALL_CABIN', 0.8), (r'PACK_(LH|RH)|BLEED_(LH|RH|APU)$', 0.8), (r'(ELPMP|JETPMP)_', 0.7),
       (r'PROBES_[12]|WSHLD_[12]', 0.7), (r'HYD_SYS_[AB]', 0.6), (r'ENG_MODE', 0.8), (r'_DIM_|PFD_MFD', 0.55), (r'WIPER', 0.5),
       (r'FIRE_TEST|_TEST_(LH|RH|APU|CARGO)', 0.55), (r'EMG_LIGHTS', 0.6), (r'LT_CKP|LT_ANNUN|LAMPTEST', 0.45), (r'EXT_AC', 0.6), (r'INV_[12]', 0.4),
       (r'ELV_SET', 0.55), (r'TEMP_SEL', 0.6), (r'ENG_AI|AIRFOIL', 0.45), (r'CALL_GND', 0.45), (r'DETECTOR_TEST|CVR_TEST', 0.35),
       (r'RECIRC|FUEL_AUTO|DEICE_CYCLE|XFEED|SELCAL|HYD_STBY|ALT_(LH|RH)$|HORN', 0.3), (r'FAN_|FLOW_MODE|_TIE$|NONESS|DEICE_SINGLE|ALT_BRK', 0.18),
       (r'FIRE_FIRE|SQUIB|CAB_DUMP|OXY_|TRU|MAN_CAB_ALT|AUTO_MAN|_MAN$|CALL_EMG|ERASE', 0.06)]
def usage(n):
    for rx, w in USE:
        if re.search(rx, n): return w
    return 0.15
CT = []
for n, c in CTL['controls'].items():
    if any(s in n for s in ('_Guard', '_Lens', '_Disp', '_Screen', '_Inner', '_Cover', '_Face')): continue
    tok = n.split('_')[1]; pn = 'OH_%s_Panel' % tok
    if pn not in FR: continue
    nn, aft, c0, rt = FR[pn]; cc = np.array(c['c']); hh = np.array(c['h'])
    corners = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * hh + cc
    d = corners - c0; rr = d @ rt; aa = d @ aft; hgt = (cc - c0) @ nn
    if hgt < -0.002 or hgt > 0.06: continue
    CT.append((n, PAN.index(pn), float(((cc - c0) @ rt)), float(((cc - c0) @ aft)), max(0.004, float(rr.max() - rr.min()) / 2), max(0.004, float(aa.max() - aa.min()) / 2), usage(n),
               'toggle' if 'M_OH_Knob' in c['mats'] and '_LT_' in n or 'SIGN_' in n else 'other'))
# fastener centres (Dzus + screws): connected triangle groups -> one head each; per-fastener screwdriver wear FW (the author 10-22:
# "they're the same color as the overhead panel. Maybe a bit more wear on some from a screwdriver head hitting it")
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
frng = np.random.default_rng(77); FC = []; FRAD = []; FW = []; FKIND = []
for mn, rr in (('M_OH_Dzus', 0.0039), ('M_OH_Screw', 0.0021)):
    vv = pos[mat == MI[mn]].reshape(-1, 3)
    if len(vv) == 0: continue
    nt_ = len(vv) // 3; ii = np.arange(nt_) * 3
    pr = np.array(sorted(cKDTree(vv).query_pairs(2e-5)), dtype=np.int64).reshape(-1, 2)
    ea = np.concatenate([ii, ii + 1, pr[:, 0]]); eb = np.concatenate([ii + 1, ii + 2, pr[:, 1]])
    from scipy.sparse import coo_matrix
    ncc, lab = connected_components(coo_matrix((np.ones(len(ea)), (ea, eb)), shape=(len(vv), len(vv))).tocsr(), directed=False)
    for q in range(ncc):
        FC.append(vv[lab == q].mean(0)); FRAD.append(rr); FKIND.append(mn)
        FW.append(float(frng.choice([0.12, 0.35, 0.65, 1.0], p=[0.35, 0.30, 0.20, 0.15])))
FC = np.array(FC); cen = [c for c, kd in zip(FC, FKIND) if kd == 'M_OH_Dzus']
for cc, fw, kd in zip(FC, FW, FKIND):
    k = int(np.argmin([abs((cc - FR[p][2]) @ FR[p][0]) + 10 * (np.linalg.norm(cc - FR[p][2]) > 0.4) for p in PAN])); nn, aft, c0, rt = FR[PAN[k]]
    rr_ = 0.0045 if kd == 'M_OH_Dzus' else 0.0026
    CT.append(('DZUS', k, float((cc - c0) @ rt), float((cc - c0) @ aft), rr_, rr_, 0.10 + 0.30 * fw, 'dzus'))
print('controls', len(CT), 'dzus', len(cen))
W = np.zeros((S, S), np.float32); WB = np.zeros((S, S), np.float32)
LAM = P['LAMBDA_MM'] / 1000.0
for (n, k, cr, ca, rr, ra, w, kind) in CT:
    m = (OBJ == k)
    box = m & (np.abs(R_ - cr) < rr + 4 * LAM) & (np.abs(A_ - ca) < ra + 4 * LAM)
    yy, xx = np.nonzero(box)
    if len(yy) == 0: continue
    dr = R_[yy, xx] - cr; da = A_[yy, xx] - ca; rad = np.sqrt((dr / rr) ** 2 + (da / ra) ** 2)
    ext = np.maximum(0.0, rad - 1.0) * (rr + ra) / 2
    lam = LAM * (0.6 if kind == 'dzus' else 1.0)
    side = da / (np.sqrt(dr ** 2 + da ** 2) + 1e-6)          # +1 aft (crew side)
    bias = (0.85 + 0.15 * side) if kind in ('toggle', 'dzus') else (0.55 + 0.45 * side)
    wj = w * np.exp(-(ext / lam) ** 2) * np.clip(bias, 0.1, 1.0)
    W[yy, xx] = 1 - (1 - W[yy, xx]) * (1 - wj)
    inside = rad <= 1.05
    WB[yy[inside], xx[inside]] = np.maximum(WB[yy[inside], xx[inside]], w)
W *= P['WEAR']; WB *= P['WEAR']
# plate edge distance (front plate islands): distance to the island outline in mm
dist = ndimage.distance_transform_edt(FRT) / pxmm
corner = ndimage.gaussian_filter((dist < 3).astype(np.float32), 2.5 * pxmm)      # high where two edges meet
cb = np.clip((corner - 0.55) / 0.3, 0, 1)
EDGE = np.where(FRT, np.exp(-(dist / 1.2) ** 2) * (0.25 + 0.9 * cb), 0).astype(np.float32)
# ---------------- AO
ao = np.asarray(Image.open(AOP).convert('L').resize((S, S), Image.BILINEAR)).astype(np.float32) / 255.0
# ---------------- compose
base = lin(P['BASE']).astype(np.float32); rub = lin(P['RUB']).astype(np.float32); chip = lin(P['CHIP']).astype(np.float32)
alb = np.zeros((S, S, 3), np.float32); rough = np.full((S, S), 0.6, np.float32); metal = np.zeros((S, S), np.float32)
is_pan = (MAT == MI['M_OH_Panel']) | (MAT == MI['M_OH_PanelBlack'])
pb = np.where((MAT == MI['M_OH_PanelBlack'])[..., None], lin(P['BLACK']).astype(np.float32), base.astype(np.float32)).astype(np.float32)
mott = 1 + 0.035 * n_big + 0.015 * n_mid + 0.012 * n_fine
paint = pb * mott[..., None]
grime = np.clip(1 - ao, 0, 1)
paint *= (1 - 0.18 * grime)[..., None]
Wn = np.clip(W * (0.75 + 0.35 * n_mid) + 0.15 * EDGE * (1 + 0.5 * n_sm), 0, 1)
polish = np.clip(Wn, 0, 1)
paint = paint * (1 - 0.55 * polish[..., None]) + rub * (0.55 * polish[..., None]) * (pb / base)
scr = 0.7 * np.clip((SCR - 1.9) / 1.2, 0, 1) * np.clip(W * 1.3, 0, 1)                      # thumbnail scratches along the approach
paint = paint * (1 - 0.45 * scr[..., None]) + rub * 1.6 * (0.45 * scr[..., None])
chipm = ((W * 1.0 + 0.15 * n_sm + 0.30 * n_fine) > 1.62) | ((EDGE * 1.0 + 0.20 * n_sm + 0.25 * n_fine) > 1.70)
chipm &= FRT
paint = np.where(chipm[..., None], chip * (0.9 + 0.1 * n_fine[..., None]), paint)
r_p = P['ROUGH'] + 0.04 * n_big + 0.03 * n_sm + 0.08 * grime - 0.17 * polish - 0.08 * scr
r_p = np.where(chipm, 0.35, r_p)
alb = np.where(is_pan[..., None], paint, alb); rough = np.where(is_pan, r_p, rough); metal = np.where(is_pan & chipm, 1.0, metal)
# frames (bezel rings): satin black, worn top edge on used buttons
fr_m = MAT == MI['M_OH_Bezel']
fw = np.clip(WB * (0.6 + 0.4 * n_sm), 0, 1)
fcol = lin(P['FRAME']) * (1 + 0.04 * n_mid)[..., None] * (1 + 0.9 * fw)[..., None]
alb = np.where(fr_m[..., None], fcol, alb); rough = np.where(fr_m, 0.52 + 0.03 * n_sm - 0.12 * fw, rough)
bk = MAT == MI['M_OH_Back']
alb = np.where(bk[..., None], lin(P['BACK']), alb); rough = np.where(bk, 0.65, rough)
# fasteners: painted like the panel (photos: navy heads with a bright highlight on the dome), a little glossier; screwdriver wear round
# the slot on some of them (FW): rubbed lighter paint, chips to bare steel
fz = (MAT == MI['M_OH_Dzus']) | (MAT == MI['M_OH_Screw'])
yy, xx = np.nonzero(fz)
dd, jj = cKDTree(FC).query(POS[yy, xx].astype(np.float64))
rn = dd / np.array(FRAD)[jj]; fw = np.array(FW)[jj]
sw = fw * np.exp(-((rn - 0.5) / 0.3) ** 2) * (0.55 + 0.45 * n_sm[yy, xx])
fpaint = pb[yy, xx] * mott[yy, xx, None] * (1 - 0.15 * grime[yy, xx])[:, None]
fpaint = fpaint * (1 - 0.5 * np.clip(sw, 0, 1)[:, None]) + rub * 1.15 * (0.5 * np.clip(sw, 0, 1)[:, None])
fchip = (sw * 1.15 + 0.35 * n_fine[yy, xx] + 0.15 * n_sm[yy, xx]) > 0.95
fpaint = np.where(fchip[:, None], lin((150, 152, 156)).astype(np.float32), fpaint)
alb[yy, xx] = fpaint
rough[yy, xx] = np.where(fchip, 0.32, 0.45 + 0.05 * n_sm[yy, xx] + 0.08 * grime[yy, xx] - 0.1 * np.clip(sw, 0, 1))
metal[yy, xx] = np.where(fchip, 1.0, 0.0)
FCHIP = int(fchip.sum())
m = MAT == MI['M_OH_Slot']; alb = np.where(m[..., None], lin(P['SLOT']), alb); rough = np.where(m, 0.6, rough); metal = np.where(m, 1.0, metal)
alb = np.where(HID[..., None] & COV[..., None] & is_pan[..., None], pb, alb)
rough = np.clip(rough, 0.05, 1.0)
# ---------------- gutter fill (nearest covered texel) + write
_, (iy, ix) = ndimage.distance_transform_edt(~COV, return_indices=True)
alb = alb[iy, ix]; rough = rough[iy, ix]; metal = metal[iy, ix]; aofull = ao
A8 = (srgb(alb) * 255 + 0.5).astype(np.uint8)
C8 = (np.stack([0.5 + 0.5 * aofull, rough, metal], -1) * 255 + 0.5).clip(0, 255).astype(np.uint8)
Image.fromarray(A8).save(os.path.join(OUT, 'DO328_OH_ALBD.PNG')); Image.fromarray(C8).save(os.path.join(OUT, 'DO328_OH_COMP.PNG'))
open(os.path.join(OUT, 'DO328_OH_ALBD.PNG.xml'), 'w', newline='\n').write('<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_DECAL0</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n')
open(os.path.join(OUT, 'DO328_OH_COMP.PNG.xml'), 'w', newline='\n').write('<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_METAL_ROUGH_AO</BitmapSlot>\n\t<ForceNoAlpha>true</ForceNoAlpha>\n</BitmapConfiguration>\n')
dbg = np.zeros((S, S, 3), np.float32); dbg[..., 0] = W; dbg[..., 1] = EDGE; dbg[..., 2] = chipm
Image.fromarray((np.clip(dbg, 0, 1) * 255).astype(np.uint8)).resize((2048, 2048)).save(os.path.join(OUT, '_dbg_wear.png'))
json.dump({'params': {k: v for k, v in P.items()}, 'controls': [(c[0], round(c[6], 2)) for c in CT if c[0] != 'DZUS'], 'dzus': len(cen),
           'coverage_pct': round(float(COV.mean() * 100), 1), 'px_per_mm': float(pxmm), 'chip_px': int(chipm.sum()), 'fasteners': len(FC), 'fastener_chip_px': FCHIP, 'fastener_wear': [round(x, 2) for x in FW]}, open(os.path.join(OUT, '_oh_maps.json'), 'w'), indent=0)
print('OH maps done', OUT)
