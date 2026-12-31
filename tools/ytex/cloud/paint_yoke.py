# YOKE texture set - cloud paint r1 (2026-11-24; the author: "We can also do a detail and texture pass on the yoke").  No Painter round trip
# (as GSE / GEAR_BAYS): the bitmaps are computed here from the Blender dump (yk_dump.py: world triangles, corner normals, UV_TEX, material,
# object) and written straight as the MSFS maps:
#   ALBD = sRGB base colour x grime;  COMP = R ambient occlusion / G roughness / B metallic;  infinite padding (nearest covered texel).
# Look from the author's cockpit photos (concept only, nothing traced or copied): deep satin navy cast body, glossier royal-blue centre pad
# with fine scratches and chipped border, white / primer chips on worn edges and the hand-held horns, black switch module, knurled dark
# IC / XMT knob, yellow-chromate screws, AP button blue ring, inboard orange button with a red centre, white engraved-paint legends
# DN / UP / TCS + arrow / AP / IC / XMT round the trim module (F/O yoke mirrored in position, text reading normally, arrow inboard).
#   python3 paint_yoke.py <dump.npz> <out dir> [size=4096] [seed=328]
import sys, os, json, time, collections, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import yk_legends as YLEG
import trimesh
Image.MAX_IMAGE_PIXELS = None
T0 = time.time()
DP, OUT = sys.argv[1], sys.argv[2]; S = int(sys.argv[3]) if len(sys.argv) > 3 else 4096; SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 328
os.makedirs(OUT, exist_ok=True)
def log(*a): print('[%5.1f]' % (time.time() - T0), *a, flush=True)
d = np.load(DP); J = json.load(open(DP + '.json'))
OBJ = J['objects']; MAT = J['materials']; MW = {k: np.array(v) for k, v in J['matrix_world'].items()}
P = d['P'].astype(np.float64); NC = d['N'].astype(np.float64); U = d['U'].astype(np.float64); OI = d['OI']; MI = d['MI']; SF = d['SF']
def s2l(c): c = np.asarray(c, np.float64); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
def rgb(*c): return s2l(np.array(c, np.float64) / 255.0)
# ------------------------------------------------------------------ 1. per-vertex convexity (dihedral, 1/m) and per-corner AO
log('tris', len(P), 'set', int(SF.sum()))
key = np.round(P.reshape(-1, 3) / 2e-6).astype(np.int64)
_, vid = np.unique(key, axis=0, return_inverse=True); vid = vid.reshape(-1, 3); NV = vid.max() + 1
fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); fa = np.linalg.norm(fn, axis=1); fn /= np.maximum(fa[:, None], 1e-15); fc = P.mean(1)
E = np.concatenate([vid[:, [0, 1]], vid[:, [1, 2]], vid[:, [2, 0]]]); EF = np.tile(np.arange(len(P)), 3)
Es = np.sort(E, 1); ek = Es[:, 0] * NV + Es[:, 1]; o = np.argsort(ek, kind='stable'); ek, EF2, Es2 = ek[o], EF[o], Es[o]
same = np.nonzero(ek[1:] == ek[:-1])[0]
f1, f2 = EF2[same], EF2[same + 1]; ok = OI[f1] == OI[f2]                         # only within one object
f1, f2, ev = f1[ok], f2[ok], Es2[same][ok]
cosang = np.clip((fn[f1] * fn[f2]).sum(1), -1, 1); ang = np.arccos(cosang)
convex = np.sign(-((fc[f2] - fc[f1]) * fn[f1]).sum(1)); dist = np.maximum(np.linalg.norm(fc[f2] - fc[f1], axis=1), 1e-5)
kap_e = convex * ang / dist
pv = P.reshape(-1, 3); vpos = np.zeros((NV, 3)); vpos[vid.ravel()] = pv
elen = np.linalg.norm(vpos[ev[:, 0]] - vpos[ev[:, 1]], axis=1)
num = np.zeros(NV); den = np.zeros(NV)
for k in (0, 1): np.add.at(num, ev[:, k], kap_e * elen); np.add.at(den, ev[:, k], elen)
KV = num / np.maximum(den, 1e-12)
# r1c: smooth the convexity over the mesh (6 Jacobi passes over edge neighbours) - chips follow edges, not triangle shapes
nb_n = np.zeros(NV); nb_s = np.zeros(NV)
for k in (0, 1): np.add.at(nb_n, ev[:, k], 1.0)
for _ in range(6):
    nb_s[:] = 0
    for k in (0, 1): np.add.at(nb_s, ev[:, k], KV[ev[:, 1 - k]])
    KV = 0.4 * KV + 0.6 * nb_s / np.maximum(nb_n, 1)
