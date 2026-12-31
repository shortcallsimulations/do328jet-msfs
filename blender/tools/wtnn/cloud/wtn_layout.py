# WINGS / TAIL / NACELLES panel lines + fastener rows -> 4K height layers + normal maps (r1, 2026-11-13).
# the author: "continue with the substance painter work" (the exterior list: panel-line / rivet normal maps for wings, tail, nacelles first).
# Same conventions as the FUSELAGE skin maps (tools/skin/raster_r4.py): Gaussian profiles about 0.74 texel wide, joints = grooves
# (height file 0.5 - 0.45 J), fasteners = raised heads (0.5 + 0.30 R); 16-bit height PNGs 0.5 = flat.  The normal is composed here with
# the height-to-normal gain measured on the deployed DO328_FUS_NORM (Painter export, DirectX: n = 127.5 - 120 * central-difference
# gradient of the height file, both channels) so the three sets read like the fuselage.
# Texels: /tmp/claude-0/wtnn_<K>_{tid,pos,nrm} (rast_sets.py, object dump wtn_objdump.npz, frame 0).  Layout = documented structure
# (TMJ Structures 53/55/57) with ESTIMATED positions where no drawing gives them; see wtn_layout_r1.md.
#   python3 wtn_layout.py <WNG|TAIL|NAC|all> <out dir>
import sys, os, json, math, time, numpy as np
from PIL import Image
from scipy import ndimage
N = 4096; OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
D = np.load('/home/claude/do328/wtnn/wtn_objdump.npz'); NAMES = [str(x) for x in D['names']]; OBJ = D['OBJ']; MATS = [str(x) for x in D['mats']]; MAT = D['MAT']
def gauss(d, s): return np.exp(-0.5 * (d / s) ** 2)
class Acc:
    """per-texel accumulators for one set: joints (grooves) and fasteners (heads); max-combined like raster_r4"""
    def __init__(s, K):
        pre = '/tmp/claude-0/wtnn_%s' % K
        s.tid = np.fromfile(pre + '_tid.i32', np.int32); s.idx = np.load(pre + '_idx.npy')
        s.pos = np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3); s.nrm = np.memmap(pre + '_nrm.f32', np.float32, 'r').reshape(-1, 3)
        s.J = np.zeros(N * N, np.float32); s.R = np.zeros(N * N, np.float32); s.cov = s.tid >= 0
        s.obj = np.full(N * N, -1, np.int32); s.obj[s.cov] = OBJ[s.idx[s.tid[s.cov]]]; s.mat = np.full(N * N, -1, np.int32); s.mat[s.cov] = MAT[s.idx[s.tid[s.cov]]]
    def texels(s, names, mats=None):
        ids = [NAMES.index(n) for n in names if n in NAMES]; m = np.isin(s.obj, ids)
        if mats is not None: m &= np.isin(s.mat, [MATS.index(x) for x in mats if x in MATS])
        ii = np.nonzero(m)[0]; return ii, np.asarray(s.pos[ii], np.float64), np.asarray(s.nrm[ii], np.float64)
# ------------------------------------------------------------------------------------------------------------------------------ WINGS
# Planform (Model Reference, wing_geom v6): LE STA 9.170 to the kink BL 4.079, swept 7.36 deg to 9.822 at BL 9.200; TE 11.488 to BL 3.559,
# straight to 11.166 at the tip (BL 10.488).  Ribs (TMJ Structures 5.2: centre wing ribs 0-11, outer 11-26, pylon between 9 and 11, flaps
# rib 3-18, ailerons outer wing, LE parts 4-8 / 8-pylon / pylon-12 / 12-18 / 18-24, TE sections 4-9 / 9-15 / 15-18 / 18-26; TMJ FC "Y 6880 just
# outboard of rib 18") fitted to the model: rib 4 = boot start 1.36, rib 9 / 11 = pylon sides 3.40 / 3.71, rib 18 = flap end / aileron
# start 6.83, rib 24 = boot end 9.18, rib 26 = aileron end 9.96; equal pitch between those (ESTIMATED).
RIB = {3: 0.952}
for a, b, ra, rb in ((1.36, 3.40, 4, 9), (3.71, 6.83, 11, 18), (6.83, 9.18, 18, 24)):
    for k in range(ra, rb + 1): RIB[k] = a + (b - a) * (k - ra) / (rb - ra)
