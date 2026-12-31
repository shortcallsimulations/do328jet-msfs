# v1.46 review 4b (the author 2026-10-28, UHQ-photo overlay: "A the shape of the panel doesn't curve around at the end like it should.
# Instead it goes off into a line.  And B it looks like there's an artifact of some sort").
# A  The photo's hood lip (the band under the windshield rail, bottom trim) runs ~5 cm further outboard than ours and ends in a big
#    rounded "D": the bottom edge curves up through a nose at mid-height and back into the rail.  Ours stopped at |BL| 0.645 with a
#    1.5 cm corner radius, so only the rail line carried on.  Traced from the photo (outer edge of the trim, both ends) and back-projected
#    through the solved photo camera onto the lip surface: bottom z 2.847, nose at |BL| 0.689 / 0.695 (F/O / captain), z 2.875.
#    CKPT_GSEnd5_Face_L/R (navy lip) is rebuilt: the original face is kept inboard of |BL| 0.60 (exact cut) and continued outboard as a
#    shell = smooth max(face plane, window moulding's aft face + 3 mm) - so the lip carries straight on, then wraps round onto the
#    lining where the lining comes aft - trimmed exactly on the D outline (symmetric average of the two traces) with its top tucked
#    into the glareshield top slab.  Its underside continues GSUnder10's slope from |BL| 0.62 to the moulding, the D edge is closed
#    back to the moulding (3 mm return), so no gap shows from the seats.  The top slab / rail is unchanged (the photo has the rail
#    running on to the pillar).
# B  CKPT_Seal_Windshield_L/R (windshield rubber strip, normally hidden inside the lining) outboard of |BL| 0.60 is removed: from the
#    photo camera it showed as a dashed line under the rail.
#   gsend_v6.py <in dump> <out dump>
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142', '/home/claude/do328/sq147', '/home/claude/do328/sq148']
from dumpedit import Dump
from edits_v3 import split, area
import shell as SH
from shell import Shell
from pcut import plane_cut
XC = 0.60                                   # face cut (inboard part kept)
XU = 0.62                                   # GSUnder10 ends here; underside strip starts
XA, A_ = 0.668, 0.024                       # D: straight bottom to XA, nose at XA + A_
ZN, BT = 2.8755, 0.014                      # nose height, upper semi-axis
ZTOP = 2.886                                # top limit (inside the top slab: underside 2.883, top 2.890)
SLOPE = 0.385                               # GSUnder10 slope dz/dy
def zb(x): return 2.8487 - 0.03 * (x - XC)
BB = ZN - zb(XA)
def g_out(P):
    x = np.abs(P[:, 0]); z = P[:, 2]
    B = np.where(z < ZN, BB, BT); e = 1.0 - ((x - XA) / A_) ** 2 - ((z - ZN) / B) ** 2
    lin = (z - zb(x)) / BB
    return np.where(x <= XA, np.where(z < ZN, lin, 1.0), e)
def g_top(P): return ZTOP - P[:, 2]
def face_section(T):
    """y(z) of the original face's section at XC -> the shell's face plane (so the shell meets the cut face edge exactly)"""
    P = plane_cut(T, 0, XC).reshape(-1, 3); o = np.argsort(P[:, 2]); z, y = P[o, 2], P[o, 1]
    z, i = np.unique(np.round(z, 6), return_index=True); y = y[i]; k = np.polyfit(z[-4:], y[-4:], 1)
    def f(zz):
        zz = np.asarray(zz, float); return np.where(zz > z[-1], np.polyval(k, zz), np.interp(zz, z, y))
    return f
SKIRT = np.array([0, 0.29, -0.957]); SKIRT /= np.linalg.norm(SKIRT)
def bnd_edges(T):
    from collections import Counter
    Vr = np.round(T.reshape(-1, 3), 7); u, inv = np.unique(Vr, axis=0, return_inverse=True); F = inv.reshape(-1, 3); C = Counter()
    for f in F:
        for i in range(3): C[tuple(sorted((f[i], f[(i + 1) % 3])))] += 1
    return np.array([(u[a], u[b]) for (a, b), c in C.items() if c == 1])
def skirt(T, zline, x0, x1, L=0.0025):
    """strip hanging L below the bottom boundary edges (x0..x1) in the face's own plane: closes the ~1 mm see-through gap over GSUnder10"""
    E = bnd_edges(T); a, b = E[:, 0], E[:, 1]; mx = 0.5 * (a[:, 0] + b[:, 0]); mz = 0.5 * (a[:, 2] + b[:, 2])
    k = (mz < zline(mx) + 0.0015) & (np.abs(b[:, 0] - a[:, 0]) > np.abs(b[:, 2] - a[:, 2])) & (mx > x0) & (mx < x1); a, b = a[k], b[k]
    R = np.concatenate([np.stack([a, b, b + L * SKIRT], 1), np.stack([a, b + L * SKIRT, a + L * SKIRT], 1)])
    return orient(R, np.array([0, 1.0, 0]))
