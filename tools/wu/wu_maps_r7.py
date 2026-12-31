# Wing-underside pass r7 = r6c with the pylon side layout re-measured (whole-frame cameras; r6c's forward seams were 0.2-0.7 m off) + the upper
# diagonal seam; ovals are geometry (PYL_Details, v1.98).
# r6c = r5 + the pylon side panel layout (seams + rivet rows; ovals left to the PYL_Details geometry) from IMG_9509 / 9513 (the author 2026-11-19: "go ahead and work on pylon panel").
# r5 = r4 with the canoe side rows cleaned up (one head per row crossing, lengthwise rows off the tapering tail).
# r4 = r3 + canoe side rows (IMG_9511).  r3 = r2 on an AO-fixed base COMP (ao_fix_r3.py: canoe / aileron-fairing top-edge band) - run with WU_TEX=<base dir>.
# r2 (r1 + review fixes 2026-11-18: no grooves on the real split gaps, pylon rows side-only, AO on the new heads).  r1: WINGS / NACELLES normal + COMP (AO) maps = the deployed maps (v1.61 layout) + new seams and fastener rows that the
# cabin-window photos show (canoes, aileron fairings, shroud lip, pylon aft-fairing split), and AO in every fastener / joint so the rows read
# from the cabin.  Same profiles and height-to-normal gain as wtn_layout.py (r1) / the fuselage.  4K, texel grid of the deployed maps.
#   python3 wu_maps.py <out dir>
import sys, os, json, math, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); N = 4096
TEX = os.environ.get('WU_TEX', '/mnt/user-data/uploads/do328jet/tools/wu/x0/tex/')   # r3: base maps dir (deployed NORM + AO-fixed WNG COMP)
def gauss(d, s): return np.exp(-0.5 * (d / s) ** 2)
class Set:
    def __init__(s, K):
        pre = '/tmp/claude-0/wu/%s' % K; s.K = K
        s.tid = np.fromfile(pre + '_tid.i32', np.int32); M = np.load(pre + '_meta.npz'); s.OBJ = M['OBJ']; s.MAT = M['MAT']; s.objs = [str(x) for x in M['objs']]
        s.pos = np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3); s.nrm = np.memmap(pre + '_nrm.f32', np.float32, 'r').reshape(-1, 3)
        s.cov = s.tid >= 0; s.obj = np.full(N * N, -1, np.int32); s.obj[s.cov] = s.OBJ[s.tid[s.cov]]
        s.J = np.zeros(N * N, np.float32); s.R = np.zeros(N * N, np.float32); s.info = {}; s.erase = []
    def tex(s, name, mats=None):
        if name not in s.objs: return None
        m = s.obj == s.objs.index(name)
        if mats is not None:
            mm = np.zeros(N * N, bool); ii = np.nonzero(m)[0]; mm[ii] = np.isin(s.MAT[s.tid[ii]], mats); m = mm
        ii = np.nonzero(m)[0]; return ii, np.asarray(s.pos[ii], np.float64), np.asarray(s.nrm[ii], np.float64)
    def texel_m(s, ii):          # median texel size (m) for these texels
        y, x = ii // N, ii % N; k = (x < N - 1); j = ii[k] + 1; ok = s.obj[j] == s.obj[ii[k]]
        d = np.linalg.norm(np.asarray(s.pos[j[ok]], np.float64) - np.asarray(s.pos[ii[k][ok]], np.float64), axis=1)
        return float(np.median(d)) if len(d) else 0.003
def heads(R, idx, d, along, pitch, sig, m=None):
    """fastener heads: perpendicular distance d to the row line, along = coordinate along it (m)"""
    al = np.abs(along - pitch * np.round(along / pitch)); g = gauss(np.hypot(d, al), sig) * (np.abs(d) < 6 * sig)
    if m is not None: g = g * m
    R[idx] = np.maximum(R[idx], g)
def groove(J, idx, d, sig, m=None):
    g = gauss(d, sig)
    if m is not None: g = g * m
    J[idx] = np.maximum(J[idx], g)
