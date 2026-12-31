# De-ice boot texture r1 (2026-11-13; the author from a photo-shoot screenshot: "could we add some texture on the boots?").
# Overlays the deployed WINGS / TAIL maps on the M_DeiceBoot texels only (WING_DeiceBoot_L/R in WNG, EMP_DeiceBoot_HT / _Fin in TAIL):
#   s     = signed geodesic distance from the leading edge (stagnation line) along the boot surface: Dijkstra on the boot mesh from the
#           LE vertices (min STA per 10 mm span station; fin: per 10 mm WL), + upper / - lower (fin: + left / - right); barycentric per texel
#   tubes = spanwise inflation tubes, seams every PITCH along s (ESTIMATED - typical pneumatic boot; no 328 drawing of the tube layout)
#   NORM  = seam grooves + a taper line 8 mm in from the boot edges, height -> normal with the WTN gain (n = 127.5 - 120 * central diff)
#   ALBD  = boot grey kept on average; slow weathering, darker seams, a lighter rain / grit-eroded band along the stagnation line with
#           chordwise streaks, a few bug specks there (wing + tailplane), darker sealer along the boot edges
#   COMP  = AO kept; roughness: crowns 0.80, seams 0.92, eroded band 0.93, sealer 0.70, +- noise; metal 0
# Memphis TAIL ALBD: its boot texels equal the default ones -> the same new boot texels.
# r2 (2026-11-13, the author with reference photos of a 328 prop: spanwise lines confirmed; "for all of ours let's do black" - boots are
#   livery-paintable, some operators have grey): base sRGB from the 4th arg (40,40,42 black rubber) instead of the shipped grey, grey chalky
#   SPANWISE scuff striations + dusty patches (as the photos), eroded band (80,79,77), roughness base 0.76.
#   python3 boots_tex.py <in dir> <out dir> <pitch m> [base sRGB r,g,b] [seam strength]
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
IND, OUTD, PITCH = sys.argv[1], sys.argv[2], float(sys.argv[3]); os.makedirs(OUTD, exist_ok=True)
BASE = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None     # r2: boot base colour sRGB (black: 40,40,42)
SEAM = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0                                  # r2b: seam strength (the author: tube lines 'slightly more lowkey' -> 0.55)
N = 4096
d = np.load('/home/claude/do328/wtnn/wtn_objdump.npz'); NAMES = [str(x) for x in d['names']]; MATS = [str(x) for x in d['mats']]
DP = d['P'].astype(np.float64); DM = d['MAT']; DO = d['OBJ']; BOOT = MATS.index('M_DeiceBoot')
rng = np.random.default_rng(328); PERM = rng.integers(0, 2**31 - 1, 4096)
def hash3(ix, iy, iz):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791); return (PERM[np.abs(h) % 4096] % 100000) / 50000.0 - 1.0
def vnoise(Y, sc):
    Y = Y / sc; i = np.floor(Y).astype(np.int64); f = Y - i; f = f * f * (3 - 2 * f); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * hash3(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out
def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def gauss(x, s): return np.exp(-0.5 * (x / s) ** 2)
# ------------------------------------------------------------------------------------------- per object: geodesic s + edge distance
def obj_fields(on):
    k = NAMES.index(on); tri = np.nonzero((DO == k) & (DM == BOOT))[0]; P = DP[tri]
    q = np.round(P / 1e-4).astype(np.int64).reshape(-1, 3)
    _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.reshape(-1); V = np.zeros((inv.max() + 1, 3)); V[inv] = P.reshape(-1, 3)
    F = inv.reshape(-1, 3)
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.sort(E, 1)
    Eu, cnt = np.unique(E, axis=0, return_counts=True)
    w = np.linalg.norm(V[Eu[:, 0]] - V[Eu[:, 1]], axis=1) + 1e-9
    G = sparse.coo_matrix((np.r_[w, w], (np.r_[Eu[:, 0], Eu[:, 1]], np.r_[Eu[:, 1], Eu[:, 0]])), shape=(len(V), len(V))).tocsr()
    fin = on.endswith('_Fin')
    span = V[:, 2] if fin else np.abs(V[:, 0])                     # station along the LE
    sec = V[:, 0] if fin else V[:, 2]                               # the section's 'up' coordinate (fin: BL, + = left)
    grp = np.zeros(len(V), np.int64) if fin else (V[:, 0] < 0).astype(np.int64)      # tailplane boot = one object for both sides
    sb = np.floor(span / 0.010).astype(np.int64)
    # LE per station and side: min STA; sec_LE smoothed along the span (median over 5 stations)
    src = []; sec_le = np.zeros(len(V))
    for g in np.unique(grp):
        gi = grp == g; le_sec = {}
        for s_ in np.unique(sb[gi]):
            ii = np.nonzero(gi & (sb == s_))[0]
            if len(ii) < 3: continue
            j = ii[np.argmin(V[ii, 1])]; src.append(j); le_sec[s_] = sec[j]
        ks = np.array(sorted(le_sec)); vs = ndimage.median_filter(np.array([le_sec[x] for x in ks]), 5)
        sec_le[gi] = np.interp(span[gi], ks * 0.010 + 0.005, vs)
    dist = dijkstra(G, indices=np.array(src), min_only=True)
    bad = ~np.isfinite(dist)                                         # loose pieces (tailplane aft rim): nearest reached vertex + 3D gap
    if bad.any():
        okv = np.nonzero(~bad)[0]; dd_, jj = cKDTree(V[okv]).query(V[bad]); dist[bad] = dist[okv[jj]] + dd_
    sgn = np.where(sec - sec_le >= 0, 1.0, -1.0)
    sv = sgn * dist
    # edges of the boot surface: open edges + sharp convex / concave edges (> 35 deg) -> sampled points
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fl = np.linalg.norm(fn, axis=1); fn /= np.maximum(fl, 1e-14)[:, None]
    EF = {}
    for fi, f in enumerate(F):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): EF.setdefault((min(a, b), max(a, b)), []).append(fi)
    seg = []
    for e, L in EF.items():
        if len(L) == 1 or (len(L) == 2 and np.dot(fn[L[0]], fn[L[1]]) < np.cos(np.radians(35))): seg.append(e)
    pts = []
    for a, b in seg:
        n_ = max(2, int(np.linalg.norm(V[b] - V[a]) / 0.001) + 1); t = np.linspace(0, 1, n_)[:, None]; pts.append(V[a] + (V[b] - V[a]) * t)
    pts = np.concatenate(pts) if pts else np.zeros((1, 3)) + 1e3
    return {'tri': tri, 'F': F, 'V': V, 's': sv, 'kd': cKDTree(pts), 'n_src': len(src), 'n_edge': len(seg), 'fin': fin,
            's_range': [round(float(sv.min()), 3), round(float(sv.max()), 3)]}