RIB[10] = 0.5 * (RIB[9] + RIB[11]); RIB[25] = RIB[24] + (RIB[24] - RIB[23]); RIB[26] = 9.96
def LE(bl): return np.where(bl <= 4.079, 9.170, 9.170 + (bl - 4.079) * math.tan(math.radians(7.36)))
def TE(bl): return np.where(bl <= 3.559, 11.488, 11.488 - (bl - 3.559) * (11.488 - 11.166) / (10.488 - 3.559))
FS_FRAC = 0.15                       # front spar = LE-part attachment line (ESTIMATED 15 % chord, LE parts carry the boots)
RS_STA = 10.662                      # rear spar (Flight Controls drawing dashed line, spoiler hinge brackets)
def FS(bl): return LE(bl) + FS_FRAC * (TE(bl) - LE(bl))
def wings(A):
    px = 1.0 / 385.0; SJ = 0.74 * px; SR = 0.74 * px; SS = 1.0 * px            # WINGS template 385 px/m
    ii, X, Nn = A.texels(['WING_Main'], ['M_Blockout', 'M_Control'])
    bl = np.abs(X[:, 0]); sta = X[:, 1]; up = Nn[:, 2] > 0.35; lo = Nn[:, 2] < -0.35; skin = up | lo
    fs = FS(bl); rs = RS_STA; J = np.zeros(len(ii)); R = np.zeros(len(ii)); info = {'ribs': {k: round(v, 3) for k, v in sorted(RIB.items())}}
    def row_span(m, off_sta, pitch, sig, b0, b1):      # spanwise row at STA = off_sta(bl), heads every pitch along BL
        mm = m & (bl >= b0) & (bl <= b1)
        d = np.abs(sta[mm] - off_sta[mm] if np.ndim(off_sta) else sta[mm] - off_sta); al = np.abs(bl[mm] - pitch * np.round(bl[mm] / pitch))
        R[mm] = np.maximum(R[mm], gauss(np.hypot(d, al), sig) * (d < 6 * sig))
    def joint_span(m, at, b0, b1):
        mm = m & (bl >= b0) & (bl <= b1); d = np.abs(sta[mm] - (at[mm] if np.ndim(at) else at)); J[mm] = np.maximum(J[mm], gauss(d, SJ))
    def row_chord(m, at_bl, s0, s1, pitch, sig):       # chordwise row at BL = at_bl between STA s0(bl) and s1(bl)
        idx = np.nonzero(m & (np.abs(bl - at_bl) < 6 * sig))[0]; a0 = s0(bl[idx]) if callable(s0) else s0; a1 = s1(bl[idx]) if callable(s1) else s1
        ok = (sta[idx] >= a0) & (sta[idx] <= a1); idx = idx[ok]
        d = np.abs(bl[idx] - at_bl); al = np.abs(sta[idx] - pitch * np.round(sta[idx] / pitch))
        R[idx] = np.maximum(R[idx], gauss(np.hypot(d, al), sig))
    def joint_chord(m, at_bl, s0, s1):
        idx = np.nonzero(m & (np.abs(bl - at_bl) < 6 * SJ))[0]; a0 = s0(bl[idx]) if callable(s0) else s0; a1 = s1(bl[idx]) if callable(s1) else s1
        idx = idx[(sta[idx] >= a0) & (sta[idx] <= a1)]; J[idx] = np.maximum(J[idx], gauss(np.abs(bl[idx] - at_bl), SJ))
    r4, r11, r18, r24, r26 = RIB[4], RIB[11], RIB[18], RIB[24], RIB[26]
    for m in (up, lo):
        # front spar: LE-part joint + screw row on the box side + spar-cap rivet row (LE parts rib 4-24; the tip carries on to rib 26)
        joint_span(m, fs, r4, r26); row_span(m, fs + 0.012, 0.050, SS, r4, r26); row_span(m, fs + 0.035, 0.025, SR, RIB[3], r26)
        # rear spar: TE-panel joint, screws (sections 1-3, inner three upper panels screwed) / rivets (section 4), spar-cap rivet row
        joint_span(m, rs, RIB[3], r26); row_span(m, rs + 0.012, 0.050, SS, RIB[3], r18); row_span(m, rs + 0.012, 0.025, SR, r18, r26)
        row_span(m, rs - 0.035, 0.025, SR, RIB[3], r26)
        # ribs: one rivet row each across the box (spar caps to spar caps); centre / outer wing joint at rib 11 (groove + 2 rows)
        for k, b in RIB.items():
            if k < 3 or k == 10: continue
            row_chord(m, b, lambda x: FS(x) + 0.05, lambda x: RS_STA - 0.05, 0.030, SR)
        joint_chord(m, r11, lambda x: FS(x), lambda x: RS_STA); row_chord(m, r11 - 0.02, FS, lambda x: RS_STA, 0.025, SR); row_chord(m, r11 + 0.02, FS, lambda x: RS_STA, 0.025, SR)
        # LE-part joints (rib 8, pylon sides 9 / 11, 12, 18, 24) between the boot and the front spar; TE-section joints (9, 15, 18) aft of the rear spar
        for k in (8, 9, 11, 12, 18, 24): joint_chord(m, RIB[k], lambda x: LE(x) + 0.10, FS)
        for k in (4, 9, 15, 18):
            joint_chord(m, RIB[k], lambda x: RS_STA, TE)
            if k <= 18: row_chord(m, RIB[k] - 0.012, lambda x: RS_STA + 0.02, TE, 0.050, SS); row_chord(m, RIB[k] + 0.012, lambda x: RS_STA + 0.02, TE, 0.050, SS)
        # wing tip (composite, screwed to rib 26)
        joint_chord(m, r26, LE, TE); row_chord(m, r26 - 0.015, lambda x: LE(x) + 0.03, lambda x: TE(x) - 0.03, 0.050, SS)
    A.J[ii] = np.maximum(A.J[ii], J); A.R[ii] = np.maximum(A.R[ii], R)
    info['texels'] = int(len(ii)); info['skin_texels'] = int(skin.sum()); return info
