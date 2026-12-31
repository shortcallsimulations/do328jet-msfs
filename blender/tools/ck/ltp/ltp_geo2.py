# ltp r2 geometry (2026-10-22): the console-light pocket moved to where the TMJ Fig. 5 photo puts it (pst/cam_tmj_r7.json back-projection:
# housing top 3.818-3.876 @ WL 2.700-2.704, aft edge down to (3.873, 2.674), fin tip (3.7875, 2.647); dimmer plate centre (3.805, 2.722))
# = the r7c outline moved 34-42 mm forward, tip raised 9 mm.  Clear of the cup-holder opening (its forward edge 3.886).
# Needs ltp_geo.py loaded first (SCOOP = the old r7c outline, CUP, segd/seg_near/dpoly/inpoly, Face, PRM).
OLD = list(SCOOP)
def _move(p, i):
    y, z = p
    if i <= 3:  return (y - 0.034 - 0.008 * (y - 3.852) / (3.906 - 3.852), z)                 # top edge
    if i <= 7:  return (y - 0.042, z)                                                         # aft corner + aft edge
    if i <= 13:                                                                               # bottom edge: aft end -42 mm .. tip -26.5 mm, tip +9 mm
        t = (y - 3.814) / (3.910 - 3.814); return (y - 0.0265 - 0.0155 * t, z + 0.009 * (1 - t))
    return None
_N = [_move(p, i) for i, p in enumerate(OLD[:14])]
_TIP, _TF = _N[13], _N[0]
NEW = _N + [(_TIP[0] + (_TF[0] - _TIP[0]) * t, _TIP[1] + (_TF[1] - _TIP[1]) * t) for t in (0.2, 0.4, 0.6, 0.8)]
BOT2 = sorted(NEW[7:14])
def role_of2(p):
    k = seg_near(p, NEW)[1]
    return 'TOP' if k <= 2 else 'AFT' if k <= 6 else 'BOT' if k <= 12 else 'FWD'
def zbot2(y):
    y = min(max(y, BOT2[0][0]), BOT2[-1][0])
    return float(np.interp(y, [p[0] for p in BOT2], [p[1] for p in BOT2]))
def depth2(y, z, upper):
    D_, TB_, FF_, PE_ = PRM['D'], PRM['TB'], PRM['FF'], PRM['PEXP']
    if upper: return D_
    H = SC_ZT - zbot2(y); t = (SC_ZT - z) / max(H, 1e-4)
    u = min(max((t - TB_) / (1 - TB_), 0.0), 1.0); return FF_ * D_ * (1 - u) ** PE_
def zstep2(y): return SC_ZT - PRM['TB'] * (SC_ZT - zbot2(y))
def resample(poly, step):
    out = []; n = len(poly)
    for k in range(n):
        a, b = poly[k], poly[(k + 1) % n]; L = math.hypot(b[0] - a[0], b[1] - a[1]); m = max(1, int(round(L / step)))
        for j in range(m): out.append((a[0] + (b[0] - a[0]) * j / m, a[1] + (b[1] - a[1]) * j / m))
    return out
# the document-alcove opening on the panel face (swd_build_r7.alcove_outline) - its ring must not be disturbed
def _alcove_outline(floor=2.467):
    pts = [(3.495 + (3.752 - 3.495) * i / 32, floor) for i in range(32)]
    pts += [(3.752, floor + (2.6516 - floor) * i / 29) for i in range(29)]
    cy, cz, a, b = 3.661, 2.6516, 0.091, 0.0784
    pts += [(cy + a * math.cos(math.radians(180.0 * k / 36)), cz + b * math.sin(math.radians(180.0 * k / 36))) for k in range(36)]
    f0, f1 = (3.570, 2.6516), (3.495, floor)
    pts += [(f0[0] + (f1[0] - f0[0]) * i / 30, f0[1] + (f1[1] - f0[1]) * i / 30) for i in range(30)]
    return pts
ALC = _alcove_outline()