def binned_min(u, v, step, lo, hi, minn=8):
    f = binned_max(u, -v, step, lo, hi, minn); return lambda q: -f(q)
def binned_max(u, v, step, lo, hi, minn=8):
    """max v per bin of u (top edge of a part as a function of STA), median filtered; returns a function"""
    b = np.arange(lo, hi + step, step); out = np.full(len(b), np.nan)
    k = np.clip(np.round((u - lo) / step).astype(int), 0, len(b) - 1)
    for i in np.unique(k):
        m = k == i
        if m.sum() >= minn: out[i] = v[m].max()
    ok = np.isfinite(out); f = ndimage.median_filter(out[ok], 3) if ok.sum() > 3 else out[ok]
    return lambda q: np.interp(q, b[ok], f)
def poly_dist(s, z, pts):
    """perpendicular distance (signed: + above / left of the direction of travel) and arc-length coordinate of (s, z) to a polyline"""
    P = np.stack([s, z], 1); best = np.full(len(s), np.inf); sd = np.zeros(len(s)); al = np.zeros(len(s)); acc = 0.0
    for (a0, b0), (a1, b1) in zip(pts[:-1], pts[1:]):
        A = np.array([a0, b0]); B = np.array([a1, b1]); d = B - A; L = float(np.hypot(*d)); u = d / L
        t = np.clip((P - A) @ u, 0, L); Q = A + t[:, None] * u; r = P - Q; dist = np.hypot(r[:, 0], r[:, 1])
        sgn = np.sign(u[0] * r[:, 1] - u[1] * r[:, 0]); m = dist < best
        best[m] = dist[m]; sd[m] = (sgn * dist)[m]; al[m] = acc + t[m]; acc += L
    return sd, al
def ellipse_dist(s, z, sc, zc, a, b):
    """approximate signed distance to an ellipse outline (- inside) and arc coordinate"""
    x, y = (s - sc) / a, (z - zc) / b; rho = np.hypot(x, y) + 1e-9
    gx, gy = x / (a * rho), y / (b * rho); d = (rho - 1) / np.maximum(np.hypot(gx, gy), 1e-9)
    th = np.arctan2(y, x); return d, th * 0.5 * (a + b)
# r7 pylon side layout, RH pylon coordinates (STA, WL) on the side faces - re-measured on IMG_9509 with whole-frame cameras (nacelle exit /
# joint ring / louvres + the nacelle's lower silhouette across the frame; mean of 4 solves, spread 1-4 cm): r6's camera folded over
# forward of STA ~8.9, which put the forward seams 0.2-0.7 m too far aft.  Mirror-symmetric -> same layout on both pylons; outboard
# sides INFERRED (the outboard ground photos show the same S1-with-jog / forward vertical pattern).  Ovals are geometry (PYL_Details).
PYL_S1A = [(10.91, 3.490), (10.713, 3.480), (10.596, 3.486), (10.459, 3.482), (10.328, 3.482), (10.142, 3.480), (9.888, 3.477), (9.684, 3.474)]
PYL_S1F = [(9.674, 3.507), (9.513, 3.516), (9.227, 3.524), (8.714, 3.542), (8.274, 3.562), (8.262, 3.587), (7.984, 3.606)]   # small jog up at ~8.27
PYL_DIAG = [(9.27, 3.786), (8.994, 3.777), (8.754, 3.742), (8.416, 3.696), (8.063, 3.633)]     # upper diagonal seam (fwd fairing)
# verticals: polyline (top -> bottom), extent: 'up' = from the ref polyline up to the face top, 'down' = from the ref down to the face
# bottom, 'diag' = from the upper diagonal seam down to the face bottom
PYL_V = [([(10.600, 3.546), (10.596, 3.488)], 'up', PYL_S1A),
         ([(10.346, 3.472), (10.324, 3.350), (10.284, 3.225)], 'down', PYL_S1A),
         ([(9.684, 3.504), (9.674, 3.426), (9.646, 3.346)], 'down', PYL_S1F),
         ([(9.230, 3.524), (9.216, 3.476), (9.194, 3.427)], 'down', PYL_S1F),
         ([(8.080, 3.640), (8.000, 3.603), (7.954, 3.517)], 'diag', PYL_DIAG)]
