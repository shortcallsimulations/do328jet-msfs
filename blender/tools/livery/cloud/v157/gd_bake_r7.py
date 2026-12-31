# LIVERY r3 (v1.57 review, 2026-11-12) = gd r6 bake on the v1.57 raster (door UVs r5) with new keep rules (FUS local-centre outward test +
# envelope test for door / hatch nodes, TAIL details + HT root kept, NAC aft fairing underside painted); decal selection unchanged (legacy rules).
# GEAR-DOOR r6 variant (doors + hyd seal + hyd corner faces) (doors drawn last) of liv6/memphis_bake2.py (2026-11-12): FUS on the gd8 raster (10 gear-door skins added, doors first) and the
# gd_fill default base. Everything else identical (same design, same decals from the r1 4K selection).
# Memphis '98 livery r2 bake (2026-11-12) - sharper maps, painted pylon, grey heated inlet lips.
#   python3 memphis_bake2.py <FUS|TAIL|NAC|DEFNAC|all> <out dir>
# Changes from r1 (liv5/memphis_bake.py, approved look kept):
#   - FUS at 8192 (the author: "8K colour maps, keep layout") on the default 8K base (mk_fus8k_default.py); TAIL / NAC stay 4096.
#   - teal line: the wave is applied to the offset base line (r1 offset a tight wave by 0.25 m and got small swallow-tail loops).
#   - band / pink / teal lines as anti-aliased distance fields in (STA, WL) instead of a 4 mm canvas sampled nearest / bilinear
#     (stair steps); edge width = the texel's own size on the surface.
#   - titles, SIMULATIONS, REG box and the fin SC drawn at 1 mm per pixel (r1: 4 mm), pre-blurred to the texel size, premultiplied
#     sampling (no dark fringe).
#   - confetti: the same decals as r1 (same 4K selection, seeds) painted at the bake resolution with a texel-sized edge.
#   - NAC: pylon sides / top painted (r1's "outward" test dropped texels whose normal is sideways to the nacelle axis; now only faces
#     pointing back at the axis are kept = inlet duct), the pylon aft fairing on the flap (WING_Flap_* in the NAC set) painted;
#     heated inlet lip grey bare metal = the first 0.15 m aft of the inlet highlight, inside and out (the author: "make the engine cowl lips
#     grey like in the reference pics"); the pink ring moves aft of the lip (0.15 - 0.25 m).
#   - DEFNAC: the default livery's NAC map with the same grey lip; NAC COMP (shared by every livery) lip texels -> roughness 0.38,
#     metallic 0.85.
import sys, os, math, random, time, json
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, '/home/claude/do328/livery4'); sys.path.insert(0, '/home/claude/do328/liv5')
import lv4lib as L
import lv4_designs as LD
from lv4_designs import GRAPE, PINK, MYEL, TEAL, WHITE
import memphis_bake as R1
Image.MAX_IMAGE_PIXELS = None
T0 = time.time()
def log(*a): print('[%6.1f s]' % (time.time() - T0), *a, flush=True)
s2l, l2s = R1.s2l, R1.l2s
LIV5 = '/home/claude/do328/liv5'; LIV6 = '/home/claude/do328/liv6'
CFG = {'FUS': dict(N=8192, pre='/tmp/claude-0/g5_FUS', base='/home/claude/do328/gd/tex_r7/DO328_FUS_ALBD.PNG'),   # gd r1: doors in the set, filled default
       'TAIL': dict(N=4096, pre='/tmp/claude-0/tl_TAIL', base=LIV5 + '/in/texture__DO328_TAIL_ALBD.PNG'),
       'NAC': dict(N=4096, pre='/tmp/claude-0/tl_NAC', base=LIV5 + '/in/texture__DO328_NAC_ALBD.PNG')}
LIP_D, RING_D = 0.15, 0.25
LIP_SRGB = (178, 181, 186); LIP_ROUGH, LIP_METAL = 0.38, 0.85