# ------------------------------------------------------------------------------------------------------------------------------ helpers
def poly_dist(u, v, pts):
    """perpendicular distance (m) from points (u, v) to a polyline in the same metric plane, and the arc length along it"""
    best = np.full(u.shape, 1e9); along = np.zeros(u.shape); acc = 0.0
    for (u0, v0), (u1, v1) in zip(pts[:-1], pts[1:]):
        ax, ay = u1 - u0, v1 - v0; L2 = ax * ax + ay * ay; t = np.clip(((u - u0) * ax + (v - v0) * ay) / max(L2, 1e-12), 0, 1)
        dd = np.hypot(u - u0 - t * ax, v - v0 - t * ay); m = dd < best; best = np.where(m, dd, best); along = np.where(m, acc + t * math.sqrt(L2), along); acc += math.sqrt(L2)
    return best, along
def add_row(R, u, v, pts, pitch, sig, sel=None):
    """fastener heads every pitch along the polyline"""
    m = np.ones(len(u), bool) if sel is None else sel
    idx = np.nonzero(m)[0]
    if len(idx) == 0: return
    d, al = poly_dist(u[idx], v[idx], pts); al0 = np.abs(al - pitch * np.round(al / pitch))
    # no heads beyond the ends
    tot = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])); endok = (al > -1e-9) & (al < tot + 1e-9)
    g = gauss(np.hypot(d, al0), sig) * (d < 6 * sig) * endok; R[idx] = np.maximum(R[idx], g)
def add_joint(J, u, v, pts, sig, sel=None):
    m = np.ones(len(u), bool) if sel is None else sel
    idx = np.nonzero(m)[0]
    if len(idx) == 0: return
    d, _ = poly_dist(u[idx], v[idx], pts); J[idx] = np.maximum(J[idx], gauss(d, sig))
