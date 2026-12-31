#!/usr/bin/env python3
"""DO328JET flight-model sign-off analysis of FtRecorder recordings (ftrec_*.json).

usage:  python3 fm_signoff.py <ftrec.json> [more.json ...] [--only approach,balloon,roll,climb,stall,drag] [--csv DIR]

Prints markdown tables for each sign-off item: approach attitude at Vref, flap-extension balloon, roll rate vs aileron,
climb rate vs altitude / weight / ISA deviation, stall protection (shaker / pusher) and low-speed points, and the drag
coverage (Mach drag, flap drag).  Several recordings are pooled for the Vref regression.  Read-only: it never writes
anything except the optional CSV files under --csv.

Recorder conventions (sys/ts/src/systems/FtRecorder.ts): pitch_x10 / aoa_x10 deg x10 nose up +; bank deg (= -PLANE BANK
DEGREES); p_x10 = ROTATION VELOCITY BODY Z deg/s x10 (roll rate; its sign is opposite to d(bank)/dt in the recorder's bank
convention, checked on every recording); q_x10 = BODY X (pitch rate); ail / elev = AILERON / ELEVATOR POSITION x100 (% of
travel; elev + = trailing edge up); trim = ELEVATOR TRIM PCT x100; nz_x100 = G FORCE x100; flaps = handle index 0-3;
flapdeg = TRAILING EDGE FLAPS LEFT ANGLE deg; gear 1 = handle down; gnd 1 = on ground; sps bits 1 shaker L, 2 shaker R,
4 pusher, 8 pusher armed; vsw = PFD shaker speed (kt, SpsLogic); apbits 1 HDG 2 NAV 4 APR 8 GS arm 16 GS 32 FLC 64 VS
128 ALT 256 ALT arm 512 AP 1024 FD.  Missing columns are filled with NaN and the affected outputs say so.

Vref (sys/ts/src/shared/Told.ts): VREF = 1.23 VSR, VSR = sqrt(2 W g / (rho0 S CLmax)), S = 430.5 ft2, CLmax 32: 2.62,
20: 2.21, 12: 1.88, 0: 1.62.  Hence at Vref (1 g, IAS = EAS) the lift coefficient is CLmax / 1.23^2 (1.732 for flaps 32),
whatever the weight: the regression evaluates the AoA there.
"""
import argparse, json, math, os, sys
import numpy as np

# ------------------------------------------------------------------------------------------------ constants
S_M2 = 430.5 * 0.09290304; RHO0 = 1.225; G = 9.80665; KT = 1.943844; LB_KG = 0.45359237; FPS_KT = 1.68781
CLMAX = {0: 1.62, 12: 1.88, 20: 2.21, 32: 2.62}; K_REF = 1.23
FLAP_DEG = [0, 12, 20, 32]
# FlightGlobal 'Joining the jet set' (Jet 1, PW306B, 1998) and other reference points used for comparison
FT_LIMIT = {12: 200, 20: 180, 32: 145}            # flap extension at the limit speeds 'balloons' (kt)
FT_STALL = {0: dict(trim=135, shaker=107, pusher=103), 32: dict(trim=100, shaker=82, pusher=80.5)}   # 16,000 ft, flight idle
FT_STALL_KG = 11200.0                              # article weight for the flaps-32 stall (~11,200 kg; clean taken the same, approx.)
CHART_ROC = {22500: 1470, 27500: 1060, 32500: 485}  # time-to-climb chart, MTOW ISA+10 (fpm)
HEAVY_KG = 14500.0
MTOW_KG = 15660.0                                  # Told.ts MTOW_REF_KG (Eurocontrol) - the chart's MTOW is assumed to be this
K_IND = 0.036                                      # induced-drag factor of the v0.25b polar (make_cfg.py), for the weight scaling only
CL_REF = CLMAX[32] / K_REF ** 2

# ------------------------------------------------------------------------------------------------ loading
COLS_USED = ['t', 'palt', 'ias', 'tas', 'mach_x1000', 'vs', 'n1a', 'n1b', 'thra_lb', 'thrb_lb', 'wt_lb', 'aoa_x10', 'pitch_x10',
             'bank', 'flaps', 'gear', 'spoil', 'oat', 'gnd', 'apbits', 'fma_vert', 'gsi', 'hdg', 'wdir', 'wspd', 'tla1', 'tla2',
             'elev', 'ail', 'trim', 'nz_x100', 'q_x10', 'p_x10', 'gs', 'sps', 'vsw', 'flapdeg', 'ra']


class Rec:
    """one recording: every column as a float array (NaN where absent), plus derived signals"""

    def __init__(self, path):
        self.path = path; self.name = os.path.basename(path)
        with open(path) as fh:
            j = json.load(fh)
        if isinstance(j, dict) and 'rows' in j:
            rows = j['rows']
        elif isinstance(j, dict) and 'segments' in j:
            rows = [r for s in j['segments'] for r in s.get('rows', [])]
        elif isinstance(j, list):
            raise ValueError('%s: bare list without cols' % path)
        else:
            raise ValueError('%s: no rows / segments' % path)
        cols = list(j['cols']); n = len(cols)
        R = np.array([[np.nan if (v is None or isinstance(v, (str, bool))) else v for v in (list(r) + [None] * n)[:n]] for r in rows], float)
        if R.ndim != 2 or len(R) == 0:
            raise ValueError('%s: empty' % path)
        self.cols = cols; self.n = len(R)
        self.c = {k: R[:, i] for i, k in enumerate(cols)}
        self.missing = [k for k in COLS_USED if k not in self.c]
        order = np.argsort(self.col('t'), kind='stable')            # time order (segmented pulls)
        if np.any(np.diff(self.col('t')) < 0):
            self.c = {k: v[order] for k, v in self.c.items()}
        self._derive()

    def has(self, k):
        return k in self.c and np.isfinite(self.c[k]).any()

    def col(self, k, default=np.nan):
        return self.c[k] if k in self.c else np.full(self.n, default, float)

    def _derive(self):
        c = self.col
        self.t = c('t'); self.palt = c('palt'); self.ias = c('ias'); self.tas = c('tas'); self.vs = c('vs')
        self.wt = c('wt_lb'); self.wkg = self.wt * LB_KG
        self.pitch = c('pitch_x10') / 10; self.aoa = c('aoa_x10') / 10; self.bank = c('bank')
        self.flaps = np.nan_to_num(c('flaps', 0)).astype(int).clip(0, 3)
        self.flapnom = np.array(FLAP_DEG)[self.flaps].astype(float)
        self.flapdeg = c('flapdeg') if self.has('flapdeg') else self.flapnom.copy()
        self.gear = np.nan_to_num(c('gear', 0)); self.gnd = np.nan_to_num(c('gnd', 0))
        self.air = (self.gnd < 0.5) & (self.ias > 50)
        n1 = np.vstack([c('n1a'), c('n1b')]); self.n1 = np.nanmean(np.where(np.isfinite(n1), n1, np.nan), axis=0) if np.isfinite(n1).any() else np.full(self.n, np.nan)
        self.thr = c('thra_lb') + c('thrb_lb')
        self.nz = c('nz_x100') / 100 if self.has('nz_x100') else np.ones(self.n)
        self.nz_rec = self.has('nz_x100')
        self.roll = -c('p_x10') / 10          # deg/s, + = bank increasing (recorder bank convention; verified per file in roll())
        self.ail = c('ail'); self.elev = c('elev'); self.trim = c('trim')
        self.ap = np.nan_to_num(c('apbits', 0)).astype(int)
        self.oat = c('oat')
        self.isa = np.where(self.palt < 36089, 15 - 1.98 * self.palt / 1000, -56.5)
        self.isadev = self.oat - self.isa
        h = self.palt
        p = np.where(h < 36089, 101325 * np.clip(1 - 6.8756e-6 * h, 0.05, 1) ** 5.2559, 22632 * np.exp(-(h - 36089) * 0.3048 / 6341.6))
        self.rho = p / (287.05 * (self.oat + 273.15))
        tas = self.tas * FPS_KT
        self.gam = np.degrees(np.arcsin(np.clip(self.vs / 60 / np.maximum(tas, 1), -1, 1)))          # air-path angle (no vertical wind)
        gs = c('gs')
        self.gam_gnd = np.degrees(np.arctan2(self.vs / 60, np.maximum(gs, 1) * FPS_KT)) if self.has('gs') else np.full(self.n, np.nan)
        q_ias = 0.5 * RHO0 * (self.ias / KT) ** 2
        self.cl_ias = self.nz * self.wkg * G / np.maximum(q_ias, 1) / S_M2                              # IAS-based: = CLmax/1.23^2 at Vref
        q_tas = 0.5 * self.rho * (self.tas / KT) ** 2
        self.cl = self.nz * self.wkg * G / np.maximum(q_tas, 1) / S_M2
        self.q_tas = q_tas
        # height above the field: radio altitude when recorded, else pressure altitude minus the next (or last) ground contact's
        if self.has('ra'):
            self.hagl = c('ra'); self.hsrc = 'RA'
        else:
            fe = np.full(self.n, np.nan); gi = np.where(self.gnd > 0.5)[0]
            if len(gi):
                nxt = np.searchsorted(gi, np.arange(self.n)); nxt = np.clip(nxt, 0, len(gi) - 1)
                fe = self.palt[gi[nxt]]
            self.hagl = self.palt - fe; self.hsrc = 'palt - touchdown palt'
        # smoothed time derivatives (central difference over +-2 s)
        self.dias = self.deriv(self.ias, 2.0); self.dtas = self.deriv(self.tas, 3.0)

    def deriv(self, y, half):
        t = self.t; out = np.full(self.n, np.nan)
        lo = np.searchsorted(t, t - half); hi = np.searchsorted(t, t + half, side='right') - 1
        ok = (hi > lo) & ((t[hi] - t[lo]) > half) & ((t[hi] - t[lo]) < 3 * half)
        out[ok] = (y[hi[ok]] - y[lo[ok]]) / (t[hi[ok]] - t[lo[ok]])
        return out

    def at(self, t0):
        return int(np.clip(np.searchsorted(self.t, t0), 0, self.n - 1))