# ------------------------------------------------------------------ texel data
def load(K, N=None, pre=None, neutral=True):
    c = CFG[K]; N = N or c['N']; pre = pre or c['pre']
    tid = np.fromfile(pre + '_tid.i32', np.int32); ids = np.nonzero(tid >= 0)[0]
    P = np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3)[ids]
    Nm = np.memmap(pre + '_nrm.f32', np.float32, 'r').reshape(-1, 3)[ids]
    Nm /= np.maximum(np.linalg.norm(Nm, axis=1, keepdims=True), 1e-6)
    D = np.load('/home/claude/do328/gd/sets_v157/set_FUS_ord.npz' if 'g5_' in pre else LIV5 + '/set_%s.npz' % K); names = D['names']; part = D['PART']
    pidx = part[tid[ids]].astype(np.int32)
    # texel size on the surface (m): per triangle from UV vs world area at this resolution
    UV = D['UV'].astype(np.float64) * N; PP = D['P'].astype(np.float64)
    e1 = UV[:, 1] - UV[:, 0]; e2 = UV[:, 2] - UV[:, 0]; a_uv = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    a_w = 0.5 * np.linalg.norm(np.cross(PP[:, 1] - PP[:, 0], PP[:, 2] - PP[:, 0]), axis=1)
    tsz = np.sqrt(np.maximum(a_w, 1e-12) / np.maximum(a_uv, 1e-12)).astype(np.float32)
    fw = np.clip(tsz[tid[ids]], 0.0015, 0.05)
    P = np.ascontiguousarray(P)
    if K == 'TAIL' and neutral:
        rm = names[pidx] == 'EMP_Rudder'; P[rm], Nm[rm] = rudder_neutral(P[rm], Nm[rm])
    return dict(N=N, tid=tid, ids=ids, P=P, Nm=Nm, pidx=pidx, names=names, fw=fw)

# r2b (2026-11-12, the author: "the tail is correct on one side and incorrect on the other"): the exported rest pose has the rudder at
# 24 deg deflection (node EMP_Rudder rotation = Rx(-26.69 deg hinge sweep) * Ry(-24.0 deg)), so its RH skin sat at BL > 0 and took
# the LH overlay (mirrored S, wrong shadow side). Rudder texels are rotated back about the hinge line before any projection; the
# neutral rudder meets the fin trailing edge to < 6 mm (checked at WL 4.5 / 5.5 / 6.5).
from scipy.spatial.transform import Rotation as _Rot
_RQ = (-0.2258085310459137, -0.20229572057724, 0.04799708351492882, 0.9517264366149902); _RT = np.array([0, 0.9312000274658203, -10.115300178527832])
_al = 2 * math.atan(_RQ[0] / _RQ[3]); _de = 2 * math.atan(_RQ[1] / _RQ[3])
_RS = _Rot.from_rotvec([_al, 0, 0]); _RN = _RS * _Rot.from_rotvec([0, -_de, 0]) * _RS.inv()
assert np.allclose((_RS * _Rot.from_rotvec([0, _de, 0])).as_matrix(), _Rot.from_quat(_RQ).as_matrix(), atol=1e-5)
def rudder_neutral(Pb, Nb):
    Pb = np.asarray(Pb, np.float64); Nb = np.asarray(Nb, np.float64)
    g = np.stack([Pb[..., 0], Pb[..., 2] - 2.5, 9.887 - Pb[..., 1]], -1); g = _RN.apply(g - _RT) + _RT
    n = _RN.apply(np.stack([Nb[..., 0], Nb[..., 2], -Nb[..., 1]], -1))
    return (np.stack([g[..., 0], 9.887 - g[..., 2], g[..., 1] + 2.5], -1).astype(np.float32),
            np.stack([n[..., 0], -n[..., 2], n[..., 1]], -1).astype(np.float32))

def pmask(names, pidx, pred):
    sel = np.array([pred(str(n)) for n in names]); return sel[pidx]

def white_paint(bs, keep):
    mx = bs.max(1); mn = bs.min(1); lum = bs.mean(1); sat = (mx - mn) / np.maximum(mx, 1)
    def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
    wp = sstep(140, 175, lum) * (1 - sstep(0.08, 0.16, sat)) * (~keep)
    ref = s2l(np.median(bs[(lum > 200) & (sat < 0.06)], axis=0))
    return wp.astype(np.float32), ref