def ext(pts, e=0.25):
    """polyline extended at both ends by e (m) along its end segments"""
    P = [list(p) for p in pts]
    def go(p, q):
        d = (p[0] - q[0], p[1] - q[1]); L = math.hypot(*d); return (p[0] + d[0] / L * e, p[1] + d[1] / L * e)
    return [go(P[0], P[1])] + [tuple(p) for p in P] + [go(P[-1], P[-2])]
def zline(q, pts):
    """WL of a polyline (ordered by STA either way) at STA q"""
    xs = [p[0] for p in pts]; zs = [p[1] for p in pts]
    if xs[0] > xs[-1]: xs, zs = xs[::-1], zs[::-1]
    return np.interp(q, xs, zs)
PYL_OVALS = []
# ---------------------------------------------------------------------------------------------------------------- WINGS
def wings(S):
    info = {}
    for sfx in ('_L', '_R'):
        # canoes (fixed + moving parts) and aileron fairings: attachment row under the top edge, seam rows either side of the split
        for base, nm in (('WING_FlapCanoe', 'In'), ('WING_FlapCanoe', 'Out'), ('WING_FlapCanoe', 'End'), ('WING_AilFairing', 'TabLink'), ('WING_AilFairing', 'Horn')):
            fw = S.tex('%sFwd_%s%s' % (base, nm, sfx)); af = S.tex('%sAft_%s%s' % (base, nm, sfx))
            if fw is None or af is None: continue
            split = 0.5 * (fw[1][:, 1].max() + af[1][:, 1].min())
            for (ii, X, Nn), part in ((fw, 'fwd'), (af, 'aft')):
                tm = S.texel_m(ii); sig = 0.85 * tm; sj = 0.75 * tm
                side = np.abs(Nn[:, 0]) > 0.45; u, v = X[:, 1], X[:, 2]
                top = binned_max(u[side], v[side], 0.01, u.min(), u.max())
                d = v - (top(u) - 0.013); heads(S.R, ii, d, u, 0.025, sig, side & (u > u.min() + 0.02) & (u < u.max() - 0.01))
                # seam: groove on the split + a row 12 mm from it on each part, heads along WL (sides) / BL (bottom)
                ds = X[:, 1] - split; off = -0.012 if part == 'fwd' else 0.012
                skin = np.abs(Nn[:, 1]) < 0.6
                along = np.where(side, v, X[:, 0]); heads(S.R, ii, ds - off, along, 0.025, sig, skin)
                # r4 (the author's in-flight canoe photo IMG_9511, reference only): the canoe / fairing SIDES carry more rows than the top
                # attachment row - two lengthwise rows at 1/3 and 2/3 of the side height and vertical rows at the internal frames
                # (every 150 mm from the split, 22 mm inside the top / bottom) - spacings ESTIMATED from the photo, not measured
                if base == 'WING_FlapCanoe':
                    # r5 (review of the r4 zoom renders): one fastener where a lengthwise row crosses a frame row (r4 put a frame-row
                    # head up to 14 mm off the lengthwise head -> doubled blobs); lengthwise rows only on the near-vertical side
                    # (|n_x| > 0.7), parallel to the top edge (r4 ran them at a fraction of the local height, i.e. up the tapering
                    # tail), distance measured perpendicular to the row; the lengthwise pitch (30 mm) is anchored at the split so every 5th head lies on a frame
                    bot = binned_min(u[side], v[side], 0.01, u.min(), u.max())
                    hgt = np.maximum(top(u) - bot(u), 0.02)
                    sgn = 1.0 if part == 'aft' else -1.0
                    vside = np.abs(Nn[:, 0]) > 0.7
                    rows_v = []
                    nearsp = side & (np.abs(u - split) < 0.06)
                    href = float(np.median(hgt[nearsp])) if nearsp.sum() > 20 else float(np.median(hgt[side]))
                    for frac in (0.36, 0.68):
                        # rows parallel to the top edge (stringer-like) at 36 / 68 % of the side height next to the split; they end
                        # where they come within 22 mm of the bottom edge
                        g = lambda q, f=frac: top(q) - f * href
                        gv = g(u); slope = (g(u + 0.005) - g(u - 0.005)) / 0.010
                        ok = side & vside & (u > u.min() + 0.03) & (u < u.max() - 0.03) & (href > 0.12) & (np.abs(slope) < 0.3) & (gv > bot(u) + 0.022)
                        heads(S.R, ii, (v - gv) / np.sqrt(1 + slope * slope), sgn * (u - split), 0.030, sig, ok)
                        rows_v.append((gv, ok))
                    fr = split + sgn * 0.150 * np.round((u - split) / (sgn * 0.150))
                    inside = side & (v < top(u) - 0.022) & (v > bot(u) + 0.022) & (np.abs(u - split) > 0.07)
                    for gv, ok in rows_v:
                        inside &= ~(ok & (np.abs(v - gv) < 0.018))
                    heads(S.R, ii, u - fr, v, 0.028, sig, inside)
                # r2: no groove - the fwd / aft split is a real geometric gap already (r1's groove read as a raised bead next to it)
                info['%s%s%s_%s' % (base[5:], nm, sfx, part)] = {'texel_mm': round(tm * 1000, 2), 'n': int(len(ii))}
        # flap-shroud lip on the lower skin (flap span, not over the pylon): rows 10 / 45 mm ahead of the lip edge
        r = S.tex('WING_Main', ['M_Blockout', 'M_Control'])
        ii, X, Nn = r; bl = np.abs(X[:, 0]); sd = 1 if sfx == '_L' else -1
        lo = (Nn[:, 2] < -0.35) & (np.sign(X[:, 0]) == sd) & (bl > 1.05) & (bl < 6.80) & ~((bl > 3.33) & (bl < 3.78)) & (X[:, 1] > 10.3)
        tm = S.texel_m(ii[lo]); sig = 0.85 * tm
        lip = binned_max(bl[lo], X[lo, 1], 0.02, 1.05, 6.80, 4)
        d = X[:, 1] - lip(bl)
        heads(S.R, ii, d + 0.010, bl, 0.022, sig, lo & (d < 0.005)); heads(S.R, ii, d + 0.045, bl, 0.030, sig, lo & (d < 0.005))
        info['shroud' + sfx] = {'texel_mm': round(tm * 1000, 2), 'lip_sta_at_bl5': round(float(lip(np.array([5.0]))[0]), 3)}
    return info
