# which glTF nodes does a ray hit (Blender axes in, nearest first): python3 rayhit.py <gltf> cx cy cz dx dy dz
import sys, numpy as np
sys.path.insert(0, '/home/claude/do328/msfs/lod')
from gltf_io import Gltf
G = Gltf(sys.argv[1]); C = np.array(list(map(float, sys.argv[2:5]))); d = np.array(list(map(float, sys.argv[5:8]))); d /= np.linalg.norm(d)
def tob(P): return np.stack([P[..., 0], 9.887 - P[..., 2], P[..., 1] + 2.5], -1)
hits = []
for ni, pi, mi, Pw, Nw, I, uv, P, N in G.prims():
    T = tob(Pw[I]); e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]
    p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = C - T[:, 0]; u = (s * p).sum(1) * inv
    q = np.cross(s, e1); v = (q @ d) * inv; t = (q * e2).sum(1) * inv
    m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
    for tt in t[m]: hits.append((float(tt), G.j['nodes'][ni].get('name'), G.j['materials'][mi]['name'] if mi >= 0 else ''))
for h in sorted(hits)[:6]: print(round(h[0], 3), h[1], h[2])