# ------------------------------------------------------------------ nacelle geometry: axis centre, inlet highlight per azimuth
def nac_frame(P, Nm, pidx, names):
    bl, sta, wl = P[:, 0], P[:, 1], P[:, 2]; sg = np.sign(bl)
    sel = (sta > 8.0) & (sta < 9.5); cen = {}
    for s in (-1, 1):
        m = sel & (sg == s); cen[s] = (0.5 * (bl[m].min() + bl[m].max()), 0.5 * (wl[m].min() + wl[m].max()))
    eng0 = pmask(names, pidx, lambda n: n.startswith(('engine_l_00', 'engine_r_00')))
    srel = np.full(len(P), 9.0, np.float32); inl = {}
    for s in (-1, 1):
        f = eng0 & (sg == s) & (sta < 7.20) & (Nm[:, 1] < -0.7)
        ci = (bl[f].mean(), wl[f].mean()); inl[s] = ci
        m = eng0 & (sg == s)
        az = np.arctan2(wl[m] - ci[1], bl[m] - ci[0]); b = ((az + np.pi) / (2 * np.pi) * 720).astype(int) % 720
        le = np.full(720, 99.0); np.minimum.at(le, b, sta[m])
        le = ndimage.minimum_filter1d(le, 5, mode='wrap')
        srel[np.nonzero(m)[0]] = sta[m] - le[b]
    return cen, inl, srel

# ------------------------------------------------------------------ r1 decal selection (same decals as r1), returns the list
def select_decals(K):
    d = load(K, N=4096, pre='/tmp/claude-0/tl_%s' % K, neutral=False)     # r1 selection kept as is (same confetti)
    P, Nm, pidx, names = d['P'], d['Nm'], d['pidx'], d['names']; ids = d['ids']
    rud = (names[pidx] == 'EMP_Rudder') if K == 'TAIL' else np.zeros(len(P), bool)
    bl, sta, wl = P[:, 0], P[:, 1], P[:, 2]
    base_s = np.asarray(Image.open(LIV5 + '/in/texture__DO328_%s_ALBD.PNG' % K).convert('RGB')).reshape(-1, 3); bs = base_s[ids].astype(np.float32)
    keep, extra_ex = keep_mask(K, P, Nm, pidx, names, legacy=True)
    wp, _ = white_paint(bs, keep)
    if K == 'FUS':
        lh = bl >= 0; cin = np.zeros(len(P), bool); inband = np.zeros(len(P), bool)
        for s, m in (('LH', lh), ('RH', ~lh)):
            bandm = R1.canvases(s)['FUS'][2]; er = ndimage.binary_erosion(bandm, iterations=int(L.M(0.10)))
            yx = [(L.Z1 - wl[m]) / L.S2, (sta[m] - L.Y0) / L.S2]
            cin[m] = ndimage.map_coordinates(er.astype(np.float32), yx, order=0, mode='nearest') > 0.5
        cand = np.nonzero(cin & (wp > 0.5) & (sta > 2.2))[0]; args = ([MYEL, TEAL, PINK, WHITE], 5.0, 11, 0.09, 0.22)
    elif K == 'TAIL':
        cand = np.nonzero((wp > 0.5) & (wl > 3.75) & (wl < 7.55))[0]; args = ([PINK, MYEL, GRAPE, WHITE], 4.0, 5, 0.11, 0.26)
    else:
        cand = np.nonzero((wp > 0.5) & (sta > 7.45) & ~extra_ex)[0]; args = ([MYEL, TEAL, PINK, WHITE], 6.0, 3, 0.09, 0.22)
    cols, density, seed, smin, smax = args
    rng = random.Random(seed)
    vox = np.unique(np.floor(P[cand] / 0.05).astype(np.int64), axis=0); area = len(vox) * 0.05 * 0.05 * 0.55
    n = int(area * density); picked = []; dec = []
    order = np.array(cand); rs = np.random.default_rng(seed); rs.shuffle(order)
    for i in order:
        if len(picked) >= n: break
        p = P[i]
        if picked and np.min(np.linalg.norm(np.array(picked) - p, axis=1)) < 0.20: continue
        picked.append(p.copy())
        kr = rng.random(); kind = 'tri' if kr < 0.30 else 'otri' if kr < 0.45 else 'squig' if kr < 0.70 else 'zig' if kr < 0.85 else ('dot' if rng.random() < 0.5 else 'ring')
        sz = rng.uniform(smin, smax); rot = rng.uniform(0, 2 * math.pi); cl = s2l(rng.choice(cols))
        nrm = Nm[i].astype(np.float64); nrm /= np.linalg.norm(nrm) + 1e-9
        if rud[i]:                                                          # decal centred on the rudder: move it to the neutral rudder
            pn, nn = rudder_neutral(p[None], nrm[None]); p = pn[0]; nrm = nn[0].astype(np.float64); nrm /= np.linalg.norm(nrm) + 1e-9
        e = np.array([0.0, 1.0, 0.0]); t1 = e - e.dot(nrm) * nrm
        if np.linalg.norm(t1) < 0.3: e = np.array([0.0, 0.0, 1.0]); t1 = e - e.dot(nrm) * nrm
        t1 /= np.linalg.norm(t1); t2 = np.cross(nrm, t1)
        dec.append(dict(p=p.astype(np.float64), n=nrm, t1=t1, t2=t2, kind=kind, sz=sz, rot=rot, col=cl.astype(np.float32)))
    log(K, 'decals selected', len(dec), 'of', n)
    return dec