def vsr_kt(wkg, flapdeg):
    cl = CLMAX.get(int(flapdeg), CLMAX[0])
    return np.sqrt(2 * wkg * G / (RHO0 * S_M2 * cl)) * KT


def vref_kt(wkg, flapdeg=32):
    return K_REF * vsr_kt(wkg, flapdeg)


def runs(mask, t=None, gap=2.0):
    """contiguous True runs as (start, end_inclusive), joining gaps up to `gap` s"""
    idx = np.where(mask)[0]
    if not len(idx):
        return []
    out = []; s = idx[0]; p = idx[0]
    for i in idx[1:]:
        if (t is not None and t[i] - t[p] > gap) or (t is None and i - p > 1):
            out.append((s, p)); s = i
        p = i
    out.append((s, p))
    return out


def fmt(x, f='%.1f', na='-'):
    try:
        return na if x is None or not np.isfinite(x) else f % x
    except TypeError:
        return str(x)


def table(head, rows):
    print('| ' + ' | '.join(head) + ' |'); print('|' + '---|' * len(head))
    for r in rows:
        print('| ' + ' | '.join(str(x) for x in r) + ' |')
    print()


def pct(a, q):
    a = a[np.isfinite(a)]
    return np.percentile(a, q) if len(a) else np.nan


def med(a):
    a = a[np.isfinite(a)]
    return float(np.median(a)) if len(a) else np.nan


def apmode(bits):
    s = []
    if bits & 512: s.append('AP')
    elif bits & 1024: s.append('FD')
    for b, n in ((16, 'GS'), (4, 'APR'), (128, 'ALT'), (64, 'VS'), (32, 'FLC')):
        if bits & b: s.append(n)
    return '+'.join(s) if s else 'off'


def ols(X, y):
    """least squares with intercept; returns coef, residual std, (X'X)^-1"""
    A = np.column_stack([np.ones(len(y))] + list(X))
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    r = y - A @ coef; dof = max(1, len(y) - A.shape[1]); s = math.sqrt(float(r @ r) / dof)
    return coef, s, np.linalg.pinv(A.T @ A)


CSV = {}


def csv_add(name, head, rows):
    CSV.setdefault(name, [head]).extend(rows)


# ------------------------------------------------------------------------------------------------ 1. approach attitude
def approach_segments(r):
    """flaps 32 (handle 3) + gear down, airborne; from the later of flaps-at-32 / GS capture-or-run-start down to 50 ft (or the
    go-around: the lowest point before a climb)"""
    segs = []
    cond = r.air & (r.gear > 0.5) & (r.flaps >= 3)
    for a, b in runs(cond, r.t, gap=3.0):
        full = np.where(r.flapdeg[a:b + 1] >= 31)[0]
        if not len(full):
            continue
        s = a + full[0]
        gsi = np.where((r.ap[max(0, a - 400):b + 1] & 16) > 0)[0]
        gs_t = r.t[max(0, a - 400) + gsi[0]] if len(gsi) else np.nan
        # end: first sample at / below 50 ft, else a go-around (VS > +300 fpm for 3 s after descending), else run end
        e = b; kind = 'up-and-away run (no landing / GA)'
        low = np.where(r.hagl[s:b + 1] <= 50)[0]
        if len(low):
            e = s + low[0]; kind = 'to 50 ft'
        else:
            up = np.where((r.vs[s:b + 1] > 300) & (r.n1[s:b + 1] > 80))[0]
            if len(up):
                e = s + up[0]; kind = 'go-around at %.0f ft' % r.hagl[e]
            elif b + 1 < r.n and r.gnd[b + 1] > 0.5:
                kind = 'touchdown (no RA <= 50 sample)'
        if e - s < 6:
            continue
        segs.append(dict(s=s, e=e, kind=kind, gs_t=gs_t, start_t=r.t[a]))
    return segs


def stabilized(r, i0, i1):
    m = np.zeros(r.n, bool); m[i0:i1 + 1] = True
    return (m & (r.hagl >= 100) & (r.hagl <= 1500) & (np.abs(r.bank) <= 7) & (r.gam >= -4.5) & (r.gam <= -1.5)
            & (np.abs(np.nan_to_num(r.dias, nan=9)) <= 1.0) & (r.flapdeg >= 31) & (np.abs(r.nz - 1) <= 0.12))


def lift_mask(r, i0=None, i1=None):
    """samples usable for the trimmed AoA-CL relation: flaps 32 + gear, airborne, out of ground effect (>= 70 ft ~ 1 span), wings ~level, ~1 g"""
    m = r.air & (r.gear > 0.5) & (r.flapdeg >= 31) & (r.hagl >= 70) & (np.abs(r.bank) <= 10) & (np.abs(r.nz - 1) <= 0.15)
    m &= np.isfinite(r.aoa) & np.isfinite(r.cl_ias) & (np.abs(r.aoa) < 30) & (r.cl_ias <= 2.0)     # CL <= 2.0: >= ~0.93 Vref, below the stall break
    if i0 is not None:
        w = np.zeros(r.n, bool); w[i0:i1 + 1] = True; m &= w
    return m


