# FUSELAGE 8K skin detail maps r4 (2026-11-13, v1.57 Painter catch-up; the author: "horizontal lines aren't straight" near the pitot tube,
# "make sure the rivets get corrected near the fix") = raster_r21.py with:
#  - fsurf2: the nose section centre zc(STA) smoothed (it stepped 5-10 mm at 3.75/3.80, 4.30/4.35, 4.80/4.85 where the cockpit
#    glazing cuts the sections) - every constant / traced polar-angle line in the nose inherited those steps
#  - L_NOSE lap = smoothing spline of its traced WL (3D) -> polar angle per 10 mm in the new frame (the lap's +-12 mm rivet rows follow)
#  - nose rivet rows R0 / R1 / R2 = polynomial fits of the traced points converted to the new frame; J_FR10 = quadratic STA(th)
#  (curves: sv/nose_curves_r4.json from nose_curves_r4.py).  Input = the v1.57 dump of the TEXTURED faces only (fus_tex_v157.npz).
# FUSELAGE 8K skin detail maps from skin_layout_v1.json (2026-10-21; r21 copy 2026-10-24: moved service + baggage doors).
# Rasterises the FUSELAGE texture-set triangles (fus_uvdump.npz: world positions + UV_TEX, frame 0) in UV space; for every texel of
# FUS_Fuselage computes STA / polar angle / local radius and evaluates the layout:
#   JOINTS  : skin joints + longitudinal laps (grooves)
#   RIVETS  : measured / drawing rivet rows (frames, laps, cabin + panel rows, nose rows, window rings, door / hatch surrounds)
#   RIVETS_EST : estimated rows (lower fuselage below the measured rows)
# Every other FUSELAGE part is drawn afterwards as blank (outermost-surface rule where the r5 envelope overlaps the skin).
# Output: 16-bit PNGs 8192^2 (0.5 = flat; joints darker, rivets lighter), coverage mask, 2K previews.
import sys, json, math, time, numpy as np
sys.path.insert(0, '/home/claude/do328/skin/sv')
from PIL import Image
import fsurf2 as F
NPZ, OUTD = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 8192
L = json.load(open('/home/claude/do328/skin/sv/skin_layout_v1.json'))
CUT = json.load(open('/home/claude/do328/skin/sv/_cut_bbox.json'))
NC = json.load(open('/home/claude/do328/skin/sv/nose_curves_r4.json'))
for _l in L['laps']:
    if _l['id'] == 'L_NOSE': _l['pts'] = NC['L_NOSE']
for _r in L['stringer_rows']:
    if _r['id'] in NC: _r['pts'] = NC[_r['id']]
for _j in L['joints']:
    if _j['id'] == 'J_FR10': _j['pts'] = NC['J_FR10']
# r21 (2026-10-24): door cut-outs moved - r20 RH service door lowered 0.10 m along the skin (door now WL 1.7306-3.1397), r21 LH baggage
# door lowered 0.2975 m (mean bottom / top edge WL 1.6803 / 3.2889); STA unchanged
CUT['CUTP_DOOR_Service_R'] = [[-1.7, 13.785, 1.7306], [-0.3, 14.425, 3.1397], True]
CUT['CUTP_DOOR_Baggage_L'] = [[0.3, 15.33, 1.6803], [1.7, 16.27, 3.2889], True]
d = np.load(NPZ); P = d['P']; UV = d['UV']; PART = d['PART']; names = list(d['names'])
SKIN = names.index('FUS_Fuselage')
MMPX = 1000.0 / 383.0                       # template density (2.6 mm / px at 8K)
SIG_J = 1.4 * 8192 / N; SIG_R = 1.3 * 8192 / N     # profile sigmas in mm (about half a texel at 8K)
P_FR, P_ROW, P_RING = 22.5, 25.5, 22.5      # rivet pitch (mm) measured on p13
RIV_LO, RIV_HI = 2050.0, 17976.5            # riveted Al fuselage (radome composite, rear fuselage CFRP)
# ---- layout tables ------------------------------------------------------------------------------------------------------------------
FRS = np.array(sorted(f['sta'] for f in L['frames'] if f['sta'] <= RIV_HI))
JOINT_STA = [(j['sta'], j['th']) for j in L['joints'] if 'sta' in j and j['id'] != 'J_FR1'] + [(20676.0, [0, 180])]   # + FR51 tail-cone joint (drawing)
POLY_J = [np.array(j['pts'], float) for j in L['joints'] if 'pts' in j]
# FR10 joint: extend to the keel
POLY_J = [np.vstack([p, [[p[-1, 0] + 5, 180.0]]]) for p in POLY_J]
LAPS = []
for l in L['laps']:
    if 'pts' in l: LAPS.append(np.array(l['pts'], float))
    else: LAPS.append(np.array([[l['sta'][0], l['th']], [l['sta'][1], l['th']]], float))