def paint_decals(col, P, Nm, fw, mask_paint, dec):
    tree = cKDTree(P[mask_paint]); cnt = 0
    for dd in dec:
        p, nrm = dd['p'], dd['n']
        idx = mask_paint[tree.query_ball_point(p, dd['sz'] * 1.9 + 0.08)]
        if len(idx) == 0: continue
        idx = np.asarray(idx); idx = idx[(Nm[idx] @ nrm) > 0.25]
        if len(idx) == 0: continue
        dlt = P[idx] - p; u = dlt @ dd['t1']; v = dlt @ dd['t2']
        if p[0] < 0: u = -u
        px = float(max(0.002, np.median(fw[idx])))
        a = R1.shape_alpha(u, v, dd['kind'], dd['sz'], dd['rot'], px=px)[:, None].astype(np.float32)
        col[idx] = col[idx] * (1 - a) + dd['col'][None, :] * a; cnt += 1
    return cnt

# ------------------------------------------------------------------ what keeps the base map
def fus_frame(P, Nm, pidx, names):
    """local section centre wc(STA) (mid of the batch skin's WL range per 2 cm) and the outer envelope r_env(STA, angle) of the batch
    skin (2 cm x 1 deg bins, gaps filled from the nearest bin) - the door holes get the radius of the skin round them"""
    bl, sta, wl = P[:, 0], P[:, 1], P[:, 2]
    skin = pmask(names, pidx, lambda n: n.startswith('fuselage') or n == 'nose_00')
    NB = 1200; b = np.clip((sta / 0.02).astype(int), 0, NB - 1)
    lo = np.full(NB, np.inf); hi = np.full(NB, -np.inf); np.minimum.at(lo, b[skin], wl[skin]); np.maximum.at(hi, b[skin], wl[skin])
    ok = np.isfinite(lo); wc = np.interp(np.arange(NB), np.nonzero(ok)[0], (0.5 * (lo + hi))[ok]); wc = ndimage.median_filter(wc, 7)
    th = np.degrees(np.arctan2(wl - wc[b], bl)); tb = ((th + 180) // 1).astype(int) % 360; r = np.hypot(bl, wl - wc[b])
    out_s = skin & ((Nm[:, 0] * bl + Nm[:, 2] * (wl - wc[b])) > 0)
    env = np.full((NB, 360), -1.0); np.maximum.at(env, (b[out_s], tb[out_s]), r[out_s])
    # holes (door openings) filled along STA per angle column (linear between the skin either side), then any empty column from the
    # nearest angle
    envf = env.copy(); xs = np.arange(NB)
    for j in range(360):
        v = env[:, j] > 0
        if v.sum() >= 2: envf[:, j] = np.interp(xs, xs[v], env[v, j])
    have = envf > 0; _, (iy, ix) = ndimage.distance_transform_edt(~have, return_indices=True); envf = envf[iy, ix]
    return wc, b, tb, r, envf
def keep_mask(K, P, Nm, pidx, names, legacy=False):
    bl, sta, wl = P[:, 0], P[:, 1], P[:, 2]; extra = np.zeros(len(P), bool)
    if K == 'FUS':
        bays = pmask(names, pidx, lambda n: n.startswith('bays_'))
        if legacy:
            outward = (Nm[:, 0] * bl + Nm[:, 2] * (wl - 2.55)) > -0.02
            return bays | ~outward, extra
        # r3: outward test about the LOCAL section centre (the nose droops below and the tail cone rises above WL 2.55, so the old
        # fixed axis kept the top of the radome / tail-cone underside), with an interior point ahead of the radome / behind the cone
        # so their forward / aft faces count as outer skin
        wc, b, tb, r, envf = fus_frame(P, Nm, pidx, names)
        sc = np.clip(sta, 2.30, 20.50); qb = np.clip((sc / 0.02).astype(int), 0, len(wc) - 1)
        outward = (Nm[:, 0] * bl + Nm[:, 1] * (sta - sc) + Nm[:, 2] * (wl - wc[qb])) > -0.02
        # door / hatch / stair nodes (closed pose): only what lies on the outer skin takes the livery - the airstair's steps, side
        # walls and rails sit inside the envelope
        node = pmask(names, pidx, lambda n: not (n.startswith(('fuselage', 'nose_00', 'bays_', 'details_'))))
        inside = (node | bays) & (r < envf[b, tb] - 0.05)
        # r3: the gear-bay batches keep the base only INSIDE the envelope (bay walls / roofs); their flush outer panels (e.g. the brake-bay
        # access panel under the wing box) are belly skin and take the livery
        return ~outward | inside, extra
    elif K == 'TAIL':
        if legacy:
            htlike = (np.abs(bl) > 0.40) | ((wl > 7.42) & (np.abs(Nm[:, 2]) > 0.55))
            return htlike | pmask(names, pidx, lambda n: n in ('EMP_Elevator_L', 'EMP_Elevator_R', 'EMP_ElevTab_L', 'EMP_ElevTab_R', 'tboot_00')), extra
        # r3: + the HT surfaces inboard of BL 0.40 at the HT's height (outside the fin's thickness), + every small detail part
        # (details_00: air deflectors, static wicks, hinge / tab-rod fairings, horn heaters, tab hinges / rods - left unpainted)
        htlike = (np.abs(bl) > 0.40) | ((wl > 7.42) & (np.abs(Nm[:, 2]) > 0.55)) | ((wl > 6.93) & (wl < 7.26) & (np.abs(Nm[:, 2]) > 0.55) & (np.abs(bl) > 0.09))
        keep = htlike | pmask(names, pidx, lambda n: n in ('EMP_Elevator_L', 'EMP_Elevator_R', 'EMP_ElevTab_L', 'EMP_ElevTab_R', 'tboot_00', 'details_00'))
    else:
        cen, inl, srel = nac_frame(P, Nm, pidx, names)
        sg = np.sign(bl); cb = np.where(sg > 0, cen[1][0], cen[-1][0]); cw = np.where(sg > 0, cen[1][1], cen[-1][1])
        rv = np.stack([bl - cb, wl - cw], 1); rn = np.linalg.norm(rv, axis=1) + 1e-6
        cosr = (Nm[:, 0] * rv[:, 0] + Nm[:, 2] * rv[:, 1]) / rn
        facing_axis = cosr < -0.35                                   # inlet duct / inner faces look back at the axis
        if not legacy:                                               # r3: only up to the nozzle exit (STA 10.35) - the pylon aft fairing's
            facing_axis &= (sta < 10.35)                             # underside faces the axis too and stayed white
        named = pmask(names, pidx, lambda n: ('Inner' in n) or n.startswith(('NAC_DoorRFrames', 'NAC_DoorLFrames', 'NAC_CowlRod')))
        keep = facing_axis | named
        extra = srel < RING_D                                        # lip + pink ring: no confetti
    return keep, extra

# ------------------------------------------------------------------ FUS band / lines as distance fields
def curves():
    edge = LD._wv(LD.ME_BASE, 0.07, 1.10)
    pink = L.offset(edge, -0.12)
    teal = LD._wv(L.resample(np.asarray(L.offset(LD.ME_BASE, -0.25)), 0.01), 0.05, 0.55, 1.3)   # wave on the offset line: r1 offset the wave and got swallow-tail cusps
    return edge, L.resample(np.asarray(pink), 0.0015), L.resample(np.asarray(teal), 0.0015)

FUS_NM = None
RJ = 2.056   # radome joint STA (FUS_Radome aft end 2.051 after the v1.57 gap fix, fuselage 2.052)
def fus_design(P, fw):
    sta, wl = P[:, 1].astype(np.float64), P[:, 2].astype(np.float64)
    edge, pink, teal = curves()
    ewl = np.interp(sta, edge[:, 0], edge[:, 1])
    col = np.empty((len(P), 3), np.float32); col[:] = s2l(WHITE)
    near = np.nonzero(np.abs(wl - ewl) < 0.6)[0]
    edense = L.resample(np.asarray(edge), 0.0015)
    q = np.c_[sta[near], wl[near]]
    d_e = cKDTree(edense).query(q, workers=2)[0]
    sd = np.where(wl[near] > ewl[near], d_e, -d_e)                    # + above the edge (outside the band)
    a_band = np.ones(len(P), np.float32); a_band[wl > ewl] = 0.0
    a_band[near] = np.clip(0.5 - sd / fw[near], 0, 1)
    inband = a_band > 0.5
    col = col * (1 - a_band[:, None]) + s2l(GRAPE)[None, :] * a_band[:, None]
    rad = sta[near] < RJ                                              # radome (forward of the joint)
    side_d = {}
    for crv, half, c, key in ((pink, 0.025, PINK, 'pink'), (teal, 0.011, TEAL, 'teal')):
        d = cKDTree(crv).query(q, workers=2)[0]
        a = np.clip(0.5 - (d - half) / fw[near], 0, 1).astype(np.float32)[:, None]
        a[rad] = 0                                                   # r3: on the radome the side projection smears -> drawn below
        col[near] = col[near] * (1 - a) + s2l(c)[None, :] * a
    # r3 (the author: "Sweeping across to the radome would be cool"): on the radome each line is the cut of the radome by a PLANE through
    # the line's own centre at the joint on both sides (STA 2.056) and a front point on the nose centreline the same distance above
    # the purple edge as at the joint -> a smooth band that sweeps round the nose and joins left to right across the front
    P3 = P.astype(np.float64); rr = np.nonzero((sta < RJ) & (wl > ewl - 0.01))[0]
    if len(rr) > 1000:
        cl = np.nonzero((sta < RJ) & (np.abs(P[:, 0]) < 0.006))[0]                      # radome centreline texels (top + bottom)
        e_front = 0
        for crv, half, c, name in ((pink, 0.025, PINK, 'pink'), (teal, 0.011, TEAL, 'teal')):
            # line centre at the joint: the curve's WL at STA = RJ nearest the edge's offset side
            cw = crv[np.argmin(np.abs(crv[:, 0] - RJ) + 10 * (crv[:, 1] < np.interp(RJ, edge[:, 0], edge[:, 1])))][1]
            jp = {}
            for sgn in (1, -1):
                jm = np.nonzero((np.abs(sta - RJ) < 0.004) & (np.sign(P[:, 0]) == sgn) & (np.abs(wl - cw) < 0.004))[0]
                if len(jm): jp[sgn] = P3[jm].mean(0)
            if len(jp) < 2 or e_front is None: log('radome sweep: %s skipped' % name); continue
            off = cw - np.interp(RJ, edge[:, 0], edge[:, 1])                             # height above the edge at the joint
            # front point: on the TOP centreline ahead of STA 1.9, where the height above the purple edge equals 'off'
            top = cl[(wl[cl] > 1.88) & (sta[cl] < 1.90) & (wl[cl] > ewl[cl])]
            if not len(top): log('radome sweep: %s no front point' % name); continue
            k1 = top[np.argmin(np.abs((wl[top] - ewl[top]) - off))]; F = P3[k1]
            nrm = np.cross(jp[-1] - jp[1], F - jp[1]); nrm /= np.linalg.norm(nrm)
            # distance ON the surface across the cut = plane distance / sin(angle between plane and surface normals) -> the band keeps
            # the side line's width where the plane meets the radome obliquely
            sn = FUS_NM[rr].astype(np.float64); sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-9)
            sin_t = np.sqrt(np.clip(1 - (sn @ nrm) ** 2, 0, 1))
            dpl = np.abs((P3[rr] - jp[1]) @ nrm) / np.maximum(sin_t, 0.25)
            a = np.clip(0.5 - (dpl - half) / fw[rr], 0, 1).astype(np.float32)[:, None]
            a[wl[rr] < ewl[rr]] = 0
            col[rr] = col[rr] * (1 - a) + s2l(c)[None, :] * a
            log('radome sweep %s: joint WL %.3f (+%.3f above edge), front point %s' % (name, cw, off, F.round(3).tolist()))
    return col, inband

