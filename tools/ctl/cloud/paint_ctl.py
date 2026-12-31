# CONTROLS texture set - cloud paint r1g (2026-11-25; the author: "Go for all three" - rudder pedals, column boots, yoke switch parts).
# Same machinery as tools\ytex\cloud\paint_yoke.py (dump -> rasterised UV -> per-texel position / normal, embree AO, smoothed dihedral
# convexity, value noise) and the same MSFS maps: ALBD = sRGB base x grime; COMP = R AO / G roughness / B metallic; infinite padding.
# Looks (photo 'cockpit mx' for the pedals / boots, the yoke photos for the switches; concept only):
#   pedal pads: satin black, fine anti-slip grit over the front face (rougher), polished / greyed where the soles rest (ball of the foot,
#   upper half = toe brakes) and along the bottom edge, light scuffs; edges rubbed to dark metal.  Toe-brake roll: chrome, circumferential
#   scratches, a little dirt underneath.  Hubs: brass with tarnish.  Column boots: black rubber, dust in the folds and on the floor flange,
#   scuffs; clamp ring dark grey metal; screws zinc.  Yoke trim rocker: dark grey stippled grip with a dimple on each key, worn shiny top
#   edges; frame black; TCS black rubber, worn top; AP DISC glossy red, finger-worn centre.
#   python3 paint_ctl.py <dump.npz> <out dir> [size=2048] [seed=328]
import sys, os, json, time, collections, numpy as np
from PIL import Image
from scipy import ndimage
import trimesh
Image.MAX_IMAGE_PIXELS = None
T0 = time.time()
DP, OUT = sys.argv[1], sys.argv[2]; S = int(sys.argv[3]) if len(sys.argv) > 3 else 2048; SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 328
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
NAMES = np.array(MAT); ONAMES = np.array(OBJ)
OFF = np.arange(len(OBJ))[:, None] * np.array([3.17, 1.93, 2.71])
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
alb = np.zeros((S, S, 3), np.uint8); comp = np.zeros((S, S, 3), np.uint8); ST = collections.Counter()
# dimple centres of the trim rocker keys: the two M_YK_Rocker key tops of each CKPT_YK_TRIM (local), from the triangles
DIMP = {}
for i, nm_ in enumerate(OBJ):
    if not nm_.startswith('CKPT_YK_TRIM'): continue
    t = np.nonzero((OI == i) & (NAMES[MI] == 'M_YK_Rocker'))[0]
    if not len(t): continue
    M = MW[nm_]; Mi = np.linalg.inv(M); C = P[t].mean(1) @ Mi[:3, :3].T + Mi[:3, 3]; A = np.linalg.norm(np.cross(P[t, 1] - P[t, 0], P[t, 2] - P[t, 0]), axis=1)
    ax = int(np.argmax(C.max(0) - C.min(0))); med = np.median(C[:, ax]); cs = []
    for side in (C[:, ax] < med, C[:, ax] >= med):
        if side.any(): cs.append((C[side] * A[side, None]).sum(0) / A[side].sum())
    DIMP[i] = np.array(cs); log('trim keys', nm_, np.round(DIMP[i], 4).tolist())
# r1e: hub side of each pedal (pedal-local x sign of its CKPT_PedalArm hub) - the screw sits next to the hub, the toe wear away from it
HUBSIGN = np.ones(len(OBJ))
for i, nm_ in enumerate(OBJ):
    if not nm_.startswith('CKPT_Pedal_') or ('CKPT_PedalArm_' + nm_[-2:]) not in OBJ: continue
    j = OBJ.index('CKPT_PedalArm_' + nm_[-2:]); Mi = np.linalg.inv(MW[nm_]); t = np.nonzero(OI == j)[0]
    HUBSIGN[i] = np.sign((P[t].reshape(-1, 3) @ Mi[:3, :3].T + Mi[:3, 3])[:, 0].mean()); log('hub side', nm_, HUBSIGN[i])
