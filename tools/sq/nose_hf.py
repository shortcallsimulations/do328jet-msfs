# height field (max z of outer skin) on an (x, y) grid from fuselage + radome outer triangles
import numpy as np, sys
sys.path.insert(0, '/home/claude/do328/nose'); from sec import load, outer_mask
def heightfield(xs, ys, objs=('FUS_Fuselage', 'FUS_Radome'), zmin=1.9):
    Z = np.full((len(ys), len(xs)), np.nan); dx = xs[1] - xs[0]; dy = ys[1] - ys[0]
    for nm in objs:
        D = load(nm); co = D['co']; om = outer_mask(D, 1.95); T = D['tris']
        T = T[om[T].all(1)]; P = co[T]
        keep = (P[:, :, 0].max(1) >= xs[0]) & (P[:, :, 0].min(1) <= xs[-1]) & (P[:, :, 1].max(1) >= ys[0]) & (P[:, :, 1].min(1) <= ys[-1]) & (P[:, :, 2].min(1) > zmin)
        P = P[keep]
        # facing up only
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); up = np.abs(n[:, 2]) > 1e-12; P = P[up]
        for t in P:
            x0, x1 = t[:, 0].min(), t[:, 0].max(); y0, y1 = t[:, 1].min(), t[:, 1].max()
            i0 = max(int(np.ceil((x0 - xs[0]) / dx)), 0); i1 = min(int(np.floor((x1 - xs[0]) / dx)), len(xs) - 1)
            j0 = max(int(np.ceil((y0 - ys[0]) / dy)), 0); j1 = min(int(np.floor((y1 - ys[0]) / dy)), len(ys) - 1)
            if i1 < i0 or j1 < j0: continue
            X, Y = np.meshgrid(xs[i0:i1 + 1], ys[j0:j1 + 1])
            a, b, c = t[0], t[1], t[2]
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-14: continue
            l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d
            l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d
            l3 = 1 - l1 - l2; m = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
            z = l1 * a[2] + l2 * b[2] + l3 * c[2]
            sub = Z[j0:j1 + 1, i0:i1 + 1]
            upd = m & ~(sub >= z)
            sub[upd] = z[upd]
    return Z
if __name__ == '__main__':
    xs = np.round(np.arange(-0.50, 0.5001, 0.002), 4); ys = np.round(np.arange(1.70, 2.9001, 0.002), 4)
    Z = heightfield(xs, ys); np.savez('hf.npz', xs=xs, ys=ys, Z=Z); print('nan frac', np.isnan(Z).mean())
