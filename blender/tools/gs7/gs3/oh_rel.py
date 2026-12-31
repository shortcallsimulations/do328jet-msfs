# Overhang at the centre from RELATIVE pixel offsets (crease / bead bottom measured from the FGP top edge in each photo).
# Camera rotation errors cancel to first order; the absolute two-view triangulation does not (the two photo cameras disagree
# by ~4-6 px vertically at the FGP, which moves a triangulated STA by ~8 cm because the baseline runs along the line of sight).
import numpy as np, json, math, itertools
from scipy.optimize import least_squares
exec(open('gs3/overhang.py').read().split("if __name__ == '__main__':")[0])
exec(open('gs3/overhang.py').read().split('# ---------------------------------------------------------------- triangulation')[1])
def E0(lean_deg=10.8, s0=3.3728, w0=2.7770, h=0.0708):
    ln = math.radians(lean_deg); return np.array([0.0, s0-h/2*math.sin(ln), w0+h/2*math.cos(ln)])
def solve(obs, e0, bl=0.0):
    # obs: {cam: (x_px, dy_cr, dy_bb)}; unknowns s_c, w_c, s_b, w_b
    def res(p):
        out = []
        for c, (x, dc, db) in obs.items():
            cam = CF if c == 'F' else CU; y0 = proj(cam, e0)[1]
            out += [proj(cam, [bl, p[0], p[1]])[1]-y0-dc, proj(cam, [bl, p[2], p[3]])[1]-y0-db]
        return np.array(out)
    r = least_squares(res, [3.36, 2.83, 3.42, 2.84]); return r.x, r.fun
obs = {'F': (1290, 458.0-483.5, 440.5-483.5), 'U': (1455, 590.0-611.3, 579.5-611.3)}
x, f = solve(obs, E0()); print('nominal  crease STA %.4f WL %.4f | bead bottom STA %.4f WL %.4f | depth %.1f cm, rise %.1f cm' % (*x, (x[2]-x[0])*100, (x[3]-x[1])*100))
print('FGP top edge', np.round(E0(), 4), ' crease above it %.1f cm, %.1f cm forward of it' % ((x[1]-E0()[2])*100, (E0()[1]-x[0])*100))
# sensitivity: +-1 px on each of the 4 measurements, lean 0..20, FGP STA +-1 cm
ds = []
for d in itertools.product((-1, 0, 1), repeat=4):
    o = {'F': (1290, obs['F'][1]+d[0], obs['F'][2]+d[1]), 'U': (1455, obs['U'][1]+d[2], obs['U'][2]+d[3])}
    xx, _ = solve(o, E0()); ds.append((xx[2]-xx[0], xx[0], xx[1], xx[2], xx[3]))
ds = np.array(ds); print('+-1 px: depth %.1f..%.1f cm, crease STA %.3f..%.3f WL %.3f..%.3f, bead STA %.3f..%.3f WL %.3f..%.3f' % (
    ds[:, 0].min()*100, ds[:, 0].max()*100, ds[:, 1].min(), ds[:, 1].max(), ds[:, 2].min(), ds[:, 2].max(), ds[:, 3].min(), ds[:, 3].max(), ds[:, 4].min(), ds[:, 4].max()))
for ln in (0, 20):
    xx, _ = solve(obs, E0(ln)); print('lean %d: depth %.1f cm crease (%.4f, %.4f) bead (%.4f, %.4f)' % (ln, (xx[2]-xx[0])*100, *xx))
for ds_ in (-0.01, 0.01):
    xx, _ = solve(obs, E0(s0=3.3728+ds_)); print('FGP STA %+.2f: depth %.1f cm crease (%.4f, %.4f) bead (%.4f, %.4f)' % (ds_, (xx[2]-xx[0])*100, *xx))
# each camera's own px scale check: front 1 px at the crease = ? mm