CH = 700000
for c0_ in range(0, NT, CH):
    sl_ = slice(c0_, min(NT, c0_ + CH)); y_, x_ = iy[sl_], ix[sl_]; kk = TRI[y_, x_]
    w0 = BA[y_, x_, 0].astype(np.float64); w1 = BA[y_, x_, 1].astype(np.float64); W = np.stack([w0, w1, 1 - w0 - w1], 1)
    gt = sel_t[kk]; n = len(gt)
    POS = (P[gt] * W[..., None]).sum(1); NRM = (NC[gt] * W[..., None]).sum(1); NRM /= np.maximum(np.linalg.norm(NRM, axis=1)[:, None], 1e-12)
    AO = (AOc[kk] * W).sum(1); KAP = (KV[vid[gt]] * W).sum(1); OBJT = OI[gt]; MATT = NAMES[MI[gt]]; ON = ONAMES[OBJT]
    LP = np.zeros_like(POS); LN = np.zeros_like(NRM)
    for i, nm_ in enumerate(OBJ):
        m = OBJT == i
        if m.any(): M = MW[nm_]; Mi = np.linalg.inv(M); LP[m] = POS[m] @ Mi[:3, :3].T + Mi[:3, 3]; LN[m] = NRM[m] @ M[:3, :3]
    X = LP + OFF[OBJT]
    N_low = fbm(X, 25, 1, 3); N_mid = fbm(X, 160, 2, 3); N_fine = vnoise(X, 1400, 3); N_grit = vnoise(X, 3500, 7); N_sc = fbm(X * np.array([1, 12, 12]), 300, 9, 2)
    N_wear = fbm(X, 70, 21, 4); N_wf = fbm(X * np.array([1.0, 1.0, 2.5]), 380, 23, 3)
    base = np.zeros((n, 3)); rough = np.full(n, 0.5); metal = np.zeros(n)
    is_ = lambda nm: MATT == nm; obj = lambda pre: np.char.startswith(ON.astype(str), pre)
    edge = np.clip((KAP - 150) / 450, 0, 1)
    # ---- pedal pads
    PAD = is_('M_PedalPad'); ROLL = obj('CKPT_Pedal_') & is_('M_CkMetal'); HUB = is_('M_PedalBrass')
    if PAD.any():
        # r1e (the author's pedal photos 2026-11-25, concept only): GLOSSY black painted plate, no separate grip field; dusty / rubbed mottled toe
        # wear high on the face away from the hub, light scuff haze where the sole rests, side rims rubbed to bright metal.
        lp = LP[PAD]; ln = LN[PAD]; front = ln[:, 1] > 0.35                     # foot side faces aft (+y local)
        zf = np.clip((lp[:, 2] - 0.02) / 0.17, 0, 1); xs = lp[:, 0] / 0.0575; hs = HUBSIGN[OBJT[PAD]]
        b = rgb(14, 14, 15) * (1 + 0.06 * (N_low[PAD, None] - 0.5)); r_ = 0.20 + 0.06 * (N_mid[PAD] - 0.5)
        g = front * np.exp(-((zf - 0.80) / 0.15) ** 2 - ((xs + hs * 0.35) / 0.5) ** 2)
        mot = np.clip((0.55 * N_wear[PAD] + 0.45 * N_wf[PAD] - 0.42) / 0.2, 0, 1); wt = np.clip(g * 1.3, 0, 1) * (0.30 + 0.70 * mot)   # r1f finer
        b = b * (1 - 0.55 * wt[:, None]) + rgb(118, 116, 110) * 0.55 * wt[:, None]; r_ = r_ + 0.40 * wt
        hz = front * np.exp(-((zf - 0.45) / 0.25) ** 2) * np.clip((N_sc[PAD] - 0.6) / 0.25, 0, 1) * 0.35
        b = b * (1 - hz[:, None]) + rgb(60, 60, 62) * hz[:, None]; r_ = r_ + 0.2 * hz
        e = edge[PAD] * (0.5 + 0.5 * (N_mid[PAD] > 0.4)); b = b * (1 - e[:, None]) + rgb(150, 152, 156) * e[:, None]; m_ = 0.9 * e; r_ = r_ * (1 - e) + 0.3 * e
        base[PAD] = b; rough[PAD] = np.clip(r_, 0.08, 1); metal[PAD] = m_
    if ROLL.any():
        # r1e: fluted bar (photo: polished ribs with dark grooves running along the bar), plain chrome end caps, a cross-head screw on the
        # front near the hub end, a little dirt underneath
        lp = LP[ROLL]; ln = LN[ROLL]; sd = np.abs(ln[:, 0]) < 0.6; hs = HUBSIGN[OBJT[ROLL]]
        th = np.arctan2(lp[:, 2], lp[:, 1]); fl = (th * 14 / (2 * np.pi)) % 1.0
        gr = sd * np.clip((0.11 - np.abs(fl - 0.5)) / 0.04, 0, 1)
        b = rgb(185, 187, 193) * (0.92 + 0.1 * N_mid[ROLL, None]); sc = np.clip((N_sc[ROLL] - 0.55) / 0.3, 0, 1); r_ = 0.12 + 0.2 * sc; m_ = np.ones(len(lp))
        b = b * (1 - gr[:, None]) + rgb(28, 28, 30) * gr[:, None]; r_ = r_ * (1 - gr) + 0.5 * gr; m_ = 1 - 0.5 * gr
        dirt = np.clip((-ln[:, 2] - 0.2) / 0.6, 0, 1) * (0.5 + 0.5 * N_low[ROLL])
        b = b * (1 - 0.5 * dirt[:, None]); r_ = r_ + 0.3 * dirt
        xs_ = hs * (0.0575 - 0.009); ths = 0.15; arc = 0.0175 * (((th - ths) + np.pi) % (2 * np.pi) - np.pi); dx = lp[:, 0] - xs_
        dd = np.sqrt(dx ** 2 + arc ** 2) * sd
        head = sd & (dd < 0.0024); ring = sd & (dd >= 0.0021) & (dd < 0.0027); cross = head & (dd < 0.0016) & ((np.abs(dx) < 0.0004) | (np.abs(arc) < 0.0004))
        b[ring] = rgb(40, 40, 42); r_[ring] = 0.5
        b[head] = rgb(172, 172, 178) * (0.9 + 0.15 * N_mid[ROLL][head, None]); r_[head] = 0.32; m_[head] = 1.0
        b[cross] = rgb(36, 36, 38); r_[cross] = 0.6
        base[ROLL] = b; rough[ROLL] = np.clip(r_, 0.05, 1); metal[ROLL] = m_
        ST['roll_screw'] += int(head.sum())
    if HUB.any():
        base[HUB] = rgb(182, 144, 76) * (0.85 + 0.25 * N_mid[HUB, None]); metal[HUB] = 1.0; rough[HUB] = 0.24 + 0.12 * N_low[HUB]      # r1e: polished brass
        tar = np.clip((N_low[HUB] - 0.55) / 0.3, 0, 1); base[HUB] = base[HUB] * (1 - 0.3 * tar[:, None])
    # ---- column boots
    BOOT = obj('CKPT_ColumnBoot') & is_('M_CkBoot'); RING = obj('CKPT_ColumnBoot') & is_('M_CkLever'); SCR = obj('CKPT_ColumnBoot') & is_('M_YK_Screw')
    if BOOT.any():
        # r1c: glossier black rubber (photo 'cockpit mx'), light dust only on up-facing folds
        b = rgb(18, 18, 19) * (1 + 0.08 * (N_low[BOOT, None] - 0.5)); r_ = 0.42 + 0.06 * (N_mid[BOOT] - 0.5)
        up = np.clip(LN[BOOT, 2], 0, 1); dust = np.clip(up * 1.2 - 0.25, 0, 1) * (0.35 + 0.65 * N_low[BOOT]) * 0.25
        fold = np.clip(1 - AO[BOOT], 0, 1)
        dust = np.clip(dust + 0.2 * fold * np.clip((N_mid[BOOT] - 0.45) / 0.2, 0, 1), 0, 0.4)
        b = b * (1 - dust[:, None]) + rgb(70, 66, 62) * dust[:, None]; r_ = r_ + 0.25 * dust
        sc = (N_sc[BOOT] > 0.86) & (edge[BOOT] > 0.1); b[sc] = rgb(48, 48, 50)
        base[BOOT] = b; rough[BOOT] = np.clip(r_, 0, 1)
    if RING.any():
        base[RING] = rgb(44, 45, 48) * (0.9 + 0.2 * N_mid[RING, None]); metal[RING] = 0.4; rough[RING] = 0.45
        e = edge[RING]; base[RING] = base[RING] * (1 - e[:, None]) + rgb(120, 122, 126) * e[:, None]
    if SCR.any():
        base[SCR] = rgb(150, 152, 156) * (0.85 + 0.25 * N_mid[SCR, None]); metal[SCR] = 1.0; rough[SCR] = 0.38
    # ---- yoke switch parts
    TRK = obj('CKPT_YK_TRIM') & is_('M_YK_Rocker'); TFR = obj('CKPT_YK_TRIM') & is_('M_YK_Black')
    TCS = obj('CKPT_YK_TCS'); APD = obj('CKPT_YK_APDISC')
    if TRK.any():
        st = vnoise(LP[TRK] * np.array([1, 1, 1]), 2400, 11); dots = np.clip((st - 0.55) / 0.15, 0, 1)   # r1d: finer, softer stipple
        b = rgb(30, 30, 32) * (1 - dots[:, None]) + rgb(42, 42, 44) * dots[:, None]; r_ = 0.46 + 0.14 * dots
        dm = np.zeros(TRK.sum(), bool)
        for i in np.unique(OBJT[TRK]):
            if i not in DIMP: continue
            mm = OBJT[TRK] == i; q = LP[TRK][mm]
            dd = np.min(np.linalg.norm(q[:, None, :] - DIMP[i][None], axis=2), axis=1); dm[np.nonzero(mm)[0]] = dd < 0.0018
        b[dm] = rgb(16, 16, 17); r_[dm] = 0.35
        e = edge[TRK]; b = b * (1 - 0.7 * e[:, None]) + rgb(80, 80, 82) * 0.7 * e[:, None]; r_ = r_ - 0.2 * e
        # r1f thumb wear (the author: "more wear on the trim switch ... upper and lower portions where a thumb would be pressing"): the key ends
        # (local |x| 5..12 mm, the long axis of each key) are rubbed smooth - stipple gone, lighter, polished; strongest on top faces / edges
        lq = LP[TRK]; up = np.clip((LN[TRK][:, 1] - 0.2) / 0.6, 0, 1)
        ex = np.clip((np.abs(lq[:, 0]) - 0.0045) / 0.0055, 0, 1) ** 0.8
        tw = np.clip(ex * (0.55 + 0.45 * N_mid[TRK]) * (0.4 + 0.6 * np.maximum(up, e)), 0, 1)
        wc = rgb(80, 80, 84) * (1 - e[:, None]) + rgb(104, 104, 108) * e[:, None]                           # r1g: stronger, rims rubbed lightest
        b = b * (1 - tw[:, None]) + wc * (0.9 + 0.2 * N_fine[TRK, None]) * tw[:, None]; r_ = r_ * (1 - tw) + 0.18 * tw
        base[TRK] = b; rough[TRK] = np.clip(r_, 0.1, 1); ST['trim_worn'] += int((tw > 0.5).sum())
    if TFR.any():
        base[TFR] = rgb(22, 22, 24) * (0.9 + 0.2 * N_mid[TFR, None]); rough[TFR] = 0.5
        # r1f: the black grip ridges across the key ends (inside the frame, |z| < 9 mm) worn shiny / grey on top, the frame lip at the ends rubbed
        lq = LP[TFR]; up = np.clip((LN[TFR][:, 1] - 0.2) / 0.6, 0, 1); e = edge[TFR]
        ex = np.clip((np.abs(lq[:, 0]) - 0.0045) / 0.0055, 0, 1) ** 0.8
        ridge = (np.abs(lq[:, 2]) < 0.009) & (np.abs(lq[:, 0]) < 0.0112)
        tw = np.clip(ex * np.where(ridge, 1.0, 0.45) * (0.55 + 0.45 * N_mid[TFR]) * (0.35 + 0.65 * np.maximum(up, e)), 0, 1)
        wc = rgb(86, 86, 90) * (1 - e[:, None]) + rgb(108, 108, 112) * e[:, None]                           # r1g: stronger
        base[TFR] = base[TFR] * (1 - tw[:, None]) + wc * (0.9 + 0.2 * N_fine[TFR, None]) * tw[:, None]
        rough[TFR] = rough[TFR] * (1 - tw) + 0.18 * tw; metal[TFR] = 0.0
    if TCS.any():
        base[TCS] = rgb(20, 20, 21); rough[TCS] = 0.62
        top = np.clip(LN[TCS, 2] if False else (LN[TCS] @ np.array([0, 0, 1.0])), 0, 1)
        e = edge[TCS]; base[TCS] = base[TCS] * (1 - 0.6 * e[:, None]) + rgb(60, 60, 62) * 0.6 * e[:, None]; rough[TCS] -= 0.2 * e
    if APD.any():
        base[APD] = rgb(150, 18, 12) * (0.95 + 0.1 * N_mid[APD, None]); rough[APD] = 0.22
        c = np.clip(1 - np.linalg.norm(LP[APD][:, :2] - np.median(LP[APD][:, :2], 0), axis=1) / 0.003, 0, 1)       # finger wear at the centre
        base[APD] = base[APD] * (1 + 0.12 * c[:, None]); rough[APD] = rough[APD] + 0.2 * c
    # ---- grime from AO, write
    ao_eff = np.clip(AO, 0, 1); gm = 1 - 0.30 * (1 - ao_eff) ** 1.4
    base = base * gm[:, None]; rough = np.clip(rough + 0.06 * (1 - ao_eff), 0.05, 1)
    alb[y_, x_] = np.round(l2s(base) * 255).astype(np.uint8)
    comp[y_, x_, 0] = np.round(np.clip(0.15 + 0.85 * ao_eff, 0, 1) * 255).astype(np.uint8)
    comp[y_, x_, 1] = np.round(np.clip(rough, 0, 1) * 255).astype(np.uint8); comp[y_, x_, 2] = np.round(np.clip(metal, 0, 1) * 255).astype(np.uint8)
    for k_, m_ in (('pad', PAD), ('roll', ROLL), ('hub', HUB), ('boot', BOOT), ('ring', RING), ('screw', SCR), ('trim_key', TRK), ('trim_frame', TFR), ('tcs', TCS), ('apdisc', APD)):
        ST[k_] += int(m_.sum())
    ST['ao_sum'] += float(ao_eff.sum()); log('chunk', c0_, n)