def line(f, a, b, n=40):
    t = np.linspace(a, b, n); return np.stack([t, f(t)], 1) if not isinstance(f(t), tuple) else None
# ------------------------------------------------------------------------------------------------------------------------------ TAIL
# Composite tail (TMJ Structures 4.2): CFRP box spars; the leading edges are screwed to the front spars (de-icer boots on them); HT
# connection fittings riveted to the top / bottom panels; elevator and rudder = composite box spar + nose fairing riveted to it.
# Fin LE (Model Reference v8) (18.468, 4.458) -> (20.592, 7.187); rudder forward edge from the model: 20.162 + 0.5207 (WL - 4.0);
# HT LE 20.599 + 0.1993 |BL|, HT box aft edge STA 21.94, elevator hinge fittings at |BL| 0.59 / 0.90 / 2.59 / 3.00 (model).
# Front spar = LE + 15 % of the box chord (ESTIMATED, as the wing); rear spar rows 0.06 ahead of the hinge line.
def tail(A):
    px = 1.0 / 380.0; SJ = 0.74 * px; SR = 0.74 * px; SS = 1.0 * px; info = {}
    def finLE(w): return 18.468 + (w - 4.458) * (20.592 - 18.468) / (7.187 - 4.458)
    def rudF(w): return 20.162 + (w - 4.0) * 0.5207
    def finFS(w): return finLE(w) + 0.15 * (rudF(w) - finLE(w))
    ii, X, Nn = A.texels(['EMP_Fin'], ['M_Blockout', 'M_Control']); side = np.abs(Nn[:, 0]) > 0.6
    J = np.zeros(len(ii)); R = np.zeros(len(ii)); u, v = X[:, 1], X[:, 2]
    w = np.linspace(3.40, 6.95, 60)
    add_joint(J, u, v, np.stack([finFS(w), w], 1), SJ, side); add_row(R, u, v, np.stack([finFS(w) + 0.012, w], 1), 0.050, SS, side)
    add_row(R, u, v, np.stack([finFS(w) + 0.035, w], 1), 0.025, SR, side); add_row(R, u, v, np.stack([rudF(w) - 0.06, w], 1), 0.025, SR, side)
    A.J[ii] = np.maximum(A.J[ii], J); A.R[ii] = np.maximum(A.R[ii], R); info['fin'] = int(side.sum())
    def htLE(b): return 20.599 + 0.1993 * b
    HT_AFT = 21.94
    def htFS(b): return htLE(b) + 0.15 * (HT_AFT - htLE(b))
    ii, X, Nn = A.texels(['EMP_HT'], ['M_Blockout', 'M_Control']); sk = np.abs(Nn[:, 2]) > 0.5
    J = np.zeros(len(ii)); R = np.zeros(len(ii)); u, v = np.abs(X[:, 0]), X[:, 1]
    b = np.linspace(0.27, 3.30, 60)
    add_joint(J, u, v, np.stack([b, htFS(b)], 1), SJ, sk); add_row(R, u, v, np.stack([b, htFS(b) + 0.012], 1), 0.050, SS, sk)
    add_row(R, u, v, np.stack([b, htFS(b) + 0.035], 1), 0.025, SR, sk); add_row(R, u, v, np.array([[0.27, HT_AFT - 0.06], [3.30, HT_AFT - 0.06]]), 0.025, SR, sk)
    for hb in (0.59, 0.90, 2.59, 3.00):
        for o in (-0.025, 0.025): add_row(R, u, v, np.array([[hb + o, htFS(hb) + 0.05], [hb + o, HT_AFT - 0.06]]), 0.025, SR, sk)
    A.J[ii] = np.maximum(A.J[ii], J); A.R[ii] = np.maximum(A.R[ii], R); info['ht'] = int(sk.sum())
    # elevators / rudder: nose fairing riveted to the box spar, 0.07 aft of the forward edge
    ii, X, Nn = A.texels(['EMP_Elevator_L', 'EMP_Elevator_R'], ['M_Blockout', 'M_Control']); sk = np.abs(Nn[:, 2]) > 0.5
    R = np.zeros(len(ii)); add_row(R, np.abs(X[:, 0]), X[:, 1], np.array([[0.20, 22.02], [3.30, 22.02]]), 0.025, SR, sk); A.R[ii] = np.maximum(A.R[ii], R)
    ii, X, Nn = A.texels(['EMP_Rudder'], ['M_Blockout', 'M_Control']); sk = np.abs(Nn[:, 0]) > 0.6
    w = np.linspace(3.50, 7.40, 40); R = np.zeros(len(ii)); add_row(R, X[:, 1], X[:, 2], np.stack([rudF(w) + 0.10, w], 1), 0.025, SR, sk); A.R[ii] = np.maximum(A.R[ii], R)
    return info