log('convexity done', np.percentile(KV, [5, 50, 95, 99]).round(1))
mesh = trimesh.Trimesh(P.reshape(-1, 3), np.arange(len(P) * 3).reshape(-1, 3), process=False); RAY = mesh.ray
rng = np.random.default_rng(SEED)
def ao_points(X, Nn, nray=96, maxd=0.05, off=2.5e-4):
    out = np.zeros(len(X)); ch = max(1, 400000 // nray)
    for i in range(0, len(X), ch):
        x = X[i:i + ch]; n = Nn[i:i + ch]; m = len(x)
        u1 = rng.random((m, nray)); u2 = rng.random((m, nray)); r = np.sqrt(u1); th = 2 * np.pi * u2
        lx, ly, lz = r * np.cos(th), r * np.sin(th), np.sqrt(np.maximum(0, 1 - u1))
        t = np.where(np.abs(n[:, :1]) < 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 1.0, 0]])); t = np.cross(n, t); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.cross(n, t)
        D = lx[..., None] * t[:, None] + ly[..., None] * b[:, None] + lz[..., None] * n[:, None]
        Ogn = np.repeat(x + n * off, nray, 0); Dr = D.reshape(-1, 3)
        hit = RAY.intersects_first(Ogn, Dr); occ = np.zeros(len(hit))
        h = hit >= 0
        if h.any():
            tn = fn[hit[h]]; tp = P[hit[h], 0]; den_ = (tn * Dr[h]).sum(1); den_ = np.where(np.abs(den_) < 1e-9, 1e-9, den_)
            tt = ((tn * (tp - Ogn[h])).sum(1)) / den_
            occ[h] = np.where((tt > 0) & (tt < maxd), (1 - tt / maxd) ** 0.5, 0.0)
        out[i:i + ch] = 1 - occ.reshape(m, nray).mean(1)
    return out
sel_t = np.nonzero(SF)[0]
CP = P[sel_t].reshape(-1, 3); CN = NC[sel_t].reshape(-1, 3); CN /= np.maximum(np.linalg.norm(CN, axis=1)[:, None], 1e-12)
# corner AO: unique (vertex, normal) pairs to avoid recomputing shared smooth corners
ck = np.concatenate([vid[sel_t].reshape(-1, 1), np.round(CN * 50).astype(np.int64)], 1)
_, cu, cinv = np.unique(ck, axis=0, return_index=True, return_inverse=True)
AOc = ao_points(CP[cu], CN[cu])[cinv.ravel()].reshape(-1, 3)
log('AO corners', len(cu), 'mean', round(float(AOc.mean()), 3))
# ------------------------------------------------------------------ 2. rasterise the set's triangles into UV space
TRI = np.full((S, S), -1, np.int32); BA = np.zeros((S, S, 2), np.float32)
UVp = np.stack([U[sel_t, :, 0] * S - 0.5, (1 - U[sel_t, :, 1]) * S - 0.5], -1)        # pixel coords (centre = integer)
for k in range(len(sel_t)):
    a, b, c = UVp[k]
    x0 = int(np.floor(min(a[0], b[0], c[0]))); x1 = int(np.ceil(max(a[0], b[0], c[0]))); y0 = int(np.floor(min(a[1], b[1], c[1]))); y1 = int(np.ceil(max(a[1], b[1], c[1])))
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S - 1), min(y1, S - 1)
    if x1 < x0 or y1 < y0: continue
    yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    den_ = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(den_) < 1e-12: continue
    w0 = ((b[1] - c[1]) * (xx - c[0]) + (c[0] - b[0]) * (yy - c[1])) / den_
    w1 = ((c[1] - a[1]) * (xx - c[0]) + (a[0] - c[0]) * (yy - c[1])) / den_
    w2 = 1 - w0 - w1; e = -1e-4
    m = (w0 >= e) & (w1 >= e) & (w2 >= e)
    if not m.any(): continue
    TRI[yy[m], xx[m]] = k; BA[yy[m], xx[m], 0] = w0[m]; BA[yy[m], xx[m], 1] = w1[m]
