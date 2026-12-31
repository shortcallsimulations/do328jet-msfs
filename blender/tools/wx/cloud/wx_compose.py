# Light weathering (option B, the author 2026-11-14: "light weathering sounds good") - review build, nothing deployed.  r2: rain streaks
# stronger / longer and from the real door sills, nacelle exhaust soot 0.20 -> 0.30.
# Per texel (wx_dump.py maps: 3D position / normal of every covered texel), a grime amount m in 0..1 from:
#   FUS  belly / lower-side grime (down-facing skin, heavier aft of the main gear, flow streaks running aft), rain streaks under every
#        cabin window, exit and the service / baggage door lower corners, light dust on forward-facing nose skin
#   WNG  wing-root walkway scuffs (top skin |BL| 1.25-2.3), exhaust soot on the flap / wing undersides behind each engine, LE dust
#   NAC  exhaust staining on the aft nacelle and pylon (lower half heavier), LE dust on the pylon / nacelle front
#   all  a very faint large-scale tone variation so no panel is sterile
# ALBD (linear) = base x lerp(1, grime colour, m); COMP G (roughness) += 0.12 m; AO / metal unchanged.  Uncovered texels untouched
# (mask dilated into them before upsampling so island edges don't seam).
#   python3 wx_compose.py <dump dir> <in dir (package ALBD / COMP)> <out dir> [strength]
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage
DUMP, IN, OUT = sys.argv[1:4]; K_ALL = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0; os.makedirs(OUT, exist_ok=True)
J = json.load(open(os.path.join(DUMP, 'wx_dump.json'))); rng = np.random.default_rng(328)
def s2l(c): c = c / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.round(255 * np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)).astype(np.uint8)
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def vnoise(P, seed):
    """value noise in [0,1] at points P (n,3), unit lattice (chunked)"""
    if len(P) > 1000000: return np.concatenate([vnoise(P[i:i + 1000000], seed) for i in range(0, len(P), 1000000)])
    f = np.floor(P); t = P - f; i = f.astype(np.int64); w = t * t * (3 - 2 * t); out = np.zeros(len(P))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[:, 0] + dx) * 73856093) ^ ((i[:, 1] + dy) * 19349663) ^ ((i[:, 2] + dz) * 83492791) ^ (seed * 2654435761)
                h = (h ^ (h >> 13)) * 1274126177; h = (h ^ (h >> 16)) & 0xFFFFFF
                wt = (w[:, 0] if dx else 1 - w[:, 0]) * (w[:, 1] if dy else 1 - w[:, 1]) * (w[:, 2] if dz else 1 - w[:, 2])
                out += wt * (h / float(0xFFFFFF))
    return out
def fbm(P, scale, seed, oct=4, aniso=(1, 1, 1)):
    Q = P / (np.array(aniso) * scale); s = 0; a = 0.5; tot = 0
    for o in range(oct):
        s = s + a * vnoise(Q * (2 ** o), seed + o); tot += a; a *= 0.5
    return s / tot
def load(k):
    N = J[k]['N']; tid = np.fromfile(os.path.join(DUMP, k + '_tid.i32'), np.int32).reshape(N, N)
    pos = np.fromfile(os.path.join(DUMP, k + '_pos.f32'), np.float32).reshape(N, N, 3); nrm = np.fromfile(os.path.join(DUMP, k + '_nrm.f32'), np.float32).reshape(N, N, 3)
    cov = tid >= 0; P = pos[cov].astype(np.float64); Nn = nrm[cov].astype(np.float64); Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)
    return N, cov, P, Nn
def coords(P): return P[:, 0], P[:, 1] + 2.5, 9.887 - P[:, 2]          # BL (+left), WL, STA
GRIME = np.array([0.34, 0.31, 0.27]); SOOT = np.array([0.20, 0.19, 0.18])

