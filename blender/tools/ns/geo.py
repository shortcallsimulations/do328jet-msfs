# Nose-shoulder study (2026-10-17): landmark geometry, camera model, solver.  Frame: X = BL (+ = aircraft LEFT), Y = STA, Z = WL.
import json, math, numpy as np
from scipy.optimize import least_squares
GL = json.load(open('/home/claude/do328/tools/glazing_v10.json'))
KX, KZ = GL['WS_KX'], GL['WS_KZ']
def ws_y(x, z): return 2.770 + KX*(abs(x)-0.06) + KZ*(z-2.836)
WSC = dict(zip(['IB', 'OB', 'OT', 'IT'], GL['WS_CORNERS_BLWL']))
SWC = GL['SW_CORNERS']
LM = {}
for s, sg in (('L', 1), ('R', -1)):
    for k, (x, z) in WSC.items(): LM['WS%s_%s' % (s, k)] = (sg*x, ws_y(x, z), z)
    for k, (x, y, z) in SWC.items(): LM['SW%s_%s' % (s, k)] = (sg*x, y, z)
    WINY = [6.608, 7.399, 8.188, 8.979, 9.796, 10.321, 11.218, 12.04, 12.861, 13.982, 14.729]
    xw = math.sqrt(1.2**2-(2.757-2.5)**2)
    for i, y in enumerate(WINY): LM['W%s%02d' % (s, i+1)] = (sg*xw, y, 2.757)
    LM['INLET_%s' % s] = (sg*3.556, 7.147, 2.900)
    LM['NLGHUB_%s' % s] = (sg*0.21, 3.2586, 0.7877)
    LM['MLGHUB_%s' % s] = (sg*1.89, 10.73, 0.85)
    LM['WTIP_%s' % s] = (sg*10.56, 11.14, 3.80)
    LM['HTTIP_%s' % s] = (sg*3.37, 21.80, 7.10)
def axes(yaw, pitch, roll):
    F = np.array([math.sin(yaw)*math.cos(pitch), math.cos(yaw)*math.cos(pitch), math.sin(pitch)])
    R0 = np.cross(F, [0, 0, 1.0]); R0 /= np.linalg.norm(R0); U0 = np.cross(R0, F)
    return F, math.cos(roll)*R0+math.sin(roll)*U0, -math.sin(roll)*R0+math.cos(roll)*U0
class Cam:
    def __init__(self, p, W, H): self.p = np.asarray(p, float); self.W = W; self.H = H
    def proj(self, X):
        p = self.p; X = np.atleast_2d(np.asarray(X, float)); C = p[0:3]; F, R, U = axes(*p[3:6]); f = p[6]
        d = X-C; z = d@F; xn = (d@R)/z; yn = -(d@U)/z
        k1 = p[9] if len(p) > 9 else 0.0; r2 = xn*xn+yn*yn; s = 1+k1*r2
        return np.stack([self.W/2+p[7]+f*xn*s, self.H/2+p[8]+f*yn*s], 1)
    def ray(self, u, v):
        """unit ray (ignores k1 > small; iterate inverse distortion)"""
        p = self.p; F, R, U = axes(*p[3:6]); f = p[6]; k1 = p[9] if len(p) > 9 else 0.0
        xd = (u-self.W/2-p[7])/f; yd = (v-self.H/2-p[8])/f; xn, yn = xd, yd
        for _ in range(8):
            s = 1+k1*(xn*xn+yn*yn); xn, yn = xd/s, yd/s
        d = F+xn*R-yn*U; return p[0:3].copy(), d/np.linalg.norm(d)
    def to_json(self): return dict(p=self.p.tolist(), W=self.W, H=self.H)
def solve(obs, W, H, x0, use_k1=True, pp_sigma=30.0, k1_sigma=0.05, fix_pp=False, verbose=True):
    names = list(obs); X = np.array([LM[n] if isinstance(n, str) and n in LM else obs[n][2] for n in names], float)
    UV = np.array([obs[n][0] for n in names], float); w = np.array([obs[n][1] if len(obs[n]) > 1 else 1.0 for n in names], float)
    def res(q):
        p = np.r_[q[:9], q[9] if use_k1 else 0.0]
        if fix_pp: p[7] = p[8] = 0
        c = Cam(p, W, H); e = (c.proj(X)-UV)*w[:, None]
        pri = [q[7]/pp_sigma, q[8]/pp_sigma] + ([q[9]/k1_sigma] if use_k1 else [])
        return np.r_[e.ravel(), pri]
    best = None
    for dd in x0:
        q0 = np.r_[dd, 0.0] if use_k1 else np.asarray(dd, float)
        r = least_squares(res, q0, x_scale='jac', max_nfev=20000)
        if best is None or r.cost < best.cost: best = r
    q = best.x; p = np.r_[q[:9], q[9] if use_k1 else 0.0]
    if fix_pp: p[7] = p[8] = 0
    c = Cam(p, W, H); e = c.proj(X)-UV
    if verbose:
        print('C', np.round(p[:3], 3), 'ypr', np.round(np.degrees(p[3:6]), 2), 'f %.0f pp (%.1f, %.1f) k1 %.3f' % (p[6], p[7], p[8], p[9]))
        print('rms %.2f px' % np.sqrt((e**2).sum(1).mean()))
        for n, ee in zip(names, e): print('  %-10s %6.1f %6.1f' % (n, *ee))
    return c, e
def to_rend(cam, name, scale=1.0):
    """camera dict for rend_photocam / _wc_ray (pinhole; k1 ignored -> warp afterwards)"""
    p = cam.p; F, R, U = axes(*p[3:6])
    return {'name': name, 'R': [list(R), list(-U), list(F)], 'C': list(p[0:3]), 'f': float(p[6]), 'cx': float(p[7]), 'cy': float(p[8]),
            'W': int(cam.W), 'H': int(cam.H), 'scale': scale}
def distort_map(cam):
    """for each distorted output pixel (u,v) return the pinhole pixel (up,vp) to sample from"""
    p = cam.p; f = p[6]; k1 = p[9] if len(p) > 9 else 0.0
    v, u = np.mgrid[0:cam.H, 0:cam.W].astype(float)
    xd = (u-cam.W/2-p[7])/f; yd = (v-cam.H/2-p[8])/f; xn, yn = xd.copy(), yd.copy()
    for _ in range(8):
        s = 1+k1*(xn*xn+yn*yn); xn, yn = xd/s, yd/s
    return cam.W/2+p[7]+f*xn, cam.H/2+p[8]+f*yn
def warp(img, cam):
    """img: pinhole render (H,W[,C]) -> distorted to match the photo"""
    from scipy.ndimage import map_coordinates
    up, vp = distort_map(cam); img = np.asarray(img)
    if img.ndim == 2: return map_coordinates(img, [vp, up], order=0, mode='nearest')
    return np.stack([map_coordinates(img[..., k], [vp, up], order=1, mode='nearest') for k in range(img.shape[2])], -1)
