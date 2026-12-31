# v1.46 review 5 (the author 2026-10-28, "depth question" -> "Yes try both"):
#   1 lining block: outboard of the glareshield lip end the windshield-bottom shelf (mould4 shelf_fixed) was a 12-13 cm tall vertical face
#     from the slab underside down to the nose at WL 2.803 with a flat bottom -> reads as a box.  The pano (D-CIRJ), the D-CPWF photo
#     ('window trim.jpg') and the UHQ photo all show a sloped, lit top running down from under the rail to a rounded lip at WL ~2.81
#     (gs8 LIP 2.80-2.82), then a short face down to the side panel.  r7: the nose (lip) moves aft by DL and up to ZLIP; every profile
#     point between the slab underside (T1) and the nose moves with it in proportion to its height, so the face above the lip becomes a
#     slope (~55 deg) and the face below the lip stays nearly vertical (bottom corner moves 0.8 DL aft, flat bottom at WL 2.772).
#     DL = DLMAX * ss((bl - 0.69) / 0.05) * (1 - ss((bl - BL_POST) / 0.05)): zero under the navy lip end (|BL| <= 0.69, v6 shell
#     untouched), full from ~0.74, back to zero at the A-post foot so the r6 junction (bridge + morph) is unchanged.
#   2 rail (variant): RAIL_DZ raises the slab-underside plane the cove follows (with the GSEnd5 slab raised by the same ramp elsewhere).
import sys, numpy as np
sys.path[:0] = ['/home/claude/do328/sq142', '/home/claude/do328/sq143', '/home/claude/do328/sq147', '/home/claude/do328/wf']
import mould4 as M4
import mould3 as m3
from mould3 import fillet, _ss
P7 = dict(DLMAX=0.03, DL_BL0=0.69, COVE=1.4, ZLIP=2.815, BL_POST=0.83, RAIL_DZ=0.0, RAIL_BL0=0.47, RAIL_BL1=0.57)
def DL(bl): return P7['DLMAX'] * _ss((bl - P7['DL_BL0']) / 0.05) * (1 - _ss((bl - P7['BL_POST']) / 0.05))
def rail_dz(bl): return P7['RAIL_DZ'] * _ss((abs(bl) - P7['RAIL_BL0']) / (P7['RAIL_BL1'] - P7['RAIL_BL0']))
def profiles(debug=False):
    """mould4.shelf_fixed with the r7 lip move (and the optional rail raise); returns sweep inputs (+ old polys when debug)"""
    S = m3.SPAR; SL, FA = m3.SLAB, m3.FACE
    from chart import Chart
    WSC = Chart('ws'); L, B = m3.shelf_lines(); G, X, Y, T, polys, old = [], [], [], [], [], []
    for k in range(len(L)):
        Lk, Bk = L[k].copy(), B[k]; bl = Bk[0]
        w = 1.0 - _ss((bl - 0.615) / 0.05)
        if bl <= FA['bl_hi'] + 0.03:
            fa = np.interp(bl, FA['bl'], FA['sta']) + 0.003; fz = np.interp(bl, FA['bl'], FA['wl'])
            Lk[1] = max(Lk[1], w * fa + (1 - w) * Lk[1])
        else: fz = Bk[2]
        tg = (L[min(k + 1, len(L) - 1)] - L[max(k - 1, 0)]); tg[2] = 0; tg /= np.linalg.norm(tg)
        up = np.array([0, 0, 1.0]); xa = np.cross(up, tg); xa /= np.linalg.norm(xa)
        if xa @ (Lk - Bk) < 0: xa = -xa
        xl = (Lk - Bk) @ xa; yt = S['top_up']; yl = Lk[2] - Bk[2]; yb = S['bot_wl'] - Bk[2]
        ws_hi = WSC.lift(np.array([[bl, Bk[2] + 0.07]]))[0]; gdir = ws_hi - Bk; gx, gy = gdir @ xa, gdir @ up
        dzr = rail_dz(bl)
        if SL['bl_lo'] <= bl <= SL['bl_hi'] + 0.01:
            ts = np.linspace(0, 1, 200); Pg = Bk + np.outer(ts, gdir); zs = SL['c0'] + SL['cbl'] * Pg[:, 0] + SL['csta'] * Pg[:, 1] + 0.003 + dzr
            i = np.argmax(Pg[:, 2] >= zs) if (Pg[:, 2] >= zs).any() else len(ts) - 1; t_top = ts[i]
        else:
            t_top = min((2.905 + dzr - Bk[2]) / max(gy, 1e-6), 1.0)
        yf = fz - Bk[2] - 0.002
        corner = np.array([w * (xl - 0.0015) + (1 - w) * 0.5 * xl, w * max(yf, yl + 0.012) + (1 - w) * 0.5 * (yt + yl)])
        y_top = gy * t_top; gxy = gx / max(gy, 1e-6)
        g0 = np.array([gxy * yt - 0.002, yt]); nose = np.array([xl, yl]); top = [g0, corner, nose]
        if y_top > corner[1] + 0.004:
            T0 = np.array([gxy * y_top - 0.004, y_top]); T1 = np.array([gxy * y_top + M4.SPAR4['under'], y_top])
            xk = T1[0] + 0.006
            if xk < corner[0]: kn = g0 + (corner - g0) * (xk - g0[0]) / max(corner[0] - g0[0], 1e-6); cab = [T0, T1, kn, corner, nose]
            elif xk < nose[0] - 0.008: kn = corner + (nose - corner) * (xk - corner[0]) / max(nose[0] - corner[0], 1e-6); cab = [T0, T1, kn, nose]
            else: cab = [T0, T1, nose]
        else:
            cab = [np.array([gxy * corner[1] - 0.004, corner[1]]), corner, nose]
        Pbb = np.array([yb * gxy - 0.030, yb - 0.004])
        ni = len(cab) - 1
        poly0 = np.array(cab + [(xl, yb), (xl - 0.03, yb), Pbb])
        def rnd(p, ni_):
            p = fillet(p, ni_, S['nose'], 8)
            for j in range(ni_ - 1, 0, -1): p = fillet(p, j, 0.006 if j == 1 else 0.012, 6)
            return p
        # ---- r7b: the aft face from T1 (under the slab) to the nose = one smooth cove curve (no flat step under the hood end), the
        #      nose (lip) moved aft by DL and to ZLIP; blended in from the original path over |BL| 0.615 -> 0.65 (wb; the plinth under the navy face is kept)
        dl = DL(bl); dzl = (P7['ZLIP'] - Lk[2]) * (dl / P7['DLMAX'] if P7['DLMAX'] > 0 else 0)
        wb = _ss((bl - 0.615) / 0.035)
        if wb > 1e-4 and len(cab) >= 3 and cab[1][1] > cab[-1][1] + 0.01:
            top = cab[1]; nose2 = cab[-1] + np.array([dl, dzl]); path = np.array(cab[1:])
            ys = np.linspace(top[1], nose2[1], 9)[1:-1]
            xo = np.interp(-ys, -path[:, 1], path[:, 0])                                      # original path, x at height y
            s = (top[1] - ys) / (top[1] - nose2[1]); xn = top[0] + (nose2[0] - top[0]) * s ** P7.get('COVE', 1.4)
            mids = [np.array([(1 - wb) * a + wb * b, y]) for a, b, y in zip(xo, xn, ys)]
            cab2 = [cab[0], top] + mids + [nose2]; ni2 = len(cab2) - 1
            poly = np.array(cab2 + [(xl + 0.8 * dl, yb), (xl - 0.03, yb), Pbb])            # lower face under the lip ~10 deg off vertical
            poly = fillet(poly, ni2, S['nose'], 8); poly = fillet(poly, 1, 0.006, 6)
        else:
            poly = rnd(np.array(cab + [(xl, yb), (xl - 0.03, yb), Pbb]), ni)
        if debug: old.append(rnd(poly0, ni))
        G.append(Bk); X.append(xa); Y.append(up); T.append(tg); polys.append(poly)
    if debug: return G, X, Y, T, polys, old
    return m3.Sweep('shelf', G, X, Y, T, polys, cap=0.008)