def approach(recs):
    print('## 1. Approach attitude (flaps 32 + gear down)\n')
    print('Window per approach: from flaps at 32 deg (or the run start) with the gear down to 50 ft above the field (%s), or to the '
          'go-around.  "stab" = 100-1,500 ft, |bank| <= 7 deg, air path -4.5..-1.5 deg, |dIAS/dt| <= 1 kt/s, |nz-1| <= 0.12.  '
          'Vref = 1.23 VSR(flaps 32) at the recorded weight.  FPA = air-path angle asin(VS/TAS) (still air); gnd = atan(VS/GS).  '
          'Values are medians [10th-90th percentile].\n' % ', '.join(sorted({r.hsrc for r in recs})))
    rows = []; allseg = []
    for r in recs:
        for k, sg in enumerate(approach_segments(r)):
            s, e = sg['s'], sg['e']; w = np.arange(s, e + 1)
            st = stabilized(r, s, e); sw = np.where(st)[0]
            wkg = med(r.wkg[w]); vr = vref_kt(wkg)
            dv = r.ias - vref_kt(r.wkg)
            apf = np.mean((r.ap[w] & 512) > 0)
            use = sw if len(sw) >= 6 else w
            off = med((r.pitch - r.aoa - r.gam)[use])
            row = [r.name.replace('ftrec_', '').replace('.json', ''), '%.0f-%.0f' % (r.t[s], r.t[e]), sg['kind'],
                   fmt(r.t[s] - sg['gs_t'], '%+.0f s') if np.isfinite(sg['gs_t']) else 'no GS',
                   '%.0f lb / %.0f kg' % (wkg / LB_KG, wkg), '%.1f' % vr,
                   '%s [%s..%s]' % (fmt(med(dv[use]), '%+.1f'), fmt(pct(dv[use], 10), '%+.0f'), fmt(pct(dv[use], 90), '%+.0f')),
                   '%s [%s..%s]' % (fmt(med(r.pitch[use])), fmt(pct(r.pitch[use], 10)), fmt(pct(r.pitch[use], 90))),
                   '%s [%s..%s]' % (fmt(med(r.aoa[use])), fmt(pct(r.aoa[use], 10)), fmt(pct(r.aoa[use], 90))),
                   '%s / %s' % (fmt(med(r.gam[use])), fmt(med(r.gam_gnd[use]))), fmt(med(r.n1[use])), fmt(med(r.cl_ias[use]), '%.2f'),
                   fmt(off, '%+.1f'), '%d/%d' % (len(sw), len(w)), '%.0f %%' % (100 * apf)]
            rows.append(row); allseg.append((r, sg, st))
            csv_add('approach', ['rec', 't0', 't1', 'end', 'wt_kg', 'vref', 'dv_med', 'pitch_med', 'aoa_med', 'fpa_air', 'fpa_gnd', 'n1', 'cl_ias', 'n_stab', 'ap_frac'],
                    [[r.name, r.t[s], r.t[e], sg['kind'], wkg, vr, med(dv[use]), med(r.pitch[use]), med(r.aoa[use]), med(r.gam[use]),
                      med(r.gam_gnd[use]), med(r.n1[use]), med(r.cl_ias[use]), len(sw), apf]])
    if not rows:
        print('**No flaps-32 + gear-down approach found.**\n'); return None
    table(['rec', 't (s)', 'end', 'window start - GS capture', 'weight', 'Vref kt', 'IAS-Vref kt', 'pitch deg', 'AoA deg', 'FPA air / gnd deg',
           'N1 %', 'CL(IAS)', 'pitch-AoA-FPA', 'n stab/all', 'AP on'], rows)
    print('(Statistics use the "stab" samples when there are at least 6, else the whole window.  pitch-AoA-FPA should be ~0 in '
          'still air; a few tenths negative in a gusty hand-flown final = vertical wind / turbulence.)\n')

    # ---- regressions -> pitch at Vref on a 3 deg path
    print('### Pitch at Vref on a 3 deg path\n')
    print('At Vref (1 g) CL(IAS) = 2.62 / 1.23^2 = %.3f for any weight, so the model\'s AoA at Vref is read off its own trimmed '
          'lift curve; in still air pitch = AoA + FPA, i.e. AoA(Vref) - 3 deg on a 3 deg path.\n' % CL_REF)
    res = []

    def blocks(r, m, ys, blk=5.0):
        """5-s block means of the masked samples (gust noise in IAS / nz would otherwise flatten the fitted slopes)"""
        idx = np.where(m)[0]
        if not len(idx):
            return [np.zeros(0) for _ in ys]
        b = np.floor((r.t[idx] - r.t[idx[0]]) / blk).astype(int); out = [[] for _ in ys]
        for k in np.unique(b):
            j = idx[b == k]
            if len(j) >= 5:
                for o, y in zip(out, ys):
                    o.append(np.nanmean(y[j]))
        return [np.array(o) for o in out]

    rows = []
    # (A) AoA = a + b CL(IAS) on all flaps-32 + gear samples of the approach windows (incl. the deceleration), out of ground effect
    X = []; Y = []; grp = []; XB = []; YB = []; GB = []; NZ = []
    for gi, (r, sg, st) in enumerate(allseg):
        m = lift_mask(r, sg['s'], sg['e'])
        X.append(r.cl_ias[m]); Y.append(r.aoa[m]); grp.append(np.full(m.sum(), gi)); NZ.append(r.nz[m])
        xb, yb = blocks(r, m, [r.cl_ias, r.aoa]); XB.append(xb); YB.append(yb); GB.append(np.full(len(xb), gi))
    X = np.concatenate(X); Y = np.concatenate(Y); grp = np.concatenate(grp); NZ = np.concatenate(NZ); XB = np.concatenate(XB); YB = np.concatenate(YB); GB = np.concatenate(GB)
    if len(XB) >= 6 and np.ptp(XB) > 0.1:
        coef, s, inv = ols([XB], YB)
        a_ref = coef[0] + coef[1] * CL_REF; x0 = np.array([1, CL_REF]); se = s * math.sqrt(x0 @ inv @ x0)
        jk = []
        for g in np.unique(GB):
            k = GB != g
            if k.sum() >= 6 and np.ptp(XB[k]) > 0.1:
                cc, _, _ = ols([XB[k]], YB[k]); jk.append(cc[0] + cc[1] * CL_REF)
        rows.append(['**A: AoA = a + b CL(IAS), 5-s block means, flaps-32 + gear >= 70 ft** (%d blocks, CL %.2f-%.2f)' % (len(XB), XB.min(), XB.max()),
                     '%.2f + %.2f CL' % (coef[0], coef[1]), '%.2f' % a_ref, '**%+.2f**' % (a_ref - 3),
                     '+-%.2f (resid %.2f deg)' % (se, s), ('%+.2f..%+.2f' % (min(jk) - 3, max(jk) - 3)) if jk else '-'])
        res.append(('A', a_ref - 3, se, jk, XB.max()))
        vr_med = med(np.array([vref_kt(med(r.wkg[sg['s']:sg['e'] + 1])) for r, sg, st in allseg]))
        spd = [(d, coef[0] + coef[1] * CL_REF * (vr_med / (vr_med + d)) ** 2 - 3) for d in (0, 5, 10, 15, 20)]
        c1, s1, _ = ols([X], Y)
        rows.append(['A1: same on the raw samples (n %d)' % len(X), '%.2f + %.2f CL' % (c1[0], c1[1]), '%.2f' % (c1[0] + c1[1] * CL_REF),
                     '%+.2f' % (c1[0] + c1[1] * CL_REF - 3), 'resid %.2f deg' % s1, '-'])
        hi = XB > np.median(XB)
        if hi.sum() >= 4 and np.ptp(XB[hi]) > 0.05:
            c2, _, _ = ols([XB[hi]], YB[hi])
            rows.append(['A2: upper half of the CL range only (CL > %.2f)' % np.median(XB), '%.2f + %.2f CL' % (c2[0], c2[1]), '%.2f' % (c2[0] + c2[1] * CL_REF),
                         '%+.2f' % (c2[0] + c2[1] * CL_REF - 3), '-', '-'])
        if len(XB) >= 10:
            aq = np.polyval(np.polyfit(XB, YB, 2), CL_REF)
            rows.append(['A3: quadratic in CL (curvature check)', '-', '%.2f' % aq, '%+.2f' % (aq - 3), '-', '-'])
        near = (np.abs(X - CL_REF) <= 0.08) & (np.abs(NZ - 1) <= 0.03)
        rows.append(['A4: raw samples with |CL - %.3f| <= 0.08 and |nz - 1| <= 0.03, no fit (= IAS within ~2.5 %% of Vref at 1 g)' % CL_REF, 'n %d' % near.sum(),
                     fmt(med(Y[near]), '%.2f'), fmt(med(Y[near]) - 3, '%+.2f'),
                     ('[%s..%s] (10-90 %%)' % (fmt(pct(Y[near], 10) - 3, '%+.1f'), fmt(pct(Y[near], 90) - 3, '%+.1f'))) if near.any() else '-', '-'])
        csv_add('lift_curve', ['cl_ias', 'aoa', 'approach'], [[x, y, g] for x, y, g in zip(X, Y, grp)])
    # (B / C) on the stabilized samples, 5-s block means
    DV = []; PI = []; GM = []; AO = []; G2 = []
    for gi, (r, sg, st) in enumerate(allseg):
        dvb, pb, gb, ab = blocks(r, st, [r.ias - vref_kt(r.wkg), r.pitch, r.gam, r.aoa])
        DV.append(dvb); PI.append(pb); GM.append(gb); AO.append(ab); G2.append(np.full(len(dvb), gi))
    DV = np.concatenate(DV); PI = np.concatenate(PI); GM = np.concatenate(GM); AO = np.concatenate(AO); G2 = np.concatenate(G2)
    if len(DV) >= 6 and np.ptp(DV) > 2:
        coef, s, inv = ols([DV, GM + 3], PI)
        se = s * math.sqrt(np.array([1, 0, 0]) @ inv @ np.array([1, 0, 0]))
        jk = []
        for g in np.unique(G2):
            k = G2 != g
            if k.sum() >= 6 and np.ptp(DV[k]) > 2:
                cc, _, _ = ols([DV[k], GM[k] + 3], PI[k]); jk.append(cc[0])
        rows.append(['B: pitch = c0 + c1 (IAS-Vref) + c2 (FPA+3), stabilized 5-s blocks (%d, IAS-Vref %+.0f..%+.0f kt)' % (len(DV), DV.min(), DV.max()),
                     'c1 %.3f deg/kt, c2 %.2f' % (coef[1], coef[2]), '-', '%+.2f' % coef[0], '+-%.2f (resid %.2f deg)' % (se, s),
                     ('%+.2f..%+.2f' % (min(jk), max(jk))) if jk else '-'])
        c3, s3, inv3 = ols([DV], AO)
        se3 = s3 * math.sqrt(np.array([1, 0]) @ inv3 @ np.array([1, 0]))
        rows.append(['C: AoA = d0 + d1 (IAS-Vref), stabilized 5-s blocks', 'd1 %.3f deg/kt' % c3[1], '%.2f' % c3[0], '%+.2f' % (c3[0] - 3), '+-%.2f' % se3, '-'])
        res.append(('B', coef[0], se, jk, None))
    elif len(DV):
        rows.append(['B/C: the stabilized samples span only %.1f kt of IAS-Vref - no speed regression' % np.ptp(DV), '-', '-', '-', '-', '-'])
    table(['estimate', 'fit', 'AoA at Vref deg', 'pitch at Vref, 3 deg path', 'uncertainty (1 sigma)', 'leave-one-approach-out'], rows)
    if res and res[0][0] == 'A':
        print('Pitch on a still-air 3 deg path vs speed (fit A, 1 g, Vref %.0f kt = the approaches\' median):\n' % vr_med)
        table(['IAS'] + ['Vref%s' % ('+%d' % d if d else '') for d, _ in spd], [['pitch deg'] + ['%+.1f' % v for _, v in spd]])
    if res:
        k, v, e, jk, xmax = res[0]
        spread = [v - 2 * e, v + 2 * e] + [x - 3 for x in jk] if k == 'A' else [v - 2 * e, v + 2 * e]
        lo, hi = min(spread), max(spread)
        verdict = 'NOSE-DOWN as expected' if hi < 0 else ('NOSE-UP: NOT the expected slight nose-down' if lo > 0 else 'about level: NOT the expected -1..-1.5 deg nose-down' if lo > -1 else 'consistent with the expected nose-down')
        print('**Model pitch at Vref on a 3 deg path (estimate %s): %+.1f deg, spread %+.1f..%+.1f deg (2 sigma and leave-one-approach-out) -> %s.**  '
              'Expected (the author: slight nose-down like the CRJ200; the export-based prediction): about -1 to -1.5 deg.%s  '
              'B / C regress on IAS - Vref and extrapolate from the stabilized speeds (median %s kt above Vref) with a straight line; gust noise in IAS '
              'and the 1/V^2 curvature of CL make them read low - the lift-curve estimate A is the one to use.\n'
              % (k, v, lo, hi, verdict, (' The fit reaches CL %.2f; Vref is CL %.3f.' % (xmax, CL_REF)) if xmax else '', fmt(med(DV), '%+.0f') if len(DV) else '-'))
    return allseg


