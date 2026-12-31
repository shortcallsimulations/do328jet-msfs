# DO328JET v1.28 A-post widening field (cloud fld.py, coefficients baked in; numpy only - runs in Blender too).
# LH windshield-side lip of CKPT_APost (A(WL), traced in the solved wide-photo camera) moves inboard along the windshield by
# shift(WL) (photo line matched within 4 mm), fading across the post (side-window lip fixed); at the foot it turns straight inboard
# so the post meets the glareshield lip.  RH = mirror.
import numpy as np
cb = np.array([-0.4505395199430178, 2.0654346801094965]); cs = np.array([0.6864825445351865, 1.4831190593828611])
def A(wl): return np.stack([np.polyval(cb, wl), np.polyval(cs, wl), wl], -1)
T_HAT = np.array([-0.707, -0.707, 0.0])          # inboard along the windshield (horizontal, LH)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def shift(wl):
    lo = 0.030 + 0.133 * (3.12 - np.minimum(wl, 3.12))
    lo = np.minimum(lo, 0.062)                           # held below WL ~2.88 (foot)
    return np.where(wl <= 3.12, lo, 0.030 * (1 - smooth(3.12, 3.28, wl)))
def side_lip(wl):                                         # side-window lip of the post (LH), from the sections
    return np.stack([0.73 + (3.12 - wl) * 0.47, 3.68 - (3.12 - wl) * 0.69, wl], -1)
def field(p, mirror=False):
    q = p.copy()
    if mirror: q[:, 0] = -q[:, 0]
    wl = np.clip(q[:, 2], 2.78, 3.30); a = A(wl); bpt = side_lip(wl)
    n = bpt - a; n[:, 2] = 0; L = np.linalg.norm(n, axis=1); n /= L[:, None]
    u = ((q - a) * n).sum(1) / L
    w = 1 - smooth(0.15, 0.85, u)
    w *= 1 - smooth(0.06, 0.16, -((q - a) * n).sum(1))     # stop well forward / inboard of the post (6 -> 16 cm)
    w *= 1 - smooth(2.80, 2.76, q[:, 2]) * 0                # (no vertical cut-off for now)
    k = smooth(2.92, 2.89, wl)[:, None]                                   # foot: along the glass -> straight inboard (meets the lip)
    dirv = (1 - k) * T_HAT[None, :] + k * np.array([-1.0, 0.0, 0.0])[None, :]; dirv /= np.linalg.norm(dirv, axis=1)[:, None]
    d = shift(wl)[:, None] * w[:, None] * dirv
    if mirror: d[:, 0] = -d[:, 0]
    return p + d, w