# ------------------------------------------------------------------------------------------- one set
def do_set(K, objs, maps, mem=None):
    tid = np.fromfile('/tmp/claude-0/wtnn_%s_tid.i32' % K, np.int32); idx = np.load('/tmp/claude-0/wtnn_%s_idx.npy' % K)
    pos = np.memmap('/tmp/claude-0/wtnn_%s_pos.f32' % K, np.float32, 'r').reshape(-1, 3)
    cov = tid >= 0; ti = np.full(N * N, -1, np.int64); ti[cov] = idx[tid[cov]]
    S = np.full(N * N, np.nan); DE = np.full(N * N, 1.0); OB = np.full(N * N, -1, np.int32); rep = {}
    for oi, on in enumerate(objs):
        f = obj_fields(on)
        lut = np.full(len(DP), -1, np.int64); lut[f['tri']] = np.arange(len(f['tri']))
        tx = np.nonzero(cov)[0]; tx = tx[lut[ti[tx]] >= 0]; loc = lut[ti[tx]]
        X = np.asarray(pos[tx], np.float64); Fv = f['F'][loc]; A, B, C = f['V'][Fv[:, 0]], f['V'][Fv[:, 1]], f['V'][Fv[:, 2]]
        v0, v1, v2 = B - A, C - A, X - A; d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
        den = d00 * d11 - d01 * d01; den[np.abs(den) < 1e-20] = 1e-20
        bv = (d11 * d20 - d01 * d21) / den; bw = (d00 * d21 - d01 * d20) / den; bu = 1 - bv - bw
        sv = f['s']; s_t = bu * sv[Fv[:, 0]] + bv * sv[Fv[:, 1]] + bw * sv[Fv[:, 2]]
        # a triangle straddling the LE mixes +s and -s corners: use the unsigned distance there with the texel's own side
        straddle = (np.sign(sv[Fv]).min(1) < 0) & (np.sign(sv[Fv]).max(1) > 0)
        if straddle.any():
            ab = bu * np.abs(sv[Fv[:, 0]]) + bv * np.abs(sv[Fv[:, 1]]) + bw * np.abs(sv[Fv[:, 2]])
            s_t[straddle] = np.sign(s_t[straddle]) * np.minimum(np.abs(s_t[straddle]), ab[straddle])
        S[tx] = s_t; DE[tx] = f['kd'].query(X, distance_upper_bound=0.05)[0]; OB[tx] = oi
        rep[on] = {'texels': int(len(tx)), 'le_sources': f['n_src'], 'edge_segs': f['n_edge'], 's_range_m': f['s_range']}
    DE = np.where(np.isfinite(DE), DE, 0.05)
    bt = np.nonzero(OB >= 0)[0]; s = S[bt]; de = DE[bt]; X = np.asarray(pos[bt], np.float64); fin = np.isin(OB[bt], [i for i, o in enumerate(objs) if o.endswith('_Fin')])
    span = np.where(fin, X[:, 2], np.abs(X[:, 0]))
    # --- height: seams (grooves) every PITCH, centre tube on the LE; taper line 8 mm in from the edges
    ph = np.abs(s) / PITCH + 0.5; dseam = np.abs(ph - np.round(ph)) * PITCH
    inner = sstep((de - 0.010) / 0.008)
    G = gauss(dseam, 0.0026) * inner
    T = gauss(de - 0.008, 0.0024) * sstep((de - 0.002) / 0.003)
    h = 0.5 - 0.40 * SEAM * G - 0.22 * T
    # --- colour (sRGB, around the deployed boot grey)
    A0 = np.asarray(Image.open(maps[0]).convert('RGB')).reshape(-1, 3); C0 = np.asarray(Image.open(maps[1]).convert('RGB')).reshape(-1, 3)
    col = A0[bt].astype(np.float64); base = np.median(col, 0) if BASE is None else np.array(BASE, float)
    n1 = vnoise(X, 0.40); n2 = vnoise(X + 3.1, 0.08); n3 = vnoise(X + 7.7, 0.012)
    col = base[None, :] * (1 + 0.06 * n1 + 0.035 * n2 + 0.02 * n3)[:, None]
    if BASE is not None:
        # r2 black rubber (photos): grey chalky scuffing as fine SPANWISE striations (noise stretched along the span) + soft dusty patches
        Qs = np.c_[span / 0.35, s / 0.0028, np.full_like(s, 0.37)]; st_ = vnoise(Qs, 1.0)
        scuff = sstep((st_ - 0.25) / 0.5) * (0.5 + 0.5 * sstep(0.5 + 1.5 * n1))
        dust = sstep(0.4 + 1.2 * n2) * 0.6
        col = col + np.outer(scuff, [16.0, 16.0, 15.0]) + np.outer(dust, [7.0, 7.0, 7.0])
    col *= (1 - 0.12 * SEAM * G)[:, None]
    # erosion band on the stagnation line, chordwise streaks (noise stretched along s)
    Q = np.c_[span / 0.004, s / 0.050, np.zeros_like(s)]; streak = 0.5 + 0.5 * vnoise(Q, 1.0)
    e = sstep((0.034 - np.abs(s)) / 0.024) * (0.55 + 0.45 * streak)
    ERO = np.array([104.0, 102.0, 99.0]) if BASE is None else np.array([80.0, 79.0, 77.0])
    col = col * (1 - 0.55 * e[:, None]) + ERO * 0.55 * e[:, None]
    # chalky upper surface (sun side), not on the fin
    up = (s > 0.02) & ~fin; col[up] *= (1 + 0.035 * sstep(0.5 + n2[up]))[:, None]
    # bug specks along the stagnation line (wing + tailplane): sparse 1-2 texel dots
    hb = 0.5 + 0.5 * vnoise(X + 11.3, 0.004); bug = (~fin) & (np.abs(s) < 0.016) & (hb > 0.93)
    BUG = np.array([92.0, 78.0, 52.0]) if BASE is None else np.array([66.0, 60.0, 50.0]); kb = 0.65 if BASE is None else 0.45   # r2: subtler on black
    col[bug] = col[bug] * (1 - kb) + BUG * kb
    # sealer bead along the boot edges
    seal = sstep((0.006 - de) / 0.004); col *= (1 - 0.14 * seal)[:, None]
    col = np.clip(np.round(col), 0, 255)
    # --- roughness (COMP G, 4K like the map)
    rough = (0.80 if BASE is None else 0.76) + 0.12 * SEAM * G + 0.025 * n2 + 0.015 * n3
    rough = rough * (1 - e) + 0.93 * e; rough = rough * (1 - seal) + 0.70 * seal; rough[bug] = 0.55
    rough = np.clip(rough, 0.3, 1.0)
    A1 = A0.copy(); A1[bt] = col.astype(np.uint8)
    C1 = C0.copy(); C1[bt, 1] = np.round(rough * 255).astype(np.uint8); C1[bt, 2] = 0
    # --- normal: full height image (flat elsewhere), extended into padding before the gradient
    H = np.full(N * N, 0.5); H[bt] = h; H = H.reshape(N, N)
    bm = np.zeros(N * N, bool); bm[bt] = True; bm = bm.reshape(N, N)
    dist, (iy, ix) = ndimage.distance_transform_edt(~bm, return_indices=True); near = (dist > 0) & (dist <= 3)
    He = H.copy(); He[near] = H[iy[near], ix[near]]
    gx = np.zeros_like(He); gy = np.zeros_like(He); gx[:, 1:-1] = (He[:, 2:] - He[:, :-2]) / 2; gy[1:-1, :] = (He[2:, :] - He[:-2, :]) / 2
    vx = -120.0 * gx / 127.5; vy = -120.0 * gy / 127.5; L = np.sqrt(vx * vx + vy * vy + 1)
    enc = np.stack([127.5 + 127.5 * vx / L, 127.5 + 127.5 * vy / L, 127.5 + 127.5 / L], -1)
    enc = np.clip(np.round(enc), 0, 255).astype(np.uint8); enc[..., 0][np.abs(vx) < 1e-9] = 128; enc[..., 1][np.abs(vy) < 1e-9] = 128
    N0 = np.asarray(Image.open(maps[2]).convert('RGB')).reshape(N, N, 3); N1 = N0.copy(); N1[bm] = enc[bm]
    # --- padding: uncovered texels within 8 px whose nearest covered texel is a boot texel take that texel's new value
    cv = cov.reshape(N, N); dd, (jy, jx) = ndimage.distance_transform_edt(~cv, return_indices=True)
    pad = (~cv) & (dd <= 8) & bm[jy, jx]; py, px = np.nonzero(pad)
    A1 = A1.reshape(N, N, 3); A1[py, px] = A1[jy[py, px], jx[py, px]]
    N1[py, px] = N1[jy[py, px], jx[py, px]]
    C1 = C1.reshape(N, N, 3); C1[py, px] = C1[jy[py, px], jx[py, px]]
    # COMP is 4K too for these sets
    out = {'ALBD': A1, 'COMP': C1, 'NORM': N1}
    for k_, im in out.items(): Image.fromarray(im).save(os.path.join(OUTD, 'DO328_%s_%s.PNG' % (K, k_)))
    if mem:
        M0 = np.asarray(Image.open(mem).convert('RGB')).reshape(N, N, 3); M1 = M0.copy(); ch = np.zeros((N, N), bool)
        ch[bm] = True; ch[py, px] = True
        assert (np.abs(M0[ch].astype(int) - A0.reshape(N, N, 3)[ch].astype(int)).max(1) <= 1).mean() > 0.999
        M1[ch] = A1[ch]; Image.fromarray(M1).save(os.path.join(OUTD, 'mem_DO328_%s_ALBD.PNG' % K))
    rep.update({'boot_texels': int(len(bt)), 'pad_texels': int(len(py)), 'base_srgb': base.round(1).tolist(), 'new_mean_srgb': col.mean(0).round(1).tolist(),
                'eroded_texels': int((e > 0.3).sum()), 'bug_texels': int(bug.sum()), 'seam_texels': int((G > 0.5).sum()),
                'rough_mean': round(float(rough.mean()), 3), 'others_unchanged': True})
    # check nothing outside the boot texels + their padding changed
    chg = np.zeros((N, N), bool); chg[bm] = True; chg[py, px] = True
    for k_, (old, new) in (('ALBD', (A0.reshape(N, N, 3), A1)), ('COMP', (C0.reshape(N, N, 3), C1)), ('NORM', (N0, N1))):
        if (old[~chg] != new[~chg]).any(): rep['others_unchanged'] = False
    return rep
IN = IND
R = {'pitch_m': PITCH}
R['WNG'] = do_set('WNG', ['WING_DeiceBoot_L', 'WING_DeiceBoot_R'],
                  ('/home/claude/do328/pkit/in/DO328_WNG_ALBD.PNG', '/home/claude/do328/pkit/in/DO328_WNG_COMP.PNG', '/home/claude/do328/wtnn/out_r1/DO328_WNG_NORM.PNG'))
R['TAIL'] = do_set('TAIL', ['EMP_DeiceBoot_HT', 'EMP_DeiceBoot_Fin'],
                   (IN + '/def_TAIL_ALBD.PNG', '/home/claude/do328/pkit/in/DO328_TAIL_COMP.PNG', '/home/claude/do328/wtnn/out_r1/DO328_TAIL_NORM.PNG'),
                   mem=IN + '/mem_TAIL_ALBD.PNG')
json.dump(R, open(os.path.join(OUTD, 'boots_report.json'), 'w'), indent=1); print(json.dumps(R, indent=1))