# ------------------------------------------------------------------------------------------------ 2. flap balloon
def balloon(recs, win=10.0):
    print('## 2. Flap extension (balloon)\n')
    print('Every in-flight flap-handle increase.  Base = mean over the 1 s before the selection; the response is over the next %.0f s '
          '(flap travel continues for several seconds; "travel" = time for flapdeg to reach the new detent).  dAlt / dVS / dPitch / '
          'dnz = max excursion above the base; dElev / dTrim = change at +%.0f s (elevator + = trailing edge up = nose-up command).  '
          'Limit-speed reference (FlightGlobal 1998): 12 deg at 200 kt, 20 at 180, 32 at 145 balloon.\n' % (win, win))
    rows = []
    for r in recs:
        ev = np.where((np.diff(r.flaps) > 0) & r.air[1:])[0] + 1
        for i in ev:
            t0 = r.t[i]; b = (r.t >= t0 - 1.0) & (r.t < t0); b = b if b.sum() else (np.arange(r.n) == i - 1)
            w = (r.t >= t0) & (r.t <= t0 + win)
            if w.sum() < 3:
                continue
            nxt = ev[ev > i]; ovl = (r.t[nxt[0]] - t0) if len(nxt) and r.t[nxt[0]] - t0 < win else None
            fa, fb = FLAP_DEG[r.flaps[i - 1]], FLAP_DEG[r.flaps[i]]
            tr = np.where((r.t >= t0) & (r.flapdeg >= fb - 1))[0]; trav = r.t[tr[0]] - t0 if len(tr) and r.has('flapdeg') else np.nan
            base = lambda y: np.nanmean(y[b])
            iend = np.where(w)[0][-1]
            apb = r.ap[i]; apfrac = np.mean((r.ap[w] & 512) > 0)
            gear = int(r.gear[i])
            if apfrac > 0.5:
                state = 'AP %s - CONFOUNDED (AP holds the path)' % apmode(apb)
            elif not r.has('elev'):
                state = 'hand (no elevator column - stick state unknown)'
            else:
                de = abs(r.elev[iend] - base(r.elev))
                state = ('hand, stick ~fixed (|dElev| %.0f %%)' % de) if np.isfinite(de) and de <= 3 else ('hand, stick moved (|dElev| %s %%) - confounded' % fmt(de, '%.0f'))
            ref = FT_LIMIT.get(fb)
            rows.append([r.name.replace('ftrec_', '').replace('.json', ''), '%.0f' % t0, '%d->%d' % (fa, fb) + (' gear dn' if gear else ''),
                         '%.0f' % r.ias[i], ('%+.0f' % (r.ias[i] - ref)) if ref else '-', '%.0f' % r.palt[i], '%.0f' % (r.wkg[i]),
                         fmt(trav, '%.1f'), '%+.0f' % (np.nanmax(r.palt[w]) - base(r.palt)), '%+.0f' % (np.nanmax(r.vs[w]) - base(r.vs)),
                         '%+.1f' % (np.nanmax(r.pitch[w]) - base(r.pitch)), fmt(np.nanmax(r.nz[w]) - base(r.nz), '%+.2f') if r.nz_rec else '-',
                         fmt(r.elev[iend] - base(r.elev), '%+.0f'), fmt(r.trim[iend] - base(r.trim), '%+.0f'),
                         '%+.0f' % (r.ias[iend] - r.ias[i]), state + (' / next flap at +%.0f s' % ovl if ovl is not None else '')])
            csv_add('balloon', ['rec', 't', 'from', 'to', 'ias', 'palt', 'wt_kg', 'travel_s', 'dalt', 'dvs', 'dpitch', 'dnz', 'delev', 'dtrim', 'dias', 'ap_frac'],
                    [[r.name, t0, fa, fb, r.ias[i], r.palt[i], r.wkg[i], trav, np.nanmax(r.palt[w]) - base(r.palt), np.nanmax(r.vs[w]) - base(r.vs),
                      np.nanmax(r.pitch[w]) - base(r.pitch), np.nanmax(r.nz[w]) - base(r.nz), r.elev[iend] - base(r.elev), r.trim[iend] - base(r.trim),
                      r.ias[iend] - r.ias[i], apfrac]])
    if not rows:
        print('**No in-flight flap extension found.**\n'); return
    table(['rec', 't s', 'flap deg', 'IAS kt', 'IAS - limit-speed point', 'palt ft', 'wt kg', 'travel s', 'dAlt ft', 'dVS fpm', 'dPitch deg',
           'dnz g', 'dElev %', 'dTrim %', 'dIAS kt', 'control state'], rows)
    clean = [x for x in rows if x[-1].startswith('hand, stick ~fixed')]
    print('Clean (AP off, stick ~fixed, no overlapping selection) extensions: %d of %d.\n' % (len([x for x in clean if 'next flap' not in x[-1]]), len(rows)))
    # summary per flap step and control state: with the AP holding the path, the trim it adds is the measure of the flap pitching moment
    summ = []
    for step in sorted({x[2].replace(' gear dn', '') for x in rows}, key=lambda z: int(z.split('->')[1])):
        for kind, f in (('AP on', lambda z: z.startswith('AP')), ('hand-flown', lambda z: z.startswith('hand'))):
            sel = [x for x in rows if x[2].replace(' gear dn', '') == step and f(x[-1])]
            if not sel:
                continue
            g = lambda col: np.array([float(x[col]) if x[col] not in ('-',) else np.nan for x in sel])
            summ.append([step, kind, '%d' % len(sel), '%.0f-%.0f' % (np.nanmin(g(3)), np.nanmax(g(3))), '%+.0f' % np.nanmedian(g(8)), '%+.0f' % np.nanmedian(g(9)),
                         '%+.1f' % np.nanmedian(g(10)), '%+.0f' % np.nanmedian(g(12)), '%+.0f [%+.0f..%+.0f]' % (np.nanmedian(g(13)), np.nanmin(g(13)), np.nanmax(g(13))),
                         '%+.0f' % np.nanmedian(g(14))])
    print('Summary by flap step (medians).  With the AP holding the path a nose-up flap moment shows as nose-DOWN trim (dTrim < 0) although the '
          'aircraft is slowing (slowing alone needs nose-up trim).\n')
    table(['step', 'control', 'n', 'IAS range', 'dAlt ft', 'dVS fpm', 'dPitch deg', 'dElev %', 'dTrim % [range]', 'dIAS kt'], summ)