def orient(T, want):
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); f = (N * want).sum(1) < 0; T = T.copy(); T[f] = T[f][:, [0, 2, 1]]; return T
def build_L(S):
    xs = np.arange(XC, XA + A_ + 0.004, 0.002); zs = np.arange(2.842, 2.8902, 0.0015)
    X, Z = np.meshgrid(xs, zs, indexing='ij'); Y = S.y(X, Z); P = np.stack([X, Y, Z], -1)
    T = []
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            a, b, c, d = P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]; T += [(a, b, c), (a, c, d)]
    T = np.array(T); mi = np.zeros(len(T), np.int16)
    T, mi, k = split(T, mi, g_out); T, mi = T[k], mi[k]
    T, mi, k = split(T, mi, g_top); T, mi = T[k], mi[k]
    T = T[area(T) > 1e-11]; T = orient(T, np.array([0, 1.0, 0]))
    # D edge points, ordered along the outline (bottom line from XU, then the nose up to ZTOP)
    from collections import Counter
    Vr = np.round(T.reshape(-1, 3), 7); u, inv = np.unique(Vr, axis=0, return_inverse=True); F = inv.reshape(-1, 3); C = Counter()
    for f in F:
        for i in range(3): C[tuple(sorted((f[i], f[(i + 1) % 3])))] += 1
    V = u[np.unique(np.array([e for e, c in C.items() if c == 1]).ravel())]; x, z = V[:, 0], V[:, 2]
    on = (x >= XU - 1e-6) & (z < ZTOP - 1e-5)
    E = V[on]; th = np.where(E[:, 0] <= XA, -np.pi / 2 - (XA - E[:, 0]) / A_, np.arctan2((E[:, 2] - ZN) / np.where(E[:, 2] < ZN, BB, BT), (E[:, 0] - XA) / A_))
    E = E[np.argsort(th)]; th = np.sort(th)
    # close the run up to the slab: last point on the outline at ZTOP
    # return strip: from each edge point to the moulding (down GSUnder10's slope below the nose, straight forward above it)
    Q = []
    for p, t in zip(E, th):
        d = np.array([0, -1.0, -SLOPE]) if p[2] < ZN - 0.004 else np.array([0, -1.0, 0.0])
        q = p.copy()
        for _ in range(8):
            ym = float(S.ym(np.array([[q[0], q[2]]]))[0]); s_ = (p[1] - ym) / -d[1]; q = p + max(s_, 0.0) * d
        Q.append(q)
    Q = np.array(Q); R = []
    for i in range(len(E) - 1):
        R += [(E[i], E[i + 1], Q[i + 1]), (E[i], Q[i + 1], Q[i])]
    R = np.array(R); R = R[area(R) > 1e-11]
    c = R.mean(1); out = c - np.c_[np.full(len(c), XA - 0.01), c[:, 1], np.full(len(c), ZN)]; out[:, 1] = 0
    R = np.array([orient(r[None], o)[0] for r, o in zip(R, out)])
    return T, R, E, Q
if __name__ == '__main__':
    src, out = sys.argv[1:3]; D = Dump(src); import os; S = Shell(os.environ.get('SHELL_SRC', src)); rep = {}   # SHELL_SRC: take the lining shape for the shell from another dump
    fs = face_section(D.tris('CKPT_GSEnd5_Face_L')[0])
    # the face slants forward outboard (dy/dx -0.215 at the cut): the shell starts with that slope and eases it out over LB, so the
    # surface (and its shading) runs on from the cut without a crease
    LB, DY = 0.03, -0.215
    def yf(x, z):
        d = np.clip(np.asarray(x, float) - XC, 0, None); off = DY * np.where(d < LB, d - d * d / (2 * LB), LB / 2); return fs(z) + off
    SH.Y_FACE = yf
    TL, RL, E, Q = build_L(S)
    SKL = skirt(TL, zb, XC - 1e-4, XU)
    for s, sg in (('L', 1), ('R', -1)):
        n = 'CKPT_GSEnd5_Face_' + s; T, mi = D.tris(n)
        T2, m2, side = split(T, mi, lambda P: XC - np.abs(P[:, 0])); k = side & (area(T2) > 1e-11); Tk = T2[k]
        fsk = skirt(Tk if sg > 0 else Tk * np.array([-1, 1, 1]), lambda x: 2.8568 - 0.082 * (x - 0.50), 0.0, XC)
        if sg < 0: fsk[:, :, 0] *= -1; fsk = fsk[:, [0, 2, 1]]
        add = np.concatenate([TL, RL, SKL])
        if sg < 0: add = add.copy(); add[:, :, 0] *= -1; add = add[:, [0, 2, 1]]
        Tn = np.concatenate([Tk, fsk, add]); D.set(n, Tn, np.zeros(len(Tn), np.int16), ['M_CkGlare'])
        rep[n] = {'before': len(T), 'kept_inboard': int(k.sum()), 'shell': len(TL), 'return': len(RL), 'skirt': len(fsk) + len(SKL), 'after': len(Tn),
                  'bl_max': round(float(np.abs(Tn[:, :, 0]).max()), 4)}
        n = 'CKPT_Seal_Windshield_' + s; T, mi = D.tris(n); c = np.abs(T.mean(1)[:, 0]); k = c <= XC
        D.set(n, T[k], mi[k], D.mats(n)); rep[n] = {'before': len(T), 'after': int(k.sum())}
    rep['edge'] = {'n': len(E), 'from': E[0].round(4).tolist(), 'to': E[-1].round(4).tolist(), 'max_return_mm': round(float(np.linalg.norm(E - Q, axis=1).max() * 1e3), 1)}
    D.save(out); print(json.dumps(rep))
