# On-the-skin preview of FUSELAGE normal maps (no GPU): resample a region of the outer skin in (STA, arc) space through the 8K raster
# (texel world positions + exact triangle Jacobians), bilinear normal lookups at the sub-pixel UV, tangent-space tilt mapped to the skin
# directions, simple sky + sun shading.  Used for the rivet / panel-line before-after sheets.
import sys, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
sys.path.insert(0, '/home/claude/do328/skin/sv')
import fsurf2 as F
N = 8192
class SkinView:
    def __init__(self, pre):
        self.CL = np.load(pre + '_class.npy', mmap_mode='r').reshape(-1)
        self.POS = np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3)
        self.TID = np.memmap(pre + '_tid.i32', np.int32, 'r').reshape(-1)
        self.TT = np.fromfile(pre + '_tris.f32', np.float32).reshape(-1, 3, 8)
        self.idx = np.nonzero(self.CL == 1)[0]
        X = np.asarray(self.POS[self.idx], np.float64)
        self.s = X[:, 1] * 1000; self.side = np.where(X[:, 0] >= 0, 1, -1)
        zc = np.interp(X[:, 1], F.Y, F.ZC); ax = np.abs(X[:, 0]); dz = X[:, 2] - zc
        self.a = np.degrees(np.arctan2(ax, dz)); self.R = np.hypot(ax, dz) * 1000; self.arc = np.radians(self.a) * self.R
    def grid(self, sd, s0, s1, arc0, arc1, mm):
        m = (self.side == sd) & (self.s > s0 - 20) & (self.s < s1 + 20) & (self.arc > arc0 - 20) & (self.arc < arc1 + 20)
        ii = np.nonzero(m)[0]; T = cKDTree(np.stack([self.s[ii], self.arc[ii]], 1))
        S, A = np.meshgrid(np.arange(s0, s1, mm), np.arange(arc0, arc1, mm))
        d, j = T.query(np.stack([S.ravel(), A.ravel()], 1)); g = self.idx[ii[j]]
        tri = np.asarray(self.TID[g]); t = self.TT[tri]
        uv = t[:, :, :2].astype(np.float64) * N - 0.5; Pw = t[:, :, 2:5].astype(np.float64) * 1000
        Mx = np.linalg.pinv(np.concatenate([uv, np.ones((len(t), 3, 1))], 2)) @ Pw     # [x y 1] -> world mm
        px = np.stack([g % N, g // N], 1).astype(np.float64)
        def sa(P):
            zc = np.interp(P[:, 1] / 1000, F.Y, F.ZC) * 1000; ax = np.abs(P[:, 0]); dz = P[:, 2] - zc
            return np.stack([P[:, 1], np.arctan2(ax, dz) * np.hypot(ax, dz)], 1)
        tgt = np.stack([S.ravel(), A.ravel()], 1)
        for _ in range(3):
            w = lambda p: np.einsum('ni,nij->nj', np.concatenate([p, np.ones((len(p), 1))], 1), Mx)
            f0 = sa(w(px)); fx = sa(w(px + [0.5, 0])); fy = sa(w(px + [0, 0.5]))
            Jm = np.stack([(fx - f0) / 0.5, (fy - f0) / 0.5], 2)
            px = px + np.clip(np.linalg.solve(Jm + np.eye(2) * 1e-9, (tgt - f0)[:, :, None])[:, :, 0], -2, 2)
        # tangent directions in the display frame (STA, arc) of the UV x / y axes
        f0 = sa(w(px)); fx = sa(w(px + [1, 0])) - f0; fy = sa(w(px + [0, 1])) - f0
        self.cur = dict(shape=S.shape, px=px, ex=fx / np.linalg.norm(fx, axis=1, keepdims=True), ey=fy / np.linalg.norm(fy, axis=1, keepdims=True), ok=d < 4)
        return self.cur
    def shade(self, NM, sun=(-0.55, -0.55, 0.62), view_tilt=0.0):
        c = self.cur; px = c['px']; H, W = NM.shape[:2]
        x0 = np.clip(np.floor(px[:, 0]).astype(int), 0, W - 2); y0 = np.clip(np.floor(px[:, 1]).astype(int), 0, H - 2)
        fx = np.clip(px[:, 0] - x0, 0, 1)[:, None]; fy = np.clip(px[:, 1] - y0, 0, 1)[:, None]
        def g(yy, xx): return NM[yy, xx].astype(np.float64) / 127.5 - 1
        n = (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        # tilt: +x tangent tilts the normal along ex, +y along ey (UV image y down)
        tvec = n[:, :1] * c['ex'] + n[:, 1:2] * c['ey']
        nd = np.concatenate([tvec, n[:, 2:3]], 1); nd /= np.linalg.norm(nd, axis=1, keepdims=True)
        L = np.array(sun, float); L /= np.linalg.norm(L); Hh = L + np.array([0.15, -0.25, 1.0]); Hh /= np.linalg.norm(Hh)
        sky = 0.5 + 0.5 * (nd @ np.array([0, -0.7, 0.7]))           # display: x = aft (STA), y = down the side (arc), z = out
        col = 0.75 * (0.55 * sky + 0.75 * np.clip(nd @ L, 0, 1)) + 0.18 * np.clip(nd @ Hh, 0, 1) ** 60
        col[~c['ok']] = 0.3
        g8 = (np.clip(col * 0.95, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).reshape(c['shape'])
        return np.stack([g8, g8, g8], -1)