# ------------------------------------------------------------------------------------------------ 3. roll
def roll(recs, top=6):
    print('## 3. Roll rate vs aileron\n')
    print('Roll rate = ROTATION VELOCITY BODY Z (p_x10 / 10, deg/s).  Sign check per file: corr(p, d bank/dt).  Peaks = the largest |p| '
          'events (>= 10 s apart) with the aileron at the peak and the largest |aileron| within +-2 s.  "p per 100 %" = |p| / |ail| x 100 '
          '- a LINEAR extrapolation, only meaningful if the roll reached steady state.  Sampling ~1.7 Hz: peaks of short inputs are '
          'under-read.\n')
    allrows = []; fullrows = []
    for r in recs:
        if not r.has('p_x10') or not r.has('ail'):
            print('- %s: no p_x10 / ail columns - no roll data.' % r.name); continue
        db = r.deriv(r.bank, 1.0); m = r.air & np.isfinite(db) & (np.abs(db) > 3)
        sc = np.corrcoef(r.roll[m], db[m])[0, 1] if m.sum() > 10 else np.nan
        ap_ = np.abs(r.roll); ap_[~r.air] = 0; ap_ = np.nan_to_num(ap_)
        picked = []
        for i in np.argsort(-ap_):
            if ap_[i] < 3 or len(picked) >= top:
                break
            if all(abs(r.t[i] - r.t[j]) > 10 for j in picked):
                picked.append(i)
        for i in sorted(picked, key=lambda k: -ap_[k]):
            w = (r.t >= r.t[i] - 2) & (r.t <= r.t[i] + 2)
            amax = np.nanmax(np.abs(r.ail[w]))
            b0 = r.bank[r.at(r.t[i] - 3)]; b1 = r.bank[r.at(r.t[i] + 3)]
            allrows.append([r.name.replace('ftrec_', '').replace('.json', ''), '%.0f' % r.t[i], '%.0f' % r.ias[i], '%.0f' % r.palt[i], '%d' % FLAP_DEG[r.flaps[i]],
                            apmode(r.ap[i]), '%.1f' % ap_[i], '%+.0f' % r.ail[i], '%.0f' % amax, '%+.0f -> %+.0f' % (b0, b1),
                            fmt(ap_[i] / amax * 100 if amax >= 5 else np.nan, '%.0f'), fmt(sc, '%+.2f')])
        full = r.air & (np.abs(r.ail) >= 90)
        for a, b in runs(full, r.t, gap=2.0):
            w = np.arange(a, b + 1); ww = (r.t >= r.t[a] - 2) & (r.t <= r.t[b] + 3)
            # v1.19 recorder columns (pilot wheel input, sideslip, yaw rate, yaw damper) when present
            yk = '%.0f' % np.nanmax(np.abs(r.col('yokex')[w])) if r.has('yokex') else '-'
            bt = '%.1f' % (np.nanmax(np.abs(r.col('beta_x10')[ww])) / 10) if r.has('beta_x10') else '-'
            yr = '%.1f' % (np.nanmax(np.abs(r.col('r_x10')[ww])) / 10) if r.has('r_x10') else '-'
            yd = ('on' if np.nanmax(r.col('yd')[w]) > 0.5 else 'off') if r.has('yd') else '-'
            fullrows.append([r.name.replace('ftrec_', '').replace('.json', ''), '%.0f-%.0f' % (r.t[a], r.t[b]), '%.0f' % med(r.ias[w]), apmode(r.ap[a]),
                             '%.0f' % np.nanmax(np.abs(r.ail[w])), '%.1f' % np.nanmax(np.abs(r.roll[ww])),
                             '%+.0f -> %+.0f' % (r.bank[a], r.bank[min(r.n - 1, b + 4)]), yk, bt, yr, yd])
    if allrows:
        table(['rec', 't s', 'IAS', 'palt', 'flap', 'AP', '|p| peak deg/s', 'ail at peak %', 'max |ail| +-2 s %', 'bank -3 s -> +3 s',
               'p per 100 % ail (lin.)', 'sign corr(p, dbank/dt)'], allrows)
    print('### Full-deflection (|ail| >= 90 %) samples in the air\n')
    if fullrows:
        table(['rec', 't s', 'IAS', 'AP', 'max |ail| %', 'max |p| deg/s (window +-2/3 s)', 'bank start -> end',
               'max |wheel| % (v1.19)', 'max |beta| deg', 'max |yaw rate| deg/s', 'YD'], fullrows)
    else:
        print('**None: no recording has a full-deflection roll in the air.**\n')
    csv_add('roll_peaks', ['rec', 't', 'ias', 'palt', 'flap', 'ap', 'p_peak', 'ail_at_peak', 'ail_max', 'bank', 'p_per100', 'sign_corr'], allrows)