ROWSETS = []                                 # (sta0, sta1, thetas)
for r in L['stringer_rows']:
    if 'th' in r: ROWSETS.append((r['sta'][0], r['sta'][1], np.array(sorted(r['th']))))
CAB = [r for r in L['stringer_rows'] if r['id'] == 'S_CABIN'][0]
ROWSETS.append((14391.0, RIV_HI, np.array(sorted(CAB['th']))))      # aft cabin FR35-FR45: same rows (estimated) -> kept in the measured layer
POLY_R = [np.array(r['pts'], float) for r in L['stringer_rows'] if 'pts' in r]
EST_TH = np.arange(122.3 + 6.4, 178.0, 6.4)                          # estimated lower rows, cabin spacing continued
def th_of(sta, z):
    best = None
    for t in np.arange(0, 180, 0.25):
        p = F.at(sta / 1000.0, t)
        if p is not None and (best is None or abs(p[2] - z) < abs(best[1] - z)): best = (t, p[2])
    return best[0]
WIN = {1: [], -1: []}
for k, v in CUT.items():
    if k.startswith('CUTC_Win_'):
        side = 1 if k[9] == 'L' else -1
        cy = 0.5 * (v[0][1] + v[1][1]) * 1000; cz = 0.5 * (v[0][2] + v[1][2])
        WIN[side].append((cy, th_of(cy, cz), 0.5 * (v[1][1] - v[0][1]) * 1000, 0.5 * (v[1][2] - v[0][2]) * 1000))
for s in WIN: WIN[s] = np.array(sorted(WIN[s]))
DOORS = {1: [], -1: []}                     # (sta0, sta1, th_top, th_bot) of the cut-out; surround rows 30 mm outside
for k in ('CUTP_DOOR_Main_L', 'CUTP_HATCH_TypeIII_L', 'CUTP_DOOR_Baggage_L', 'CUTP_DOOR_Service_R', 'CUTP_HATCH_TypeIII_R'):
    v = CUT[k]; side = 1 if k.endswith('_L') else -1; ym = 0.5 * (v[0][1] + v[1][1]) * 1000
    DOORS[side].append((v[0][1] * 1000, v[1][1] * 1000, th_of(ym, v[1][2]), th_of(ym, v[0][2])))
for s in DOORS: DOORS[s] = np.array(DOORS[s])
print('frames', len(FRS), 'windows L/R', len(WIN[1]), len(WIN[-1]), 'doors', len(DOORS[1]), len(DOORS[-1]), 'est rows', EST_TH.round(1))
# ---- per-texel evaluation -------------------------------------------------------------------------------------------------------
def gauss(dist, sig): return np.exp(-0.5 * (dist / sig) ** 2)
def poly_dist(s, a, R, pts):
    """distance (mm) from texel (s mm, polar a deg, radius R mm) to a polyline in (sta, th) - metric (s, th*R); also param along (mm)"""
    best = np.full(s.shape, 1e9); along = np.zeros(s.shape); acc = 0.0
    for (s0, t0), (s1, t1) in zip(pts[:-1], pts[1:]):
        ax = s1 - s0; ay = np.radians(t1 - t0) * R; px = s - s0; py = np.radians(a - t0) * R
        L2 = ax * ax + ay * ay; t = np.clip((px * ax + py * ay) / np.maximum(L2, 1e-9), 0, 1)
        dd = np.hypot(px - t * ax, py - t * ay); seg = np.sqrt(L2)
        m = dd < best; best = np.where(m, dd, best); along = np.where(m, acc + t * seg, along); acc = acc + seg
    return best, along