COV = TRI >= 0; iy, ix = np.nonzero(COV); iy = iy.astype(np.int32); ix = ix.astype(np.int32); NT = len(iy)
log('raster', NT, 'texels')
NAMES = np.array(MAT); YL, YR = OBJ.index('CKPT_Yoke_L'), OBJ.index('CKPT_Yoke_R')
NAVY = rgb(30, 52, 96); ROYAL = rgb(44, 68, 128); PRIMER = rgb(188, 188, 182); ALU = rgb(168, 170, 172)
OFF = np.arange(len(OBJ))[:, None] * np.array([3.17, 1.93, 2.71])          # each object its own noise pattern (no mirrored wear)
# ---- per-yoke set-up from the triangles: module frame, legend raster, inboard-button axis, pad scratch strokes
SIDE = {}; legrep = {}
for side in (YL, YR):
    sname = OBJ[side]; sg = 1.0 if sname.endswith('_L') else -1.0
    tl = np.nonzero(OI == side)[0]; M = MW[sname]; Mi = np.linalg.inv(M)
    Lc = P[tl].mean(1) @ Mi[:3, :3].T + Mi[:3, 3]; Ln_ = fn[tl] @ M[:3, :3]; mn = NAMES[MI[tl]]
    Lv = P[tl].reshape(-1, 3) @ Mi[:3, :3].T + Mi[:3, 3]
    F = YLEG.frame(Lc, Ln_, mn); A, u0, v0, Wd, Hd = YLEG.raster(F, sg > 0, os.path.join(OUT, 'legend_%s.png' % sname[-1])); PX = YLEG.PX
    MC, ha, hb, tilt, apc, knc = F['MC'], F['ha'], F['hb'], F['tilt'], F['ap'], F['knob']
    kb = mn == 'M_YK_KnobBtn'; kc = Lc[kb].mean(0); kax = Ln_[kb].mean(0); kax /= np.linalg.norm(kax)
    kv = P[tl[kb]].reshape(-1, 3) @ Mi[:3, :3].T + Mi[:3, 3]; rel = kv - kc; kR = float(np.percentile(np.linalg.norm(rel - np.outer(rel @ kax, kax), axis=1), 98))
    pv_ = Lv.reshape(-1, 3, 3)[mn == 'M_CkYokePad'].reshape(-1, 3)[:, [0, 2]]; plo, phi = pv_.min(0), pv_.max(0)
    r2 = np.random.default_rng(SEED + 7 + side); strokes = []
    for _ in range(80):                                                  # r1d: fewer, shorter, fainter
        c0 = plo + r2.random(2) * (phi - plo); ang = r2.normal(0.35, 0.6) if r2.random() < 0.7 else r2.random() * np.pi
        strokes.append((c0, np.array([np.cos(ang), np.sin(ang)]), 0.002 + r2.random() * 0.008, 0.00008 + r2.random() * 0.0001, 0.2 + 0.5 * r2.random()))
    SIDE[side] = dict(A=A, u0=u0, v0=v0, PX=PX, Wd=Wd, Hd=Hd, kc=kc, kax=kax, kR=kR, strokes=strokes)
    legrep[sname] = {'module_centre_uv': MC.round(4).tolist(), 'half_a_b': [round(ha, 4), round(hb, 4)], 'tilt_deg': round(tilt, 1), 'ap_btn': apc.round(4).tolist(),
                     'knob': knc.round(4).tolist(), 'knobbtn_R_mm': round(kR * 1000, 2), 'pad_bbox_xz': [plo.round(4).tolist(), phi.round(4).tolist()]}