# ------------------------------------------------------------------------------------------------ 4. climb
def climb(recs):
    print('## 4. Climb rate vs altitude, weight and ISA deviation\n')
    print('Samples: airborne, gear up, |bank| <= 10 deg, VS >= 300 fpm, N1 >= 85 %% (climb thrust).  ROCe = energy-corrected climb rate '
          '= VS + (TAS / g) dTAS/dt (what the aircraft would climb at constant TAS).  ISA dev = OAT - (15 - 1.98 x palt / 1000).  '
          'Bands of 2,500 ft; medians.  Chart (MTOW, ISA+10): %s.  Heavy = > %.0f kg.\n'
          % (', '.join('FL%d %d fpm' % (k // 100, v) for k, v in CHART_ROC.items()), HEAVY_KG))
    rows = []; heavy = []; hot = []; chart = []
    for r in recs:
        roce = r.vs + (r.tas * FPS_KT / 32.174) * r.dtas * FPS_KT * 60
        tla = 8 + 0.62 * r.col('tla1')                      # LVars.tlaDeg (TMJ 76: IDLE 8, MAX CRUISE 44, MAX CLIMB 52, TAKE OFF 70)
        m = r.air & (r.gear < 0.5) & (np.abs(r.bank) <= 10) & (r.vs >= 300) & (r.n1 >= 85)
        for lo in range(0, 40000, 2500):
            k = m & (r.palt >= lo) & (r.palt < lo + 2500)
            if k.sum() < 4:
                continue
            fl = med(r.flapnom[k])
            rows.append([r.name.replace('ftrec_', '').replace('.json', ''), '%d-%d' % (lo, lo + 2500), '%d' % k.sum(), '%.0f' % fl, '%.0f' % med(r.ias[k]),
                         '%.3f' % (med(r.col('mach_x1000')[k]) / 1000), '%.0f' % med(r.wkg[k]), '%.0f' % med(r.oat[k]), '%+.0f' % med(r.isadev[k]),
                         detent(med(tla[k])), '%.1f / %s' % (med(r.n1[k]), fmt(med(r.col('n1tgt1')[k]))), '%.0f' % med(r.vs[k]), '%.0f' % med(roce[k]), '%.1f' % med(r.pitch[k])])
            csv_add('climb', ['rec', 'band', 'n', 'flap', 'ias', 'mach', 'wt_kg', 'oat', 'isadev', 'n1', 'vs', 'roce', 'pitch'],
                    [[r.name, lo, k.sum(), fl, med(r.ias[k]), med(r.col('mach_x1000')[k]) / 1000, med(r.wkg[k]), med(r.oat[k]), med(r.isadev[k]), med(r.n1[k]),
                      med(r.vs[k]), med(roce[k]), med(r.pitch[k])]])
        if m.any():
            mc = m & (np.abs(tla - 52) <= 1.5)
            heavy.append((r.name, np.nanmax(r.wkg[m]), np.nanmax(r.wkg[mc]) if mc.any() else np.nan))
            hot.append((r.name, np.nanmax(r.isadev[m]), np.nanmax(r.isadev[mc]) if mc.any() else np.nan))
            for h0, roc in CHART_ROC.items():
                k = m & (np.abs(r.palt - h0) <= 1000)
                if k.sum() >= 3:
                    # first-order weight scaling to the chart's MTOW: same thrust and speed, induced drag x (W2/W1)^2 with k = K_IND (ESTIMATE)
                    w1 = med(r.wkg[k]) * G; w2 = MTOW_KG * G; v = med(r.tas[k]) / KT; qq = med(r.q_tas[k]); cl1 = w1 / (qq * S_M2)
                    exc = w1 * med(roce[k]) / 60 * 0.3048 / v; di = K_IND * cl1 ** 2 * qq * S_M2
                    roc2 = v * (exc - di * ((w2 / w1) ** 2 - 1)) / w2 / 0.3048 * 60
                    chart.append([r.name.replace('ftrec_', '').replace('.json', ''), 'FL%d' % (h0 // 100), '%d' % roc, '%.0f' % med(r.vs[k]), '%.0f' % med(roce[k]),
                                  '%.0f' % roc2, '%.0f' % med(r.wkg[k]), '%+.0f' % med(r.isadev[k]), '%.0f / M%.3f' % (med(r.ias[k]), med(r.col('mach_x1000')[k]) / 1000),
                                  detent(med(tla[k])), '%.1f' % med(r.n1[k])])
        # initial climb (best climb): max VS with its pitch
        k = r.air & (r.vs > 0) & (r.hagl > 400) & (r.palt < 12000) & (r.n1 >= 90)
        if k.sum():
            j = np.where(k)[0][np.nanargmax(r.vs[k])]
            print('- %s: highest climb rate below 12,000 ft (N1 >= 90 %%) %.0f fpm at %.0f ft, IAS %.0f, pitch %.1f deg, flaps %d, %.0f kg, OAT %.0f C (ISA%+.0f), lever %s.'
                  % (r.name, r.vs[j], r.palt[j], r.ias[j], r.pitch[j], FLAP_DEG[r.flaps[j]], r.wkg[j], r.oat[j], r.isadev[j], detent(tla[j])))
    print()
    if rows:
        table(['rec', 'palt band ft', 'n', 'flap', 'IAS', 'Mach', 'wt kg', 'OAT C', 'ISA dev', 'lever (TLA deg)', 'N1 / FADEC target %', 'VS fpm', 'ROCe fpm', 'pitch'], rows)
    if chart:
        print('### Against the time-to-climb chart (+-1,000 ft of each chart altitude)\n')
        table(['rec', 'alt', 'chart fpm (MTOW, ISA+10)', 'VS fpm', 'ROCe fpm', 'ROCe scaled to %.0f kg (est.)' % MTOW_KG, 'wt kg', 'ISA dev', 'IAS / Mach', 'lever', 'N1'], chart)
        print('Scaled column = first-order estimate only: recorded excess thrust, induced drag raised by (W2/W1)^2 with k %.3f (v0.25b polar), same '
              'speed and thrust, NO temperature correction; chart MTOW taken as %.0f kg (Told.ts MTOW_REF_KG).  Only rows with lever = MCL are at the '
              'climb rating (FADEC rating schedule since v0.85c, 2026-10-19; before it the detents gave the sim throttle law).\n' % (K_IND, MTOW_KG))
    else:
        print('**No climb samples within 1,000 ft of FL225 / FL275 / FL325.**\n')
    if heavy:
        hv = max(heavy, key=lambda x: x[1]); ht = max(hot, key=lambda x: x[1])
        hvm = max((x for x in heavy if np.isfinite(x[2])), key=lambda x: x[2], default=None)
        htm = max((x for x in hot if np.isfinite(x[2])), key=lambda x: x[2], default=None)
        print('- Heaviest climb sample (any lever): %.0f kg (%s) -> %s.' % (hv[1], hv[0], 'HEAVY (> %.0f kg) climb present' % HEAVY_KG if hv[1] > HEAVY_KG else 'no heavy (> %.0f kg) climb' % HEAVY_KG))
        print('- Warmest climb sample (any lever): ISA%+.0f (%s).' % (ht[1], ht[0]))
        print('- At the MAX CLIMB detent: %s; %s.' % (('heaviest %.0f kg (%s)' % (hvm[2], hvm[0])) if hvm else 'no MCL climb',
              ('warmest ISA%+.0f (%s)' % (htm[2], htm[0])) if htm else '-'))
        ok = hvm is not None and hvm[2] > HEAVY_KG and htm is not None and htm[2] >= 9.5
        print('- **Heavy ISA+10 climb at the climb rating: %s.**  One-engine climb: %s\n' % ('present' if ok else 'NOT in these recordings', oei_text(recs)))


def detent(tla):
    if not np.isfinite(tla):
        return '-'
    k = 'MCL' if abs(tla - 52) <= 1.5 else 'T/O' if tla >= 68.5 else 'MCR' if abs(tla - 44) <= 1.5 else 'between'
    return '%s (%.0f)' % (k, tla)


def oei_text(recs):
    out = []
    for r in recs:
        m = r.air & (np.abs(r.col('n1a') - r.col('n1b')) > 15)
        for a, b in runs(m, r.t, gap=2.0):
            if r.t[b] - r.t[a] >= 20:
                out.append('%s t %.0f-%.0f' % (r.name, r.t[a], r.t[b]))
    return ('segments with N1 split > 15 %% for >= 20 s: ' + ', '.join(out)) if out else 'none (no N1 split > 15 % lasting 20 s).'


# ------------------------------------------------------------------------------------------------ 5. stall / shaker
def stall(recs):
    print('## 5. Stall protection (shaker / pusher) and low-speed points\n')
    print('sps bits: 1 shaker L, 2 shaker R, 4 pusher, 8 pusher armed.  Flight-test speeds (16,000 ft, flight idle) scaled to the recorded '
          'weight as V x sqrt(W / %.0f kg) (article weight ~11,200 kg for flaps 32; the clean point is taken at the same weight - approximate).  '
          '1-g equivalent = IAS / sqrt(nz).  Model thresholds (SpsLogic.ts): shaker AoA 10.3 / 10.2 / 10.0 / 9.8, pusher 12.0 / 11.8 / 11.6 / 11.2 deg '
          'for flaps 0 / 12 / 20 / 32.\n' % FT_STALL_KG)
    rows = []
    for r in recs:
        if not r.has('sps'):
            print('- %s: no sps column (recorder before v0.29) - shaker / pusher not recorded.' % r.name); continue
        sp = np.nan_to_num(r.col('sps', 0)).astype(int)
        for a, b in runs(r.air & ((sp & 7) > 0), r.t, gap=3.0):
            w = np.arange(a, b + 1); fl = FLAP_DEG[r.flaps[a]]; fd = r.flapdeg[a]
            ps = np.where((sp[w] & 4) > 0)[0]
            ip = a + ps[0] if len(ps) else None
            ft = FT_STALL.get(fl); sc = math.sqrt(r.wkg[a] / FT_STALL_KG)
            pre = (r.t >= r.t[a] - 5) & (r.t < r.t[a]); decel = (r.ias[a] - r.ias[pre][0]) / max(0.5, r.t[a] - r.t[pre][0]) if pre.any() else np.nan
            rows.append([r.name.replace('ftrec_', '').replace('.json', ''), '%.0f' % r.t[a], '%d (%.0f deg)%s' % (fl, fd, ' gear dn' if r.gear[a] else ''), '%.0f' % r.palt[a],
                         '%.0f' % r.wkg[a], fmt(decel, '%+.1f'), '%.1f / %.1f' % (r.ias[a], r.ias[a] / math.sqrt(max(0.3, r.nz[a]))), '%.1f' % r.aoa[a], '%.2f' % r.nz[a],
                         ('%.1f / %.1f' % (r.ias[ip], r.aoa[ip])) if ip is not None else 'no push', '%.1f' % np.nanmin(r.ias[w]), '%.1f' % np.nanmax(r.aoa[w]),
                         ('%.0f / %.0f' % (ft['shaker'] * sc, ft['pusher'] * sc)) if ft else '- (no flight-test point)', '%.0f' % (r.t[b] - r.t[a]),
                         apmode(r.ap[max(0, a - 2)])])
    if rows:
        table(['rec', 't s', 'flaps', 'palt', 'wt kg', 'dIAS/dt kt/s (5 s before)', 'shaker IAS / 1-g', 'AoA at shaker', 'nz', 'pusher IAS / AoA',
               'min IAS', 'max AoA', 'flight test shaker / pusher scaled kt', 'dur s', 'AP before'], rows)
    else:
        print('**No shaker or pusher event in these recordings.**\n')
    # low-speed points per configuration
    print('### Lowest airborne speed per flap setting (>= 200 ft above the field)\n')
    lrows = []
    for r in recs:
        for f in range(4):
            m = r.air & (r.flaps == f) & (r.hagl >= 200)
            if not m.any():
                continue
            j = np.where(m)[0][np.nanargmin(r.ias[m])]
            vs_ = vsr_kt(r.wkg[j], FLAP_DEG[f])
            lrows.append([r.name.replace('ftrec_', '').replace('.json', ''), '%d' % FLAP_DEG[f] + (' gear dn' if r.gear[j] else ''), '%.0f' % r.t[j], '%.1f' % r.ias[j],
                          '%.0f' % r.wkg[j], '%.2f' % (r.ias[j] / vs_), '%.1f' % r.aoa[j], fmt(r.col('vsw')[j], '%.0f'), '%d' % int(np.nan_to_num(r.col('sps', 0)[j]))])
    table(['rec', 'flaps', 't s', 'min IAS kt', 'wt kg', 'IAS / VSR(Told)', 'AoA deg', 'PFD shaker speed vsw kt', 'sps'], lrows)
    # PFD low-speed band on the approaches vs the flight-test shaker speed scaled
    arow = []
    for r in recs:
        if not r.has('vsw'):
            continue
        for sg in approach_segments(r):
            st = stabilized(r, sg['s'], sg['e'])
            if st.sum() < 6:
                continue
            wkg = med(r.wkg[st]); vw = r.col('vsw')[st]
            arow.append([r.name.replace('ftrec_', '').replace('.json', ''), '%.0f' % r.t[sg['s']], '%.0f' % wkg, '%.0f' % med(r.ias[st]), '%.1f' % med(vw),
                         '%.1f' % (FT_STALL[32]['shaker'] * math.sqrt(wkg / FT_STALL_KG)), '%.1f' % vref_kt(wkg), '%.2f' % (vref_kt(wkg) / med(vw))])
    if arow:
        print('### PFD shaker speed (vsw, from the AoA) on the stabilized approaches\n')
        table(['rec', 't s', 'wt kg', 'IAS', 'vsw kt', 'flight-test shaker 82 kt scaled', 'Vref', 'Vref / vsw (FT: 1.23 x 80.5/82 = 1.21)'], arow)


# ------------------------------------------------------------------------------------------------ 6. drag coverage (Mach drag, flap drag)
def drag(recs):
    print('## 6. Drag coverage: Mach drag table and flap drag\n')
    print('Energy method on the sim\'s own thrust (TURB ENG JET THRUST, both engines): D = T cos(AoA) - W sin(FPA) - m dTAS/dt, '
          'CD = D / (q S), q from TAS and density (palt, OAT).  Clean polar CD = CD0 + k CL^2 fitted on clean, M < 0.45, wings-level samples; '
          'dCD = the remainder (compressibility for clean, flap / gear increment otherwise).  Only as good as the recorded thrust.\n')
    data = []
    for r in recs:
        if not r.has('thra_lb'):
            continue
        T = r.thr * 4.44822; m_ = r.wkg; a = np.radians(r.aoa); gm = np.radians(r.gam)
        D = T * np.cos(a) - m_ * G * np.sin(gm) - m_ * r.dtas / KT
        CD = D / np.maximum(r.q_tas, 1) / S_M2
        ok = r.air & (np.abs(r.bank) <= 5) & np.isfinite(CD) & (r.hagl > 300) & (np.abs(r.nz - 1) <= 0.1) & (r.col('spoil', 0) < 1)
        data.append((r, CD, ok))
    if not data:
        print('No thrust columns.\n'); return
    cl = np.concatenate([r.cl[ok & (r.flaps == 0) & (r.gear < 0.5) & (r.col('mach_x1000') < 450)] for r, CD, ok in data])
    cd = np.concatenate([CD[ok & (r.flaps == 0) & (r.gear < 0.5) & (r.col('mach_x1000') < 450)] for r, CD, ok in data])
    if len(cl) < 20:
        print('Too few clean low-Mach samples for a polar.\n'); return
    (cd0, k), s, _ = ols([cl ** 2], cd)
    narrow = np.ptp(np.percentile(cl, [5, 95])) < 0.4
    print('Clean polar (M < 0.45, n %d, CL %.2f-%.2f): CD0 %.4f, k %.4f (resid %.4f).  v0.25b intended CD0 0.028, k 0.036 (induced_drag_scalar 2.5).%s\n'
          % (len(cl), pct(cl, 5), pct(cl, 95), cd0, k, s, '  **The CL range is narrow: k is poorly determined, so every increment below is also shown with k = %.3f.**' % K_IND if narrow else ''))
    rows = []
    for lo in np.arange(0.20, 0.80, 0.05):
        x = []; y = []; lev = []; n1 = []; alts = []
        for r, CD, ok in data:
            mm = ok & (r.flaps == 0) & (r.gear < 0.5) & (r.col('mach_x1000') >= lo * 1000) & (r.col('mach_x1000') < (lo + 0.05) * 1000)
            x.append(r.cl[mm]); y.append(CD[mm]); lev.append(mm & (np.abs(r.vs) < 150)); n1.append(r.n1[mm]); alts.append(r.palt[mm])
        y = np.concatenate(y); x = np.concatenate(x)
        if len(y) < 5:
            continue
        nlev = sum(int(l.sum()) for l in lev); al = np.concatenate(alts)
        rows.append(['%.2f-%.2f' % (lo, lo + 0.05), '%d (%d level)' % (len(y), nlev), '%.2f' % med(x), '%.4f' % med(y), '%+.4f' % med(y - cd0 - k * x ** 2),
                     '%+.4f' % med(y - cd0 - K_IND * x ** 2 + (K_IND - k) * med(cl) ** 2), '%.0f-%.0f' % (pct(al, 5), pct(al, 95)), '%.0f' % med(np.concatenate(n1))])
    print('### Clean drag by Mach\n')
    table(['Mach', 'n (|VS|<150)', 'CL', 'CD', 'dCD vs fitted polar', 'dCD with k %.3f (same CD at the polar\'s CL)' % K_IND, 'palt ft', 'N1 %'], rows)
    mx = max((np.nanmax(r.col('mach_x1000')[r.air]) for r, _, _ in data)) / 1000
    print('Highest Mach recorded: %.3f.  The two dCD columns bracket the compressibility increment: in these recordings high Mach comes with low CL, '
          'so the induced-drag factor (fitted vs the intended %.3f) moves dCD by about as much as the Mach effect itself.  Flight-test Mach points: '
          'FL350 ISA+10 N1 97.6 %% -> M0.69; FL200 N1 92.4 %% -> M0.66 (405 KTAS); FL350 M0.70 slight Mach buffet; idle descent FL350 -> FL200 at '
          'M0.61 average 4,000 fpm, max > 5,000.\n' % (mx, K_IND))
    crow = []
    for r, CD, ok in data:
        for h0 in (20000, 35000):
            mm0 = r.air & (np.abs(r.palt - h0) <= 300) & (np.abs(r.vs) < 150) & (r.flaps == 0) & (np.abs(np.nan_to_num(r.dtas, nan=9)) < 0.3)
            M = r.col('mach_x1000') / 1000
            for mlo in np.arange(0.50, 0.74, 0.02):
                mm = mm0 & (M >= mlo) & (M < mlo + 0.02)
                if mm.sum() >= 5:
                    crow.append([r.name.replace('ftrec_', '').replace('.json', ''), 'FL%d' % (h0 // 100), '%.2f-%.2f' % (mlo, mlo + 0.02), '%d' % mm.sum(), '%.1f' % med(r.n1[mm]),
                                 '%.3f' % med(M[mm]), '%.0f' % med(r.tas[mm]), '%+.0f' % med(r.isadev[mm]), '%.0f' % med(r.wkg[mm])])
    print('### Steady level clean points at FL200 / FL350 (the flight-test cruise altitudes)\n')
    if crow:
        table(['rec', 'alt', 'Mach bin', 'n', 'N1 %', 'Mach', 'TAS', 'ISA dev', 'wt kg'], crow)
    else:
        print('None.\n')
    frows = []
    for f in range(4):
        for gr in (0, 1):
            x = []; y = []; iv = []; lv = []
            for r, CD, ok in data:
                mm = ok & (r.flaps == f) & (r.gear == gr) & (r.flapdeg >= FLAP_DEG[f] - 1) & (r.flapdeg <= FLAP_DEG[f] + 1) & (r.col('mach_x1000') < 450)
                x.append(r.cl[mm]); y.append(CD[mm]); iv.append(r.ias[mm]); lv.append(r.n1[mm])
            y = np.concatenate(y)
            if len(y) < 5:
                continue
            x = np.concatenate(x)
            frows.append(['%d' % FLAP_DEG[f], 'down' if gr else 'up', '%d' % len(y), '%.2f [%.2f-%.2f]' % (med(x), pct(x, 10), pct(x, 90)),
                          '%.3f [%.3f-%.3f]' % (med(y), pct(y, 10), pct(y, 90)), '%.1f' % (med(x) / med(y)),
                          '%+.3f' % med(y - cd0 - k * x ** 2), '%+.3f' % med(y - cd0 - K_IND * x ** 2),
                          '%.0f-%.0f' % (pct(np.concatenate(iv), 10), pct(np.concatenate(iv), 90)), '%.0f' % med(np.concatenate(lv))])
    print('### Drag by flap / gear configuration (M < 0.45, energy method)\n')
    table(['flap deg', 'gear', 'n', 'CL', 'CD', 'L/D', 'dCD over fitted polar', 'dCD over CD0 + %.3f CL^2' % K_IND, 'IAS kt', 'N1 %'], frows)
    print('Total CD and L/D are measured directly; the increments depend on the clean polar extrapolated to the flap CL (the two columns bracket it).  '
          'Reference: DevMode export perf_v026a flaps 32 + gear CD 0.178 at CL ~1.7 (L/D 9.6).\n')


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('rec', nargs='+'); ap.add_argument('--only', default='approach,balloon,roll,climb,stall,drag'); ap.add_argument('--csv')
    a = ap.parse_args()
    recs = []
    for p in a.rec:
        try:
            recs.append(Rec(p))
        except Exception as e:      # keep going on a bad file
            print('**%s: not loaded (%s)**\n' % (p, e))
    if not recs:
        sys.exit(1)
    print('# DO328JET flight-model sign-off - recordings\n')
    table(['file', 'rows', 'duration', 'airborne', 'weight kg', 'max palt', 'missing columns'],
          [[r.name, r.n, '%.0f min' % ((r.t[-1] - r.t[0]) / 60), '%.0f min' % (r.air.sum() * np.median(np.diff(r.t)) / 60),
            '%.0f-%.0f' % (np.nanmin(r.wkg[r.air]) if r.air.any() else np.nan, np.nanmax(r.wkg[r.air]) if r.air.any() else np.nan), '%.0f' % np.nanmax(r.palt),
            ', '.join(r.missing) or '-'] for r in recs])
    sec = set(a.only.split(','))
    if 'approach' in sec: approach(recs)
    if 'balloon' in sec: balloon(recs)
    if 'roll' in sec: roll(recs)
    if 'climb' in sec: climb(recs)
    if 'stall' in sec: stall(recs)
    if 'drag' in sec: drag(recs)
    if a.csv:
        os.makedirs(a.csv, exist_ok=True)
        import csv
        for k, v in CSV.items():
            with open(os.path.join(a.csv, k + '.csv'), 'w', newline='') as fh:
                csv.writer(fh).writerows(v)
        print('CSV written to %s: %s' % (a.csv, ', '.join(k + '.csv' for k in CSV)))


if __name__ == '__main__':
    import warnings
    warnings.filterwarnings('ignore', category=RuntimeWarning)
    np.seterr(all='ignore')
    main()