def in_window_zone(s, a, R, side, margin):
    W = WIN[side]; out = np.zeros(s.shape, bool)
    for cy, ct, hs, hz in W:
        out |= (np.abs(s - cy) < hs + margin) & (np.abs(np.radians(a - ct) * R) < hz + margin)
    return out
def in_door_zone(s, a, R, side, margin):
    out = np.zeros(s.shape, bool)
    for y0, y1, tt, tb in DOORS[side]:
        out |= (s > y0 - margin) & (s < y1 + margin) & (np.radians(a - tt) * R > -margin) & (np.radians(a - tb) * R < margin)
    return out
def evaluate(X):
    """X (n,3) world points of FUS_Fuselage texels -> (joint, rivet, rivet_est) in 0..1"""
    s = X[:, 1] * 1000.0; side = np.where(X[:, 0] >= 0, 1, -1)
    zc = np.interp(X[:, 1], F.Y, F.ZC); ax_ = np.abs(X[:, 0]); dz = X[:, 2] - zc
    a = np.degrees(np.arctan2(ax_, dz)); R = np.hypot(ax_, dz) * 1000.0; arc = np.radians(a) * R
    J = np.zeros(len(s)); RV = np.zeros(len(s)); RE = np.zeros(len(s))
    # joints at constant STA
    for js, (t0, t1) in JOINT_STA:
        m = (np.abs(s - js) < 8 * SIG_J) & (a >= t0) & (a <= t1)
        if m.any(): J[m] = np.maximum(J[m], gauss(np.abs(s[m] - js), SIG_J))
    for pts in POLY_J + LAPS:
        m = (s > pts[:, 0].min() - 30) & (s < pts[:, 0].max() + 30) & (a > pts[:, 1].min() - 4) & (a < pts[:, 1].max() + 4)
        if not m.any(): continue
        dd, _ = poly_dist(s[m], a[m], R[m], pts); J[m] = np.maximum(J[m], gauss(dd, SIG_J))
    riv = (s >= RIV_LO) & (s <= RIV_HI)
    holes = np.zeros(len(s), bool)
    for sd in (1, -1):
        m = side == sd
        if m.any(): holes[m] = in_door_zone(s[m], a[m], R[m], sd, 12.0)
    # frame rows (rivets along the arc at P_FR)
    k = np.clip(np.searchsorted(FRS, s), 1, len(FRS) - 1); nf = np.where(np.abs(s - FRS[k - 1]) < np.abs(s - FRS[k]), FRS[k - 1], FRS[k])
    acr = np.abs(s - nf); alo = np.abs(arc - P_FR * np.round(arc / P_FR))
    m = riv & ~holes & (acr < 6 * SIG_R); RV[m] = np.maximum(RV[m], gauss(np.hypot(acr[m], alo[m]), SIG_R))
    # constant-angle row sets (cabin, panels, aft cabin) - not across window / door doublers
    wz = np.zeros(len(s), bool)
    for sd in (1, -1):
        mm_ = side == sd
        if mm_.any(): wz[mm_] = in_window_zone(s[mm_], a[mm_], R[mm_], sd, 35.0) | in_door_zone(s[mm_], a[mm_], R[mm_], sd, 40.0)
    alo_s = np.abs(s - P_ROW * np.round(s / P_ROW))
    for s0, s1, ths in ROWSETS:
        m = riv & ~wz & (s >= s0) & (s <= s1)
        if not m.any(): continue
        kk = np.clip(np.searchsorted(ths, a[m]), 1, len(ths) - 1); nt = np.where(np.abs(a[m] - ths[kk - 1]) < np.abs(a[m] - ths[kk]), ths[kk - 1], ths[kk])
        acr2 = np.abs(np.radians(a[m] - nt) * R[m]); RV[m] = np.maximum(RV[m], gauss(np.hypot(acr2, alo_s[m]), SIG_R) * (acr2 < 6 * SIG_R))
    # estimated lower rows (FR10 .. FR45, below the measured rows)
    m = riv & ~wz & (s >= 4480) & (a > 125)
    if m.any():
        kk = np.clip(np.searchsorted(EST_TH, a[m]), 1, len(EST_TH) - 1); nt = np.where(np.abs(a[m] - EST_TH[kk - 1]) < np.abs(a[m] - EST_TH[kk]), EST_TH[kk - 1], EST_TH[kk])
        acr2 = np.abs(np.radians(a[m] - nt) * R[m]); RE[m] = gauss(np.hypot(acr2, alo_s[m]), SIG_R) * (acr2 < 6 * SIG_R)
    # lap rivet rows (2 rows, +-12 mm) and nose rows (polylines)
    for pts, offs in [(p, (-12.0, 12.0)) for p in LAPS] + [(p, (0.0,)) for p in POLY_R]:
        m = riv & ~wz & (s > pts[:, 0].min() - 40) & (s < pts[:, 0].max() + 40) & (a > pts[:, 1].min() - 5) & (a < pts[:, 1].max() + 5)
        if not m.any(): continue
        dd, al = poly_dist(s[m], a[m], R[m], pts); alo2 = np.abs(al - P_ROW * np.round(al / P_ROW))
        g = np.zeros(m.sum())
        for o in offs: g = np.maximum(g, gauss(np.hypot(np.abs(dd - abs(o)), alo2), SIG_R))
        RV[m] = np.maximum(RV[m], g)
    # window rings (22 mm outside the cut-out, pitch P_RING)
    for sd in (1, -1):
        W = WIN[sd]
        for cy, ct, hs, hz in W:
            m = (side == sd) & (np.abs(s - cy) < hs + 60) & (np.abs(np.radians(a - ct) * R) < hz + 60)
            if not m.any(): continue
            A = hs + 22.0; B = hz + 22.0; ds = s[m] - cy; da = np.radians(a[m] - ct) * R[m]
            rho = np.hypot(ds / A, da / B); phi = np.arctan2(da / B, ds / A); per = math.pi * (3 * (A + B) - math.sqrt((3 * A + B) * (A + 3 * B)))
            rad = np.abs(rho - 1) * min(A, B); alr = phi / (2 * math.pi) * per; alo3 = np.abs(alr - P_RING * np.round(alr / P_RING))
            RV[m] = np.maximum(RV[m], gauss(np.hypot(rad, alo3), SIG_R))
    # door / hatch surrounds: rows 30 mm outside the cut-out edges
    for sd in (1, -1):
        for y0, y1, tt, tb in DOORS[sd]:
            m = (side == sd) & (s > y0 - 60) & (s < y1 + 60)
            if not m.any(): continue
            aa = np.radians(a[m] - tt) * R[m]; hb = np.radians(tb - tt) * R[m]          # 0 at the top edge, hb at the bottom edge
            inside_v = (aa > -30) & (aa < hb + 30); inside_s = (s[m] > y0 - 30) & (s[m] < y1 + 30)
            dv = np.minimum(np.abs(s[m] - (y0 - 30)), np.abs(s[m] - (y1 + 30))); dh = np.minimum(np.abs(aa + 30), np.abs(aa - hb - 30))
            g1 = gauss(np.hypot(dv, np.abs(aa - P_ROW * np.round(aa / P_ROW))), SIG_R) * inside_v
            g2 = gauss(np.hypot(dh, np.abs(s[m] - P_ROW * np.round(s[m] / P_ROW))), SIG_R) * inside_s
            RV[m] = np.maximum(RV[m], np.maximum(g1, g2))
    RV[holes] = 0; RE[holes] = 0
    return J, RV, RE