def m_fus(P, Nn):
    BL, WL, STA = coords(P); nx, ny, nz = Nn[:, 0], Nn[:, 1], Nn[:, 2]; soot = np.zeros(len(P))
    tone = 0.035 * fbm(P, 1.6, 11, 3)
    down = sstep(-0.15, -0.8, ny)
    aft = 1 + 0.9 * sstep(10.4, 12.0, STA) * (1 - sstep(15.5, 18.5, STA)) + 0.3 * sstep(3.0, 4.5, STA) * (1 - sstep(5.5, 7.0, STA))
    flow = fbm(P, 1.0, 21, 4, aniso=(0.06, 0.06, 1.6))                    # streaks drawn out along STA
    belly = down * aft * (0.10 * (0.5 + fbm(P, 0.5, 31, 4)) + 0.08 * sstep(0.45, 0.75, flow))
    lowside = sstep(1.9, 1.3, WL) * sstep(0.1, -0.4, ny) * (1 - down) * 0.06 * (0.5 + fbm(P, 0.4, 41, 3))
    # rain streaks: windows (bottom centre), exits / service / baggage doors (both lower corners)
    src = [(w['STA'], np.sign(w['BL']), w['WL_bot'], 0.8 * w['w']) for w in J['windows']]
    for k, d in J['doors'].items():
        if k == 'DOOR_Main_L': continue
        for sta in (d['STA0'] + 0.05, d['STA1'] - 0.05): src.append((sta, np.sign(d['BL']), d['WL_bot'] + 0.02, 0.14))
    rain = np.zeros(len(P)); side = np.abs(nx) > 0.35
    for i, (s_sta, s_side, s_wl, s_w) in enumerate(src):
        L = rng.uniform(0.45, 1.0); dz = STA - s_sta; dy = s_wl - WL
        m = side & (np.sign(BL) == s_side) & (np.abs(dz) < s_w / 2 + 0.03) & (dy > -0.01) & (dy < L)
        if not m.any(): continue
        offs = rng.uniform(-s_w / 2, s_w / 2, rng.integers(3, 6)); sig = rng.uniform(0.004, 0.010, len(offs)); amp = rng.uniform(0.5, 1.0, len(offs))
        prof = np.zeros(m.sum())
        for o, sg, a in zip(offs, sig, amp): prof = np.maximum(prof, a * np.exp(-0.5 * ((dz[m] - o) / sg) ** 2))
        along = (1 - np.clip(dy[m] / L, 0, 1)) ** 1.3 * (0.55 + 0.45 * fbm(P[m], 0.15, 100 + i, 2))
        rain[m] = np.maximum(rain[m], 0.24 * prof * along)
    nose = sstep(2.4, 0.8, STA) * sstep(0.45, 0.85, nz) * 0.06 * sstep(0.55, 0.8, fbm(P, 0.05, 51, 3))
    return tone + belly + lowside + rain + nose, soot

def m_wng(P, Nn):
    BL, WL, STA = coords(P); ny, nz = Nn[:, 1], Nn[:, 2]; ab = np.abs(BL)
    tone = 0.03 * fbm(P, 1.6, 12, 3)
    walk = sstep(0.55, 0.85, ny) * sstep(1.2, 1.35, ab) * (1 - sstep(2.15, 2.4, ab)) * 0.10 * sstep(0.45, 0.8, fbm(P, 0.09, 61, 4))
    eng = np.exp(-0.5 * ((ab - 3.55) / 0.55) ** 2) * sstep(-0.3, -0.7, ny) * sstep(10.0, 10.9, STA)
    soot = 0.10 * eng * (0.5 + fbm(P, 0.3, 71, 3))
    dust = sstep(0.55, 0.85, nz) * 0.05 * sstep(0.55, 0.8, fbm(P, 0.04, 81, 3))
    return tone + walk + dust, soot

def m_tail(P, Nn):
    BL, WL, STA = coords(P); nz = Nn[:, 2]
    tone = 0.03 * fbm(P, 1.6, 13, 3); dust = sstep(0.55, 0.85, nz) * 0.04 * sstep(0.55, 0.8, fbm(P, 0.04, 82, 3))
    return tone + dust, np.zeros(len(P))