# ------------------------------------------------------------------ hi-res overlays (1 mm / px windows)
GL = ('S2', 'Y0', 'Z1', 'W2', 'H2')
def hires(side, sta0, sta1, wl0, wl1, s2, draw):
    save = {m: {k: getattr(m, k) for k in GL} for m in (L, LD)}
    W, H = int(round((sta1 - sta0) / s2)), int(round((wl1 - wl0) / s2))
    for m in (L, LD):
        m.S2, m.Y0, m.Z1, m.W2, m.H2 = s2, sta0, wl1, W, H
    try:
        sh = R1.rgba_sheet(side); draw(sh); a = np.asarray(sh.im).astype(np.float32) / 255.0
    finally:
        for m, v in save.items():
            for k, x in v.items(): setattr(m, k, x)
    edge_alpha = max(a[0, :, 3].max(), a[-1, :, 3].max(), a[:, 0, 3].max(), a[:, -1, 3].max())
    assert edge_alpha < 0.01, 'overlay window clips (%s %.3f)' % (side, edge_alpha)
    return dict(img=a, sta0=sta0, wl1=wl1, s2=s2)

def draw_fus(sh):
    T = L.text_layer('SHORT CALL', 0.44, L.F_IBI, GRAPE, track_m=0.01, xscale=1.0, shadow=(0.04, 0.04, PINK))
    cT = 12.47 + T.size[0] * L.S2 / 2
    Ls, wm = LD.shoulder_layer(T, 3.31); sh.paste(Ls, cT, wm)
    Ss, wm2 = LD.shoulder_layer(L.text_layer('SIMULATIONS', 0.15, L.F_IXBI, TEAL, track_m=0.10), 3.035); sh.paste(Ss, cT, wm2)
    LD.reg_box(sh, 19.2, 3.18, GRAPE)