# ---- rasteriser (r4b: the C rasteriser liv5/rast - the python bbox loop stalled on the door / hatch wall slivers, whose UV bboxes
# span the sheet; last triangle wins, order = skin facing in (blank), skin facing out (layout), every other part (blank) as r21) ----
import subprocess, os
JM = np.zeros(N * N, np.float32); RM = np.zeros(N * N, np.float32); EM = np.zeros(N * N, np.float32); COV = np.zeros(N * N, np.uint8)
t0 = time.time()
sk = np.where(PART == SKIN)[0]; Q = P[sk].astype(np.float64)
nrm = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
cen = Q.mean(1); zc_ = np.interp(cen[:, 1], F.Y, F.ZC); rad = np.stack([cen[:, 0], np.zeros(len(cen)), cen[:, 2] - zc_], 1)
rad /= np.maximum(np.linalg.norm(rad, axis=1), 1e-12)[:, None]; outward = np.abs((nrm * rad).sum(1)) > 0.6
print('skin tris', len(sk), 'outward', int(outward.sum()))
order = np.concatenate([sk[~outward], sk[outward], np.where(PART != SKIN)[0]])
cls = np.concatenate([np.full((~outward).sum(), 2, np.uint8), np.ones(outward.sum(), np.uint8), np.full((PART != SKIN).sum(), 2, np.uint8)])
TT = np.zeros((len(order), 3, 8), np.float32)
TT[:, :, 0] = UV[order][:, :, 0]; TT[:, :, 1] = 1.0 - UV[order][:, :, 1]; TT[:, :, 2:5] = P[order]
pre = '/tmp/claude-0/r4b_FUS'; TT.tofile(pre + '_tris.f32')
subprocess.run(['/home/claude/do328/liv5/rast', str(N), pre + '_tris.f32', str(len(TT)), pre], check=True)
tid = np.fromfile(pre + '_tid.i32', np.int32); cov = np.nonzero(tid >= 0)[0]; COV[cov] = cls[tid[cov]]
sel = cov[COV[cov] == 1]; Pm = np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3)
print('raster %.1f s, covered %d, skin-out texels %d' % (time.time() - t0, len(cov), len(sel)))
for a in range(0, len(sel), 2_000_000):
    ii = sel[a:a + 2_000_000]; j_, r_, e_ = evaluate(np.asarray(Pm[ii], np.float64)); JM[ii] = j_; RM[ii] = r_; EM[ii] = e_