log('legends / setup', json.dumps(legrep)[:300])
# ---- noise
def hash3(ix_, iy_, iz_, s):
    h = (ix_ * 73856093) ^ (iy_ * 19349663) ^ (iz_ * 83492791) ^ (s * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177; h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float32) / float(0xFFFFFF)
def vnoise(X, f, s):
    q = X * f; i0 = np.floor(q).astype(np.int64); t = (q - i0).astype(np.float32); t = t * t * (3 - 2 * t); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                r = r + w * hash3(i0[:, 0] + dx, i0[:, 1] + dy, i0[:, 2] + dz, s)
    return r
def fbm(X, f, s, oct=4):
    r = 0; a = 1; tot = 0
    for o_ in range(oct): r = r + a * vnoise(X, f * 2 ** o_, s + o_ * 17); tot += a; a *= 0.5
    return r / tot
alb = np.zeros((S, S, 3), np.uint8); comp = np.zeros((S, S, 3), np.uint8)
ST = collections.Counter(); LEGN = {YL: 0, YR: 0}
CH = 700000
for c0_ in range(0, NT, CH):
    sl_ = slice(c0_, min(NT, c0_ + CH)); y_, x_ = iy[sl_], ix[sl_]; kk = TRI[y_, x_]
    w0 = BA[y_, x_, 0].astype(np.float64); w1 = BA[y_, x_, 1].astype(np.float64); W = np.stack([w0, w1, 1 - w0 - w1], 1)
    gt = sel_t[kk]; n = len(gt)
    POS = (P[gt] * W[..., None]).sum(1); NRM = (NC[gt] * W[..., None]).sum(1); NRM /= np.maximum(np.linalg.norm(NRM, axis=1)[:, None], 1e-12)
    AO = (AOc[kk] * W).sum(1); KAP = (KV[vid[gt]] * W).sum(1); OBJT = OI[gt]; MATT = NAMES[MI[gt]]
    LP = np.zeros_like(POS); LN = np.zeros_like(NRM)
    for i, nm_ in enumerate(OBJ):
        m = OBJT == i
        if m.any(): M = MW[nm_]; Mi = np.linalg.inv(M); LP[m] = POS[m] @ Mi[:3, :3].T + Mi[:3, 3]; LN[m] = NRM[m] @ M[:3, :3]
    X = LP + OFF[OBJT]
    N_low = fbm(X, 18, 1, 3); N_mid = fbm(X, 120, 2, 3); N_fine = vnoise(X, 900, 3); N_chip = fbm(X, 260, 4, 3); N_chip2 = vnoise(X, 700, 5)
    base = np.zeros((n, 3)); rough = np.zeros(n); metal = np.zeros(n)
    is_ = lambda nm: MATT == nm
    yoke = (OBJT == YL) | (OBJT == YR); col = ~yoke
    BODY = is_('M_CkYoke'); PAD = is_('M_CkYokePad'); BLK = is_('M_YK_Black'); SCR = is_('M_YK_Screw'); ROCK = is_('M_YK_Rocker'); KNB = is_('M_YK_KnobBtn'); BLU = is_('M_YK_BtnBlue')
    v = 1 + 0.06 * (N_low - 0.5) + 0.04 * (N_mid - 0.5)
    base[BODY] = NAVY * v[BODY, None]; rough[BODY] = 0.40 + 0.06 * (N_mid[BODY] - 0.5) + 0.04 * (N_fine[BODY] - 0.5) + np.where(col[BODY], 0.04, 0.0)
    gx = np.abs(LP[:, 0]); grip = yoke & BODY & (gx > 0.105) & (LP[:, 2] < 0.10) & (LP[:, 2] > -0.06)
    gw = np.clip((gx - 0.105) / 0.015, 0, 1) * np.clip((0.10 - LP[:, 2]) / 0.02, 0, 1) * (0.6 + 0.4 * N_low)
    rough = np.where(grip, rough - 0.14 * gw, rough); base = np.where(grip[:, None], base * (1 - 0.08 * gw)[:, None], base)
    edge = np.clip((KAP - 110) / 320, 0, 1) ** 1.5; edge = np.where(PAD, np.minimum(edge, 0.55), edge)
    wear = np.clip(edge + gw * grip * 0.35, 0, 1)
    Xw = X + 0.0022 * (np.stack([N_mid, N_low, N_fine], 1) - 0.5)                    # domain warp -> irregular chip outlines
    chipv = fbm(Xw, 380, 4, 3) * 0.8 + N_chip2 * 0.2; thr = 0.81 - 0.22 * wear
    chip = (BODY | PAD) & (chipv > thr) & (wear > 0.05); deep = chip & (chipv > thr + 0.075) & (N_fine > 0.5)
    speck = (BODY | PAD) & yoke & (N_chip2 > 0.994) & (N_mid > 0.6)
    base[PAD] = ROYAL * (1 + 0.05 * (N_low[PAD, None] - 0.5)); rough[PAD] = 0.20 + 0.03 * (N_mid[PAD] - 0.5)
    sc = np.zeros(n)
    for side in (YL, YR):
        ms = PAD & (OBJT == side)
        if not ms.any(): continue
        q = LP[ms][:, [0, 2]]; acc = np.zeros(len(q))
        for c0, dv, L_, w_, it in SIDE[side]['strokes']:
            rel = q - c0; t_ = rel @ dv; dp = np.abs(rel @ np.array([-dv[1], dv[0]]))
            acc = np.maximum(acc, (np.abs(t_ - L_ / 2) < L_ / 2) * np.clip(1 - dp / w_, 0, 1) * it)
        sc[ms] = acc
    scr = PAD & (sc > 0.05)
    base[scr] = base[scr] * (1 - 0.40 * sc[scr, None]) + rgb(120, 132, 165) * 0.40 * sc[scr, None]; rough[scr] += 0.18 * sc[scr]
    base[BLK] = rgb(20, 20, 22) * (1 + 0.1 * (N_mid[BLK, None] - 0.5)); rough[BLK] = 0.52
    bw = BLK & (KAP > 250); base[bw] = rgb(48, 48, 50); rough[bw] = 0.45
    base[ROCK] = rgb(17, 17, 18); rough[ROCK] = 0.6; rw = ROCK & (KAP > 300); base[rw] = rgb(70, 70, 72); rough[rw] = 0.42
    base[SCR] = rgb(178, 152, 92) * (0.9 + 0.2 * N_mid[SCR, None]); metal[SCR] = 1.0; rough[SCR] = 0.38
    base[BLU] = rgb(18, 62, 175); rough[BLU] = 0.3
    LEG = np.zeros(n)
    for side in (YL, YR):
        G = SIDE[side]
        m = KNB & (OBJT == side)
        if m.any():
            rel = LP[m] - G['kc']; rr = np.linalg.norm(rel - np.outer(rel @ G['kax'], G['kax']), axis=1); red = rr < 0.45 * G['kR']
            base[m] = np.where(red[:, None], rgb(125, 10, 6), rgb(228, 88, 8)); rough[m] = np.where(red, 0.3, 0.38)
        mm = (OBJT == side) & BODY & (LN[:, 1] > 0.3) & (LP[:, 1] > -0.005)
        if mm.any():
            uu = (-LP[mm, 0] - G['u0']) / G['PX']; vv = G['Hd'] - (LP[mm, 2] - G['v0']) / G['PX']
            ins = (uu >= 0) & (uu < G['Wd'] - 1) & (vv >= 0) & (vv < G['Hd'] - 1); val = np.zeros(mm.sum())
            if ins.any(): val[ins] = ndimage.map_coordinates(G['A'], [vv[ins], uu[ins]], order=1)
            LEG[np.nonzero(mm)[0]] = val; LEGN[side] += int((val > 0.5).sum())
    lw = LEG * (1 - 0.45 * np.clip((N_chip2 - 0.55) / 0.3, 0, 1) * (N_mid > 0.5))
    base = base * (1 - lw[:, None]) + rgb(226, 226, 220) * lw[:, None]; rough = rough * (1 - lw) + 0.5 * lw
    base[chip] = PRIMER * (0.92 + 0.12 * N_fine[chip, None]); rough[chip] = 0.55
    base[deep] = ALU * (0.9 + 0.15 * N_fine[deep, None]); rough[deep] = 0.42; metal[deep] = 1.0
    sp = speck & ~chip; base[sp] = rgb(190, 192, 196); rough[sp] = 0.5
    rim = (BODY | PAD) & ~chip & (chipv > thr - 0.018) & (wear > 0.05); base[rim] *= 0.82
    ao_eff = np.clip(AO, 0, 1); gm = 1 - 0.30 * (1 - ao_eff) ** 1.4
    foot = col & (POS[:, 2] < 1.70); gm = np.where(foot, gm * (0.9 + 0.1 * N_low), gm)
    base = base * gm[:, None]; rough = np.clip(rough + 0.08 * (1 - ao_eff), 0.05, 1)
    alb[y_, x_] = np.round(l2s(base) * 255).astype(np.uint8)
    comp[y_, x_, 0] = np.round(np.clip(0.15 + 0.85 * ao_eff, 0, 1) * 255).astype(np.uint8)
    comp[y_, x_, 1] = np.round(np.clip(rough, 0, 1) * 255).astype(np.uint8); comp[y_, x_, 2] = np.round(np.clip(metal, 0, 1) * 255).astype(np.uint8)
    ST['chip_body'] += int(chip[BODY].sum()); ST['body'] += int(BODY.sum()); ST['deep'] += int(deep.sum()); ST['ao_sum'] += float(ao_eff.sum())
    log('chunk', c0_, n)