def m_nac(P, Nn):
    BL, WL, STA = coords(P); ny, nz = Nn[:, 1], Nn[:, 2]
    tone = 0.03 * fbm(P, 1.2, 14, 3)
    s1 = STA.max()                                                            # nacelle tail (exhaust end)
    ex = sstep(s1 - 1.3, s1 - 0.15, STA) * (0.55 + 0.45 * sstep(0.2, -0.6, ny))
    soot = 0.30 * ex * (0.45 + fbm(P, 0.25, 91, 4, aniso=(0.4, 0.4, 1.5)))
    dust = sstep(0.55, 0.85, nz) * 0.05 * sstep(0.55, 0.8, fbm(P, 0.04, 83, 3))
    return tone + dust, soot

FN = {'FUS': m_fus, 'WNG': m_wng, 'TAIL': m_tail, 'NAC': m_nac}; rep = {}
for k, fn in FN.items():
    N, cov, P, Nn = load(k); g, s = fn(P, Nn); g = np.clip(g * K_ALL, 0, 0.6); s = np.clip(s * K_ALL, 0, 0.6)
    MG = np.zeros((N, N), np.float32); MS = np.zeros((N, N), np.float32); MG[cov] = g; MS[cov] = s
    # dilate into empty texels (nearest covered) so upsampling doesn't pull zeros in at island edges
    idx = ndimage.distance_transform_edt(~cov, return_distances=False, return_indices=True)
    MG = MG[idx[0], idx[1]]; MS = MS[idx[0], idx[1]]
    np.save(os.path.join(OUT, 'm_%s_grime.npy' % k), MG.astype(np.float16)); np.save(os.path.join(OUT, 'm_%s_soot.npy' % k), MS.astype(np.float16))
    A = np.asarray(Image.open(os.path.join(IN, 'DO328_%s_ALBD.PNG' % k)).convert('RGB')); C = np.asarray(Image.open(os.path.join(IN, 'DO328_%s_COMP.PNG' % k)).convert('RGB')).copy()
    def up(M, n): return np.asarray(Image.fromarray(M).resize((n, n), Image.BILINEAR)) if n != M.shape[0] else M
    ga, sa = up(MG, A.shape[0]), up(MS, A.shape[0]); gc, sc_ = up(MG, C.shape[0]), up(MS, C.shape[0])
    A2 = np.empty_like(A); G32 = (1 - GRIME).astype(np.float32); S32 = (1 - SOOT).astype(np.float32)
    for r0 in range(0, A.shape[0], 512):
        lin = s2l(A[r0:r0 + 512].astype(np.float32))
        lin = lin * (1 - ga[r0:r0 + 512, :, None] * G32) * (1 - sa[r0:r0 + 512, :, None] * S32)
        A2[r0:r0 + 512] = l2s(lin)
    C[..., 1] = np.clip(C[..., 1] + 255 * 0.12 * (gc + sc_), 0, 255).astype(np.uint8)
    Image.fromarray(A2).save(os.path.join(OUT, 'DO328_%s_ALBD.PNG' % k), optimize=False, compress_level=6)
    Image.fromarray(C).save(os.path.join(OUT, 'DO328_%s_COMP.PNG' % k), compress_level=6)
    Image.fromarray(np.round(255 * np.clip(MG + MS, 0, 1)).astype(np.uint8)).save(os.path.join(OUT, 'mask_%s.png' % k))
    d = np.abs(A2.astype(np.int16) - A.astype(np.int16)).max(-1)
    rep[k] = dict(albd=A.shape[0], grime_mean=round(float(g.mean()), 4), grime_p99=round(float(np.percentile(g, 99)), 3), soot_p99=round(float(np.percentile(s, 99)), 3),
                  texels_changed_gt8=int((d > 8).sum()), max_change=int(d.max()))
    print(k, rep[k], flush=True)
json.dump(rep, open(os.path.join(OUT, 'wx_report.json'), 'w'), indent=1)