print('layout %.1f s' % (time.time() - t0))
JM = JM.reshape(N, N); RM = RM.reshape(N, N); EM = EM.reshape(N, N); COV = COV.reshape(N, N); del Pm
# ---- dilation into the gutters (8 px) and output -----------------------------------------------------------------------------------
from scipy.ndimage import distance_transform_edt
dist, (diy, dix) = distance_transform_edt(COV == 0, return_indices=True)
far = dist > 8; del dist
def dilate(A):
    out = A[diy, dix]; out[far] = 0; return out
JM = dilate(JM); RM = dilate(RM); EM = dilate(EM); del diy, dix
def save16(A, name, sign, amp):
    v = np.clip(0.5 + sign * amp * A, 0, 1); im = Image.fromarray((v * 65535).astype(np.uint16)); im.save(OUTD + '/' + name)
save16(JM, 'FUSELAGE_skin_joints_h16.png', -1, 0.45); save16(RM, 'FUSELAGE_skin_rivets_h16.png', 1, 0.30); save16(EM, 'FUSELAGE_skin_rivets_est_h16.png', 1, 0.30)
Image.fromarray(((COV > 0) * 255).astype(np.uint8)).save(OUTD + '/FUSELAGE_skin_coverage.png')
pv = np.clip(0.5 - 0.45 * JM + 0.3 * RM + 0.3 * EM, 0, 1)
Image.fromarray((pv * 255).astype(np.uint8)).resize((2048, 2048), Image.BILINEAR).save(OUTD + '/_preview_2k.png')
np.save(OUTD + '/_cov.npy', COV)
print('done %.1f s' % (time.time() - t0))