del BA
for side in (YL, YR): legrep[OBJ[side]]['legend_texels'] = LEGN[side]
chip = None
# ------------------------------------------------------------------ 6. write maps (infinite padding)
_, (jy, jx) = ndimage.distance_transform_edt(~COV, return_indices=True)
alb = alb[jy, jx]; comp = comp[jy, jx]
Image.fromarray(alb, 'RGB').save(os.path.join(OUT, 'DO328_YOKE_ALBD.PNG')); Image.fromarray(comp, 'RGB').save(os.path.join(OUT, 'DO328_YOKE_COMP.PNG'))
np.save(os.path.join(OUT, 'cov.npy'), COV)
Image.fromarray(alb).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, 'prev_albd.jpg'), quality=88)
Image.fromarray(comp).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, 'prev_comp.jpg'), quality=88)
rep = {'size': S, 'seed': SEED, 'texels': int(COV.sum()), 'chip_frac_body': ST['chip_body'] / max(ST['body'], 1), 'deep_frac': ST['deep'] / NT, 'ao_mean': ST['ao_sum'] / NT,
       'legends': legrep, 'kap_vertex_pct': np.percentile(KV, [50, 90, 99]).round(1).tolist(), 'albd_mean': (alb[COV].mean(0) / 255).round(4).tolist(),
       'rough_mean': float(comp[COV][:, 1].mean() / 255), 'metal_mean': float(comp[COV][:, 2].mean() / 255), 't': round(time.time() - T0, 1)}
json.dump(rep, open(os.path.join(OUT, 'paint_report.json'), 'w'), indent=1); log('done', json.dumps(rep)[:600])