def draw_tail(sh):
    sh.paste(L.text_layer('SC', 1.30, L.F_IBI, WHITE, xscale=1.05, shadow=(0.08, 0.08, GRAPE)), 20.95, 5.55)
WIN = {'FUS': (11.9, 20.4, 2.55, 4.05, draw_fus), 'TAIL': (19.4, 22.6, 4.45, 6.75, draw_tail)}

def apply_overlay(col, sta, wl, fw, ov):
    a = ov['img']; s2 = ov['s2']
    x = (sta - ov['sta0']) / s2; y = (ov['wl1'] - wl) / s2
    inside = (x >= 0) & (x <= a.shape[1] - 1) & (y >= 0) & (y <= a.shape[0] - 1)
    ii = np.nonzero(inside)[0]
    if len(ii) == 0: return 0
    sig = float(np.clip(np.median(fw[ii]) / s2 * 0.5, 0.5, 4.0))
    pm = a.copy(); pm[..., :3] *= pm[..., 3:4]
    pm = np.stack([ndimage.gaussian_filter(pm[..., c], sig) for c in range(4)], -1)
    smp = np.stack([ndimage.map_coordinates(pm[..., c], [y[ii], x[ii]], order=1, mode='constant') for c in range(4)], -1)
    al = np.clip(smp[:, 3:4], 0, 1); rgb = np.where(al > 1e-4, smp[:, :3] / np.maximum(al, 1e-4), 0)
    col[ii] = col[ii] * (1 - al) + s2l(rgb * 255.0) * al
    return int((al[:, 0] > 0.02).sum())