# ------------------------------------------------------------------------------------------------------------------------------ NACELLES
# Pylon (TMJ Structures 3: box of two milled side walls riveted to the upper / lower horizontal walls; removable side panels; titanium
# horizontal wall = firewall in the lower part) + photos (wing view: fastener rows along the top, bottom and part height of each pylon
# side, vertical panel joints).  Apron: cowl-door hinge rows along both edges.  Afterbody: ring of screws at its front joint.
# Vertical pylon panel joints at STA 8.25 / 9.05 / 9.95 and the mid row at 40 % height are ESTIMATED.
NAC_C = {1: (3.556, 2.858), -1: (-3.556, 2.858)}
def nacelles(A):
    px = 1.0 / 451.0; SJ = 0.74 * px; SR = 0.74 * px; SS = 1.0 * px; info = {}
    for sd in (1, -1):
        sfx = '_L' if sd > 0 else '_R'
        ii, X, Nn = A.texels(['PYL_Pylon' + sfx], ['M_NacPaint', 'M_Blockout', 'M_Control']); sk = np.abs(Nn[:, 0]) > 0.5
        J = np.zeros(len(ii)); R = np.zeros(len(ii)); u, v = X[:, 1], X[:, 2]
        st = np.arange(7.60, 10.85, 0.05); top = []; bot = []
        for s_ in st:
            m = sk & (np.abs(u - s_) < 0.03)
            top.append(v[m].max() if m.sum() > 20 else np.nan); bot.append(v[m].min() if m.sum() > 20 else np.nan)
        top = np.array(top); bot = np.array(bot); ok = np.isfinite(top) & np.isfinite(bot); st, top, bot = st[ok], top[ok], bot[ok]
        top = ndimage.median_filter(top, 5); bot = ndimage.median_filter(bot, 5)
        for f in (lambda t, b_: t - 0.025, lambda t, b_: b_ + 0.025, lambda t, b_: b_ + 0.40 * (t - b_)):
            add_row(R, u, v, np.stack([st, f(top, bot)], 1), 0.040, SS, sk)
        for js in (8.25, 9.05, 9.95):
            k = np.argmin(np.abs(st - js)); add_joint(J, u, v, np.array([[js, bot[k] + 0.01], [js, top[k] - 0.01]]), SJ, sk)
            for o in (-0.012, 0.012): add_row(R, u, v, np.array([[js + o, bot[k] + 0.02], [js + o, top[k] - 0.02]]), 0.040, SS, sk)
        A.J[ii] = np.maximum(A.J[ii], J); A.R[ii] = np.maximum(A.R[ii], R); info['pylon' + sfx] = int(sk.sum())
        # apron: hinge rows 15 mm inside both edges
        ii, X, Nn = A.texels(['NAC_Apron' + sfx]); R = np.zeros(len(ii)); u, v = X[:, 1], X[:, 0] - NAC_C[sd][0]
        st = np.arange(7.70, 9.40, 0.05); lo_ = []; hi_ = []
        for s_ in st:
            m = np.abs(u - s_) < 0.03; lo_.append(v[m].min() if m.sum() > 20 else np.nan); hi_.append(v[m].max() if m.sum() > 20 else np.nan)
        lo_ = np.array(lo_); hi_ = np.array(hi_); ok = np.isfinite(lo_) & np.isfinite(hi_)
        add_row(R, u, v, np.stack([st[ok], lo_[ok] + 0.015], 1), 0.040, SS); add_row(R, u, v, np.stack([st[ok], hi_[ok] - 0.015], 1), 0.040, SS)
        A.R[ii] = np.maximum(A.R[ii], R); info['apron' + sfx] = int(len(ii))
        # afterbody: front joint screw ring (STA of its forward edge + 0.02), along the circumference about the nacelle axis
        ii, X, Nn = A.texels(['NAC_Afterbody' + sfx]); R = np.zeros(len(ii))
        ang = np.arctan2(X[:, 2] - NAC_C[sd][1], X[:, 0] - NAC_C[sd][0]); rr = np.hypot(X[:, 2] - NAC_C[sd][1], X[:, 0] - NAC_C[sd][0])
        s0 = X[:, 1].min(); out = (Nn[:, 0] * np.cos(ang) + Nn[:, 2] * np.sin(ang)) > 0.5
        d = np.abs(X[:, 1] - (s0 + 0.02)); arc = ang * rr; al = np.abs(arc - 0.040 * np.round(arc / 0.040))
        g = gauss(np.hypot(d, al), SS) * (d < 6 * SS) * out; R = np.maximum(R, g); A.R[ii] = np.maximum(A.R[ii], R); info['afterbody' + sfx] = round(float(s0), 3)
    return info
