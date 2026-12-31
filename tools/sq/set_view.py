# On-the-skin preview for a 4K set (planar projection, e.g. wing lower surface seen from below): resample a world rectangle through the
# set raster (texel world positions + triangle Jacobians), bilinear normal lookups, tilt mapped to the display axes, sky + sun shading.
import numpy as np
from scipy.spatial import cKDTree
class SetView:
    def __init__(self, pre, N, sel):
        self.N = N; self.TID = np.fromfile(pre + '_tid.i32', np.int32); self.TT = np.fromfile(pre + '_tris.f32', np.float32).reshape(-1, 3, 8)
        P = np.memmap(pre + '_pos.f32', np.float32, 'r').reshape(-1, 3)
        cov = np.nonzero(self.TID >= 0)[0]; t = self.TT[self.TID[cov]]
        nz = np.cross(t[:, 1, 2:5] - t[:, 0, 2:5], t[:, 2, 2:5] - t[:, 0, 2:5]); nz /= np.maximum(np.linalg.norm(nz, axis=1, keepdims=True), 1e-12)
        X = np.asarray(P[cov], np.float64); m = sel(X, nz); self.idx = cov[m]; self.X = X[m]
    def grid(self, proj, u0, u1, v0, v1, mm):
        UVp = proj(self.X * 1000); T = cKDTree(UVp)
        U, V = np.meshgrid(np.arange(u0, u1, mm), np.arange(v0, v1, mm)); tgt = np.stack([U.ravel(), V.ravel()], 1)
        d, j = T.query(tgt); g = self.idx[j]; N = self.N
        t = self.TT[self.TID[g]]; uv = t[:, :, :2].astype(np.float64) * N - 0.5; Pw = t[:, :, 2:5].astype(np.float64) * 1000
        Mx = np.linalg.pinv(np.concatenate([uv, np.ones((len(t), 3, 1))], 2)) @ Pw
        w = lambda p: np.einsum('ni,nij->nj', np.concatenate([p, np.ones((len(p), 1))], 1), Mx)
        px = np.stack([g % N, g // N], 1).astype(np.float64)
        for _ in range(3):
            f0 = proj(w(px)); fx = proj(w(px + [0.5, 0])); fy = proj(w(px + [0, 0.5]))
            Jm = np.stack([(fx - f0) / 0.5, (fy - f0) / 0.5], 2)
            px = px + np.clip(np.linalg.solve(Jm + np.eye(2) * 1e-9, (tgt - f0)[:, :, None])[:, :, 0], -2, 2)
        f0 = proj(w(px)); fx = proj(w(px + [1, 0])) - f0; fy = proj(w(px + [0, 1])) - f0
        self.cur = dict(shape=U.shape, px=px, ex=fx / np.linalg.norm(fx, axis=1, keepdims=True), ey=fy / np.linalg.norm(fy, axis=1, keepdims=True), ok=d < 4)
    def shade(self, NM, sun=(-0.55, -0.55, 0.62)):
        c = self.cur; px = c['px']; H, W = NM.shape[:2]
        x0 = np.clip(np.floor(px[:, 0]).astype(int), 0, W - 2); y0 = np.clip(np.floor(px[:, 1]).astype(int), 0, H - 2)
        fx = np.clip(px[:, 0] - x0, 0, 1)[:, None]; fy = np.clip(px[:, 1] - y0, 0, 1)[:, None]
        g = lambda yy, xx: NM[yy, xx].astype(np.float64) / 127.5 - 1
        n = (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        tv = n[:, :1] * c['ex'] + n[:, 1:2] * c['ey']; nd = np.concatenate([tv, n[:, 2:3]], 1); nd /= np.linalg.norm(nd, axis=1, keepdims=True)
        L = np.array(sun, float); L /= np.linalg.norm(L); Hh = L + np.array([0.15, -0.25, 1.0]); Hh /= np.linalg.norm(Hh)
        sky = 0.5 + 0.5 * (nd @ np.array([0, -0.7, 0.7]))
        col = 0.75 * (0.55 * sky + 0.75 * np.clip(nd @ L, 0, 1)) + 0.18 * np.clip(nd @ Hh, 0, 1) ** 60
        col[~c['ok']] = 0.3
        g8 = (np.clip(col * 0.95, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).reshape(c['shape']); return np.stack([g8, g8, g8], -1)