del BA
_, (jy, jx) = ndimage.distance_transform_edt(~COV, return_indices=True)
alb = alb[jy, jx]; comp = comp[jy, jx]
Image.fromarray(alb, 'RGB').save(os.path.join(OUT, 'DO328_CTL_ALBD.PNG')); Image.fromarray(comp, 'RGB').save(os.path.join(OUT, 'DO328_CTL_COMP.PNG'))
Image.fromarray(alb).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, 'prev_albd.jpg'), quality=88)
rep = {'size': S, 'seed': SEED, 'texels': int(COV.sum()), 'counts': {k: v for k, v in ST.items() if k not in ('ao_sum', 'roll_screw', 'trim_worn')}, 'roll_screw': ST['roll_screw'], 'trim_worn': ST['trim_worn'], 'ao_mean': ST['ao_sum'] / NT,
       'unpainted': int(NT - sum(v for k, v in ST.items() if k not in ('ao_sum', 'roll_screw', 'trim_worn'))), 'albd_mean': (alb[COV].mean(0) / 255).round(4).tolist(),
       'rough_mean': float(comp[COV][:, 1].mean() / 255), 'metal_mean': float(comp[COV][:, 2].mean() / 255), 't': round(time.time() - T0, 1)}
json.dump(rep, open(os.path.join(OUT, 'paint_report.json'), 'w'), indent=1); log('done', json.dumps(rep)[:600])