# ------------------------------------------------------------------------------------------------------------------------------ output
def finish(A, K):
    cov = A.cov.reshape(N, N); J = A.J.reshape(N, N); R = A.R.reshape(N, N)
    dist, (iy, ix) = ndimage.distance_transform_edt(~cov, return_indices=True); far = dist > 8
    J = J[iy, ix]; J[far] = 0; R = R[iy, ix]; R[far] = 0
    hJ = np.clip(0.5 - 0.45 * J, 0, 1); hR = np.clip(0.5 + 0.30 * R, 0, 1)
    Image.fromarray((hJ * 65535).astype(np.uint16)).save('%s/%s_joints_h16.png' % (OUT, K)); Image.fromarray((hR * 65535).astype(np.uint16)).save('%s/%s_fasteners_h16.png' % (OUT, K))
    h = (hJ - 0.5) + (hR - 0.5)
    gx = np.zeros_like(h); gy = np.zeros_like(h); gx[:, 1:-1] = (h[:, 2:] - h[:, :-2]) / 2; gy[1:-1, :] = (h[2:, :] - h[:-2, :]) / 2
    vx = -120.0 * gx / 127.5; vy = -120.0 * gy / 127.5; vz = np.ones_like(h); L = np.sqrt(vx * vx + vy * vy + vz * vz)
    nm = np.stack([vx / L, vy / L, vz / L], -1); enc = np.clip(np.round(127.5 + 127.5 * nm), 0, 255).astype(np.uint8)
    enc[..., 0][np.abs(vx) < 1e-9] = 128; enc[..., 1][np.abs(vy) < 1e-9] = 128
    Image.fromarray(enc).save('%s/DO328_%s_NORM.PNG' % (OUT, K))
    pv = np.clip(0.5 - 0.9 * J + 0.6 * R, 0, 1); Image.fromarray((pv * 255).astype(np.uint8)).save('%s/_preview_%s.png' % (OUT, K))
    return {'joint_texels': int((J > 0.2).sum()), 'fastener_texels': int((R > 0.2).sum())}
if __name__ == '__main__':
    sel = sys.argv[1]; REP = {}
    for K, fn in (('WNG', wings), ('TAIL', tail), ('NAC', nacelles)):
        if sel not in ('all', K): continue
        t0 = time.time(); A = Acc(K); info = fn(A); info.update(finish(A, K)); info['s'] = round(time.time() - t0, 1); REP[K] = info; print(K, info, flush=True)
    json.dump(REP, open(OUT + '/wtn_layout_report_%s.json' % sel, 'w'), indent=1)