# ---------------------------------------------------------------------------------------------------------------- NACELLES
def nacelles(S):
    info = {}
    for sfx in ('_L', '_R'):
        py = S.tex('PYL_Pylon' + sfx, ['M_NacPaint', 'M_Blockout', 'M_Control']); ff = S.tex('PYL_FlapFairing' + sfx)
        if py is None or ff is None: continue
        split = 0.5 * (py[1][:, 1].max() + ff[1][:, 1].min())
        for (ii, X, Nn), part in ((py, 'pylon'), (ff, 'tail')):
            tm = S.texel_m(ii); sig = 0.85 * tm; sj = 0.75 * tm; side = np.abs(Nn[:, 0]) > 0.35; u, v = X[:, 1], X[:, 2]
            ds = u - split; off = -0.012 if part == 'pylon' else 0.012
            skin = np.abs(Nn[:, 1]) < 0.6
            # r2: side faces only (r1's row jogged where it turned onto the keel) and no groove (the pylon / flap-fairing split is a real gap)
            heads(S.R, ii, ds - off, v, 0.025, sig, skin & side)
            if part == 'tail':      # tail cone of the aft fairing: top attachment row under the wing / flap
                top = binned_max(u[side], v[side], 0.01, u.min(), u.max()); d = v - (top(u) - 0.013)
                heads(S.R, ii, d, u, 0.025, sig, side & (u > u.min() + 0.02) & (u < u.max() - 0.03))
            info['%s%s' % (part, sfx)] = {'texel_mm': round(tm * 1000, 2), 'split': round(float(split), 3)}
        # ---- r6: pylon side panels (both side faces of both pylons).  The deployed map carries an older, estimated layout there (vertical
        # seams at STA 9.95 / 9.05 / 8.25 and one rivet row 3-8 cm off the photo seam) - its texels are reset to flat / smooth first
        # (S.erase, applied in compose) and the photo layout is drawn instead.
        ii, X, Nn = py; tm = S.texel_m(ii); sig = 0.85 * tm; sj = 0.75 * tm
        sx = Nn[:, 0] * (1 if sfx == '_L' else -1)            # + = outboard side
        face = np.abs(Nn[:, 0]) > 0.85; u, v = X[:, 1], X[:, 2]
        lo = binned_min(u[face], v[face], 0.01, u[face].min(), u[face].max()); hi = binned_max(u[face], v[face], 0.01, u[face].min(), u[face].max())
        inner = face & (u > 7.62) & (u < 10.88)                       # the whole side face (old seams ran to its edges)
        S.erase.append(ii[inner])
        on = face & (v > lo(u) + 0.004) & (v < hi(u) - 0.004) & (u < 10.885)
        for pts in (PYL_S1A, PYL_S1F, PYL_DIAG):
            d, al = poly_dist(u, v, pts); seg = on & (u <= max(p[0] for p in pts) + 0.002) & (u >= min(p[0] for p in pts) - 0.002)
            groove(S.J, ii, d, sj, seg)
            ro = 0.013 if pts is not PYL_DIAG else 0.012
            heads(S.R, ii, d - ro, al, 0.035, sig, seg); heads(S.R, ii, d + ro, al, 0.035, sig, seg)
        for pts, way, ref in PYL_V:
            ztop = zline(pts[0][0], ref)
            if way == 'up': seg = on & (v >= zline(u, ref))
            elif way == 'down': seg = on & (v <= zline(u, ref))
            else: seg = on & (v <= zline(u, ref)) & (u <= max(p[0] for p in ref) + 0.002)
            d, al = poly_dist(u, v, ext(pts)); seg = seg & (np.abs(d) < 0.06)
            groove(S.J, ii, d, sj, seg)
            near_ref = np.abs(v - zline(u, ref)) > 0.02
            heads(S.R, ii, d - 0.012, al, 0.035, sig, seg & near_ref); heads(S.R, ii, d + 0.012, al, 0.035, sig, seg & near_ref)
        insd = on & (sx < 0)                                   # inboard side only (photo)
        for sc_, zc, a, b in PYL_OVALS:
            d, al = ellipse_dist(u, v, sc_, zc, a, b); near = insd & (np.abs(d) < 0.05)
            groove(S.J, ii, d, sj, near); heads(S.R, ii, d + 0.012, al, 0.030, sig, near)
        info['pylon_layout' + sfx] = {'face_texels': int(face.sum()), 'erased': int(inner.sum()), 'texel_mm': round(tm * 1000, 2)}
    return info
