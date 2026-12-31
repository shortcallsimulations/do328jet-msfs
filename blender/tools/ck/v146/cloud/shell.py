# hood-lip end shell for gsend_v6: y_s(x, z) = smooth max(face plane, moulding aft face + OFF)   (x = |BL|)
import sys, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142', '/home/claude/do328/sq148']
from dumpedit import Dump
from rays import axis_hits
from scipy.interpolate import RegularGridInterpolator
OFF, KS = 0.003, 0.006
def y_face(z): return 3.4061 - 0.301 * (z - 2.851)
Y_FACE = lambda x, z: y_face(z)
def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1); return a * h + b * (1 - h) + k * h * (1 - h)
class Shell:
    def __init__(s, dump):
        D = Dump(dump); T, mi = D.tris('CKPT_WinMould'); c = T.mean(1)
        m = (c[:, 0] > 0.57) & (c[:, 0] < 0.80) & (c[:, 1] > 3.26) & (c[:, 1] < 3.56) & (c[:, 2] > 2.76) & (c[:, 2] < 2.95); Tm = T[m]
        s.xs = np.arange(0.58, 0.781, 0.002); s.zs = np.arange(2.79, 2.921, 0.002)
        X, Z = np.meshgrid(s.xs, s.zs, indexing='ij'); H = axis_hits(Tm, np.c_[X.ravel(), Z.ravel()], 1)
        Y = np.array([h[h < 3.52].max() if (h < 3.52).any() else np.nan for h in H]).reshape(X.shape)
        # fill nans (above the crest) with the value below (column-wise forward fill in z) so the field is defined
        for i in range(Y.shape[0]):
            last = np.nan
            for j in range(Y.shape[1]):
                if np.isnan(Y[i, j]): Y[i, j] = last
                else: last = Y[i, j]
        Y = np.where(np.isnan(Y), 3.30, Y)
        import os
        if os.environ.get('SHELL_SMOOTH'):                                      # smooth upper envelope: never inside the lining, no small bumps
            from scipy import ndimage as nd
            Y = np.maximum(nd.gaussian_filter(nd.maximum_filter(Y, size=5), 2.0), Y)
        s.Ym = Y
        s.ym = RegularGridInterpolator((s.xs, s.zs), Y, bounds_error=False, fill_value=None)
        Ts, _ = D.tris('CKPT_GSEnd5_Slab_L'); s.Tslab = Ts; s.D = D
    def y(s, x, z):
        x = np.asarray(x, float); z = np.asarray(z, float)
        return smax(Y_FACE(x, z), s.ym(np.stack([x, z], -1)) + OFF, KS)
    def hit(s, C, r, sg):
        """ray C + t r (world) -> point on the shell (side sg)"""
        lo, hi = (3.30 - C[1]) / r[1], (3.50 - C[1]) / r[1]; lo, hi = min(lo, hi), max(lo, hi)
        f = lambda t: (C + t * r)[1] - s.y(abs((C + t * r)[0]), (C + t * r)[2])
        a, b = lo, hi; fa = f(a)
        for _ in range(60):
            mdl = 0.5 * (a + b); fm = f(mdl)
            if np.sign(fm) == np.sign(fa): a, fa = mdl, fm
            else: b = mdl
        return C + 0.5 * (a + b) * r