M4.shelf_fixed = profiles
if __name__ == '__main__':
    # profile plot: old vs r7 at a few BL
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    G, X, Y, T, P, O = profiles(debug=True); bls = np.array([g[0] for g in G])
    sel = [int(np.argmin(np.abs(bls - b))) for b in (0.61, 0.63, 0.66, 0.70, 0.74, 0.80, 0.86)]
    fig, axs = plt.subplots(1, len(sel), figsize=(4 * len(sel), 4.5))
    for a, k in zip(axs, sel):
        a.plot(*np.vstack([O[k], O[k][:1]]).T, 'b-', lw=1, label='r6'); a.plot(*np.vstack([P[k], P[k][:1]]).T, 'r-', lw=1.4, label='r7')
        a.set_aspect('equal'); a.grid(alpha=.3); a.set_title('BL %.3f  DL %.3f' % (bls[k], DL(bls[k]))); a.set_xlabel('aft from glass bottom (m)')
    axs[0].legend(); plt.tight_layout(); plt.savefig(sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-0/sq147/prof7.png', dpi=70)

# ---- review 6 (the author: "undo the PFD cut ... try to make it exactly like the uhq pic"): light WEDGE under the glareshield lip above
#      the PFD's outboard part.  UHQ photo, both ends, back-projected onto the lip plane: tip at |BL| ~0.425 (WL ~2.84), lower edge
#      WL 2.827 (0.435) / 2.82 (0.45) / 2.816 (0.48) / 2.811 (0.52) / 2.804 (0.55) / 2.797 (0.57), then the shelf's own lip.
#      W = smooth box: aft face at STA 3.390 (where the GSUnder10 plane is at WL 2.842 = the photo trim's lower edge, so a ~1.5 cm navy
#      underside band shows above the light wedge like the photo's dark trim), top 4 mm above the GSUnder10 plane (hidden in the hood),
#      bottom = ZLOW(|BL|), front inside the panel (STA 3.29); capped at |BL| 0.70 inside the shelf (union k 2 cm = cove into the
#      diagonal shelf face).
#      The shelf itself is clipped below ZLOW inboard of |BL| 0.57 (its blunt end sat right on the PFD bezel corner in the photo view).
from scipy.interpolate import PchipInterpolator
FACE_B = dict(bl=[0.38, 0.48, 0.52, 0.56, 0.60, 0.64, 0.70], sta=[3.447, 3.433, 3.424, 3.416, 3.407, 3.401, 3.401])
_zl = PchipInterpolator([0.30, 0.415, 0.425, 0.435, 0.45, 0.48, 0.52, 0.55, 0.565, 0.58, 0.60, 0.63, 0.70],
                        [2.95, 2.90, 2.845, 2.828, 2.821, 2.816, 2.811, 2.800, 2.788, 2.777, 2.772, 2.76, 2.70])
P7.update(WEDGE=False, W_AFT=3.50, W_FRONT=3.29, W_K=0.005, W_UNION_K=0.02, W_CAP=0.665, ZL='n', W_FLOOR=2.772, W_SLANT=False, W_YB=3.302)
# r7p (the author 2026-10-28 sim check: "the window frame should be touching the main panel, and stop close to the outer edge of the [slip
# indicator]"): the light frame comes down onto the PFD bezel top (WL 2.7606; floor 2.759 = 1.6 mm into it) and its inboard end stands
# ~3 mm outboard of the slip indicator (|BL| 0.4356-0.4921); front 1 cm inside the panel face (STA ~3.282) so it meets the panel.
_zlp = PchipInterpolator([0.30, 0.47, 0.485, 0.490, 0.494, 0.4975, 0.502, 0.51, 0.56, 0.58, 0.60, 0.63, 0.70],
                         [2.95, 2.95, 2.90, 2.85, 2.80, 2.775, 2.762, 2.759, 2.759, 2.765, 2.772, 2.76, 2.70])
# r7q: outboard of the PFD bezel (|BL| > 0.5507) the bottom steps down to the stow wall's top (WL 2.743) so no navy strip shows between them
_zlq = PchipInterpolator([0.30, 0.47, 0.485, 0.490, 0.494, 0.4975, 0.502, 0.51, 0.548, 0.553, 0.558, 0.565, 0.60, 0.63, 0.70],
                         [2.95, 2.95, 2.90, 2.85, 2.80, 2.775, 2.762, 2.759, 2.759, 2.754, 2.746, 2.741, 2.741, 2.738, 2.70])
def zlow(ax): return {'p': _zlp, 'q': _zlq}.get(P7['ZL'], _zl)(np.clip(ax, 0.30, 0.70))
# r7u (the author 2026-10-28 markups on the UHQ overlay + 'highest quality but missing parts' F/O side): the frame is a sloped light plate under
# the glareshield end; its lower edge meets the main panel face (STA 3.285) along the line traced through the UHQ camera (tip at the
# turn coordinator's top just outboard of it, just above the PFD to its outer top corner, then diagonally down outboard); the light
# deflector strip below it and everything of the shelf below that line are left out.
_zbr = PchipInterpolator([0.30, 0.494, 0.50, 0.52, 0.551, 0.558, 0.58, 0.61, 0.66, 0.71, 0.76, 0.80],
                         [2.80, 2.800, 2.786, 2.774, 2.767, 2.766, 2.757, 2.745, 2.726, 2.700, 2.672, 2.650])
import os as _os, json as _json
if _os.environ.get('ZBR'):     # v1.46.1 rev F: frame lower edge override, JSON [[bl, wl], ...] (the plate carried down to the panel where the deflector sits)
    _p = _json.loads(_os.environ['ZBR']); _zbr = PchipInterpolator([a for a, b in _p], [b for a, b in _p])
def slant_r(P):
    """+ = below / aft of the frame's sloped face (plane through the lip's underside line and the panel-face line)"""
    ax = np.abs(P[:, 0]); y, z = P[:, 1], P[:, 2]
    yaft = np.interp(ax, FACE_B['bl'], FACE_B['sta']) - 0.003; zA = 1.5342 + 0.3858 * yaft
    yB = P7.get('R_YB', 3.285); zB = _zbr(np.clip(ax, 0.30, 0.80)); ny, nz = zA - zB, -(yaft - yB); L = np.hypot(ny, nz)
    return ((y - yB) * ny + (z - zB) * nz) / L
def wedge_sd(P):
    from mould3 import smax
    if P7.get('FRAME_R'):
        ax = np.abs(P[:, 0]); y, z = P[:, 1], P[:, 2]; k = P7['W_K']
        yaft = np.interp(ax, FACE_B['bl'], FACE_B['sta']) - 0.003
        top = 1.5342 + 0.3858 * y + 0.004
        if _os.environ.get('W_EXT_TOP'):   # rev F: outboard of the glareshield hood the plate's extension only fills up to the shelf floor
            wt = _ss((ax - 0.655) / 0.035); top = top + wt * (np.minimum(top, float(_os.environ['W_EXT_TOP'])) - top)
        d = smax(y - yaft, P7['W_FRONT'] - y, k); d = smax(d, z - top, k); d = smax(d, slant_r(P), k)
        d = smax(d, P7.get('R_TIP', 0.494) - ax, k); d = smax(d, ax - P7['W_CAP'], k)
        return d
    ax = np.abs(P[:, 0]); y, z = P[:, 1], P[:, 2]
    yaft = np.minimum(np.interp(ax, FACE_B['bl'], FACE_B['sta']) - 0.003, P7['W_AFT'])            # flush under the navy face
    k = P7['W_K']; d = smax(y - yaft, P7['W_FRONT'] - y, k)
    if P7.get('W_SLANT'):      # r7p: aft face slants from the lip's underside line (yaft on the GSUnder10 plane) down to the PFD bezel top (W_YB, W_FLOOR)
        zA = 1.5342 + 0.3858 * yaft; yB, zB = P7['W_YB'], P7.get('W_ZB', P7['W_FLOOR'])
        if P7.get('W_BSTOW'):  # r7t: outboard of the PFD bezel the slant lands on (just aft of) the stow wall's top edge -> no navy gap (photo)
            yB = np.interp(ax, [0.548, 0.555, 0.58, 0.60, 0.64, 0.70], [yB, 3.300, 3.330, 3.348, 3.381, 3.43])
            zB = np.interp(ax, [0.548, 0.555, 0.58, 0.60, 0.64, 0.70], [zB, 2.745, 2.770, 2.772, 2.772, 2.770])
        ny, nz = zA - zB, -(yaft - yB); L = np.hypot(ny, nz)
        d = smax(d, ((y - yB) * ny + (z - zB) * nz) / L, k)
    d = d; d = smax(d, z - (1.5342 + 0.3858 * y + 0.004), k); d = smax(d, np.maximum(zlow(ax), P7['W_FLOOR']) - z, k)          # bottom never below the shelf's own bottom (WL 2.772)
    d = smax(d, 0.40 - ax, k); d = smax(d, ax - P7['W_CAP'], k)               # ends just past where it meets the diagonal shelf face (~0.655), short of the lip's D nose
    return d
def field_at7(P, SW):
    import mould6
    from mould3 import smin, smax
    P6 = mould6.P6; K = M4.K
    hc = smin(SW['header'].field(P), SW['cpost'].field(P), K['hc'])
    f = smin(hc, SW['post'].field(P), K['hp'])
    ring = smin(SW['ring'].field(P), SW['ring'].bridge(P), P6['k_b'])
    A = P.copy(); A[:, 0] = np.abs(A[:, 0]); wg = 1 - _ss(np.linalg.norm(A - np.array(P6['kg_c']), axis=1) / P6['kg_r'])
    f = smin(f, ring, K['rp'] + P6['kg_amp'] * wg)
    sh = SW['shelf'].field(P)
    if P6['shelf_cut'] > 0: sh = smax(sh, (P6['shelf_cut'] - np.abs(P[:, 0])).astype(sh.dtype), P6['shelf_cut_k'])
    if P7['WEDGE'] and P7.get('FRAME_R'):
        ax = np.abs(P[:, 0]); clip = np.maximum(slant_r(P) - 0.2 * _ss((ax - 0.72) / 0.04), P7.get('R_TIP', 0.494) - ax).astype(sh.dtype)   # shelf below the frame line left out (fades 0.72-0.76), nothing inboard of the tip
        sh = smax(sh, clip, 0.004); sh = smin(sh, wedge_sd(P).astype(sh.dtype), P7['W_UNION_K'])
        sh = smax(sh, clip, 0.003)        # flat face: the union's bulge is cut back to the plane
    elif P7['WEDGE']:
        ax = np.abs(P[:, 0]); clip = (zlow(ax) - P[:, 2] - 0.2 * _ss((ax - 0.58) / 0.03)).astype(sh.dtype)       # fades out 0.58-0.61 (zlow is at the shelf bottom by then)
        sh = smax(sh, clip, 0.004); sh = smin(sh, wedge_sd(P).astype(sh.dtype), P7['W_UNION_K'])     # ~2 cm cove where it meets the diagonal face
    f = smin(f, sh, K['shelf'])
    return f, hc