# ---------------------------------------------------------------------------------------------------------------- compose
def compose(S, K):
    cov = S.cov.reshape(N, N); J = S.J.reshape(N, N); Rr = S.R.reshape(N, N)
    dist, (iy, ix) = ndimage.distance_transform_edt(~cov, return_indices=True); far = dist > 8
    J = J[iy, ix]; J[far] = 0; Rr = Rr[iy, ix]; Rr[far] = 0          # bleed into the gutter like r1
    h = -0.45 * J + 0.30 * Rr
    gx = np.zeros_like(h); gy = np.zeros_like(h); gx[:, 1:-1] = (h[:, 2:] - h[:, :-2]) / 2; gy[1:-1, :] = (h[2:, :] - h[:-2, :]) / 2
    sx = -120.0 * gx / 127.5; sy = -120.0 * gy / 127.5
    N0 = np.asarray(Image.open(TEX + 'DO328_%s_NORM.PNG' % K).convert('RGB')).astype(np.float64)
    ER = np.concatenate(S.erase) if S.erase else np.zeros(0, np.int64)
    if len(ER):
        N0r = N0.reshape(-1, 3); N0r[ER] = (128.0, 128.0, 255.0)        # r6: old pylon side detail reset to a flat normal
    n0 = (N0 - 127.5) / 127.5; nz = np.maximum(n0[..., 2], 0.2)
    vx = n0[..., 0] / nz + sx; vy = n0[..., 1] / nz + sy; L = np.sqrt(vx * vx + vy * vy + 1)
    enc = np.clip(np.round(127.5 + 127.5 * np.stack([vx / L, vy / L, 1 / L], -1)), 0, 255).astype(np.uint8)
    chg = (np.abs(sx) > 1e-6) | (np.abs(sy) > 1e-6); enc[~chg] = N0.astype(np.uint8)[~chg]          # untouched texels stay bit-identical
    Image.fromarray(enc).save('%s/DO328_%s_NORM.PNG' % (OUT, K))
    # AO: every fastener / joint in the final map (deployed v1.61 rows + the new ones) - from the slope magnitude of the final normal,
    # so the rows read from the cabin; ~15 % at a head, ~20 % in a joint; only where the set is painted (COMP G / B untouched)
    C0 = np.asarray(Image.open(TEX + 'DO328_%s_COMP.PNG' % K).convert('RGB')).copy()
    if len(ER):                                                         # r6: ... and its old rivet / seam AO removed (grey closing 9 texels
        msk = np.zeros(N * N, bool); msk[ER] = True; msk = msk.reshape(N, N)    # = 2 cm: drops dark features narrower than that, keeps
        lab, nl = ndimage.label(ndimage.binary_dilation(msk, iterations=6))      # the broad baked shading), per UV island crop
        for sl in ndimage.find_objects(lab):
            r0 = C0[sl][..., 0]; rc = ndimage.grey_closing(r0, size=(9, 9)); m = msk[sl]
            sub = C0[sl]; sub[..., 0] = np.where(m, rc, r0); C0[sl] = sub
    fin = (enc.astype(np.float64) - 127.5) / 127.5; slope = np.hypot(fin[..., 0], fin[..., 1]) / np.maximum(fin[..., 2], 0.2)
    occ = np.clip(slope / 0.35, 0, 1) ** 0.8
    occ = ndimage.gaussian_filter(occ, 0.6); occ[~cov] = 0
    # r2: + a direct term on the NEW heads (0.14 at a head centre) so the rows also read in the wing's shadow, where the normal map
    # alone shows next to nothing (r1 renders: canoe / shroud rows invisible under sky light)
    ao = np.clip(1.0 - 0.22 * occ - 0.14 * ndimage.gaussian_filter(Rr, 0.5), 0.65, 1.0)
    C1 = C0.copy(); C1[..., 0] = np.clip(np.round(C0[..., 0].astype(np.float64) * ao), 0, 255).astype(np.uint8)
    Image.fromarray(C1).save('%s/DO328_%s_COMP.PNG' % (OUT, K))
    pv = np.clip(0.5 - 0.9 * J + 0.6 * Rr, 0, 1); Image.fromarray((pv * 255).astype(np.uint8)).save('%s/_new_%s.png' % (OUT, K))
    return {'new_joint_texels': int((J > 0.2).sum()), 'new_fastener_texels': int((Rr > 0.2).sum()), 'norm_texels_changed': int(chg.sum()),
            'ao_texels_lt_0.95': int((ao < 0.95).sum())}
if __name__ == '__main__':
    REP = {}
    for K, fn in (('WNG', wings), ('NAC', nacelles)):
        S = Set(K); info = fn(S); info.update(compose(S, K)); REP[K] = info; print(K, json.dumps(info)[:1500], flush=True)
    json.dump(REP, open(OUT + '/wu_maps_report.json', 'w'), indent=1)