# ------------------------------------------------------------------ one set
def bake(K, out, default_only=False):
    d = load(K); N = d['N']; ids = d['ids']; P, Nm, pidx, names, fw = d['P'], d['Nm'], d['pidx'], d['names'], d['fw']
    bl, sta, wl = P[:, 0], P[:, 1], P[:, 2]
    log(K, 'texels', len(ids), 'N', N, 'median texel %.2f mm' % (1000 * np.median(fw)))
    base_s = np.asarray(Image.open(CFG[K]['base']).convert('RGB')).reshape(-1, 3)
    assert base_s.shape[0] == N * N
    bs = base_s[ids].astype(np.float32); base = s2l(bs)
    keep, extra = keep_mask(K, P, Nm, pidx, names)
    wp, ref = white_paint(bs, keep)
    shade = np.clip(base / ref[None, :], 0.45, 1.06).mean(1, keepdims=True).astype(np.float32)
    final = base.copy()
    lipinfo = None
    if K == 'NAC':
        cen, inl, srel = nac_frame(P, Nm, pidx, names)
        a_lip = np.clip(0.5 - (srel - LIP_D) / fw, 0, 1).astype(np.float32)
        a_lip[srel > 8] = 0
        lipinfo = (a_lip, srel)
    if not default_only:
        if K == 'FUS':
            global FUS_NM; FUS_NM = Nm
            col, inband = fus_design(P, fw); log('band / lines')
            mp = np.nonzero(inband & (wp > 0.01))[0]
        else:
            col = np.empty((len(P), 3), np.float32); col[:] = s2l(TEAL if K == 'TAIL' else GRAPE)
            mp = np.nonzero((wp > 0.01) & ~extra)[0]
        dec = select_decals(K)
        n = paint_decals(col, P, Nm, fw, mp, dec); log('confetti painted', n)
        if K in WIN:
            s0, s1, w0, w1, fn = WIN[K]
            for side, m in (('LH', bl >= 0), ('RH', bl < 0)):
                ov = hires(side, s0, s1, w0, w1, 0.001, fn); mi = np.nonzero(m)[0]
                sub = col[mi]; k = apply_overlay(sub, sta[mi], wl[mi], fw[mi], ov); col[mi] = sub
                log('overlay', side, k)
        if K == 'NAC':                          # pink ring aft of the lip
            a_r = (np.clip(0.5 - (lipinfo[1] - RING_D) / fw, 0, 1) * np.clip(0.5 + (lipinfo[1] - LIP_D) / fw, 0, 1)).astype(np.float32)
            a_r[(lipinfo[1] > 8) | keep] = 0
            col = col * (1 - a_r[:, None]) + s2l(PINK)[None, :] * a_r[:, None]
        w = wp[:, None]
        final = base * (1 - w) + (col * shade) * w
    if K == 'NAC':                              # heated lip, inside and out, any livery
        a_lip = lipinfo[0][:, None]
        lshade = np.clip(base / ref[None, :], 0.55, 1.05).mean(1, keepdims=True)
        final = final * (1 - a_lip) + (s2l(LIP_SRGB)[None, :] * lshade) * a_lip
        log('lip texels', int((a_lip[:, 0] > 0.5).sum()))
    img = base_s.copy(); img[ids] = (l2s(final) * 255 + 0.5).astype(np.uint8)
    img = img.reshape(N, N, 3)
    cov = (d['tid'] >= 0).reshape(N, N); g = 8 * N // 4096
    dist, (iy, ix) = ndimage.distance_transform_edt(~cov, return_indices=True)
    gm = (~cov) & (dist <= g); img[gm] = img[iy[gm], ix[gm]]; del dist
    tag = 'DEFAULT' if default_only else 'MEMPHIS'
    fn = os.path.join(out, '%s_DO328_%s_ALBD.PNG' % (tag, K)); Image.fromarray(img).save(fn, optimize=False)
    Image.fromarray(img).resize((1024, 1024), Image.LANCZOS).save(os.path.join(out, '_prev_%s_%s.jpg' % (tag, K)), quality=88)
    log(K, tag, 'saved', fn)
    if K == 'NAC' and default_only:             # COMP: lip roughness / metallic (shared base map)
        comp = np.asarray(Image.open(LIV6 + '/pkg_DO328_NAC_COMP.PNG').convert('RGB')).reshape(-1, 3).copy()
        a = lipinfo[0]; c = comp[ids].astype(np.float32)
        c[:, 1] = c[:, 1] * (1 - a) + LIP_ROUGH * 255 * a; c[:, 2] = c[:, 2] * (1 - a) + LIP_METAL * 255 * a
        comp[ids] = np.clip(c + 0.5, 0, 255).astype(np.uint8); comp = comp.reshape(N, N, 3)
        comp[gm] = comp[iy[gm], ix[gm]]
        Image.fromarray(comp).save(os.path.join(out, 'DEFAULT_DO328_NAC_COMP.PNG'), optimize=False); log('NAC COMP saved')

if __name__ == '__main__':
    a = sys.argv[1]; out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    jobs = {'all': [('FUS', False), ('TAIL', False), ('NAC', False), ('NAC', True)], 'DEFNAC': [('NAC', True)]}.get(a, [(a, False)])
    for K, dflt in jobs: bake(K, out, dflt)
