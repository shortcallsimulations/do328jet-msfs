# Ground equipment (GPU + conditioned-air cart) geometry helpers - bmesh, background Blender.  Our own generic geometry from published
# overall dimensions only (the author's datasheets are concept reference; no logos / names / wordmarks).  2026-11-20 night.
import bmesh, math
import numpy as np
from mathutils import Matrix, Vector

class B:
    """bmesh builder with material indices; local cart frame X fwd (tow bar), Y left, Z up, origin on the ground at the body centre"""
    def __init__(self, mats): self.bm = bmesh.new(); self.mats = mats
    def _mat(self, faces, m, smooth=False):
        for f in faces: f.material_index = self.mats.index(m); f.smooth = smooth
    def box(self, x0, x1, y0, y1, z0, z1, m, bev=0.0, seg=2, smooth=False):
        r = bmesh.ops.create_cube(self.bm, size=1.0); vs = r['verts']
        for v in vs:
            v.co = Vector((x0 + (v.co.x + .5) * (x1 - x0), y0 + (v.co.y + .5) * (y1 - y0), z0 + (v.co.z + .5) * (z1 - z0)))
        fs = list({f for v in vs for f in v.link_faces}); self._mat(fs, m, smooth)
        if bev > 0:
            es = list({e for v in vs for e in v.link_edges})
            res = bmesh.ops.bevel(self.bm, geom=es + vs, offset=bev, offset_type='OFFSET', segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
            self._mat(res['faces'], m, True)
        return vs
    def cyl(self, c, axis, r, h, m, seg=16, r2=None, smooth=True):
        rot = {'z': Matrix.Identity(4), 'x': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'y': Matrix.Rotation(math.pi / 2, 4, 'X')}[axis]
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h,
                                    matrix=Matrix.Translation(c) @ rot)
        fs = list({f for v in res['verts'] for f in v.link_faces})
        for f in fs: f.material_index = self.mats.index(m); f.smooth = smooth and len(f.verts) == 4
        return res['verts']
    def ring(self, c, axis, R, r, m, seg=24, sseg=8):
        """torus (rings, tyres) about axis"""
        ax = Vector({'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[axis]); u = ax.orthogonal().normalized(); w = ax.cross(u)
        rows = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; d = u * math.cos(a) + w * math.sin(a); row = []
            for j in range(sseg):
                b = 2 * math.pi * j / sseg; row.append(self.bm.verts.new(Vector(c) + d * (R + r * math.cos(b)) + ax * (r * math.sin(b))))
            rows.append(row)
        fs = []
        for i in range(seg):
            for j in range(sseg):
                fs.append(self.bm.faces.new([rows[i][j], rows[(i + 1) % seg][j], rows[(i + 1) % seg][(j + 1) % sseg], rows[i][(j + 1) % sseg]]))
        self._mat(fs, m, True); return fs
    def prism(self, sec, x0, x1, m, smooth=False):
        """extrude a closed y-z section along X"""
        a = [self.bm.verts.new((x0, y, z)) for y, z in sec]; b = [self.bm.verts.new((x1, y, z)) for y, z in sec]; n = len(sec); fs = []
        for i in range(n):
            j = (i + 1) % n; fs.append(self.bm.faces.new([a[i], a[j], b[j], b[i]]))
        fs.append(self.bm.faces.new(a[::-1])); fs.append(self.bm.faces.new(b)); self._mat(fs, m, smooth); return fs
    def tube(self, pts, r, m, seg=12, cap=True):
        """sweep a circle along a polyline (parallel transport)"""
        P = np.asarray(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        n0 = np.cross(T[0], [0, 0, 1.0]);
        if np.linalg.norm(n0) < 1e-6: n0 = np.cross(T[0], [1.0, 0, 0])
        n0 /= np.linalg.norm(n0); N = [n0]
        for i in range(1, len(P)):
            v = N[-1] - (N[-1] @ T[i]) * T[i]; N.append(v / np.linalg.norm(v))
        rows = []
        for p, t, nn in zip(P, T, N):
            bb = np.cross(t, nn); rows.append([self.bm.verts.new(tuple(p + r * (math.cos(2 * math.pi * k / seg) * nn + math.sin(2 * math.pi * k / seg) * bb))) for k in range(seg)])
        fs = []
        for i in range(len(rows) - 1):
            for k in range(seg):
                fs.append(self.bm.faces.new([rows[i][k], rows[i][(k + 1) % seg], rows[i + 1][(k + 1) % seg], rows[i + 1][k]]))
        if cap: fs.append(self.bm.faces.new(rows[0][::-1])); fs.append(self.bm.faces.new(rows[-1]))
        self._mat(fs, m, True); return fs
    def wheel(self, c, r, w, mt, mr):
        self.ring(c, 'y', r - w * 0.42, w * 0.45, mt, seg=28, sseg=10)                    # tyre (torus, squashed by the rim)
        self.cyl(c, 'y', r * 0.58, w * 0.70, mr, seg=20)                                    # rim / hub
        self.cyl(c, 'y', r * 0.16, w * 0.86, mr, seg=10)                                    # hub cap
    def slats(self, x0, x1, y0, y1, z0, z1, n, m, along='z', t=0.012):
        """louvre slats inside a frame (horizontal)"""
        for k in range(n):
            z = z0 + (z1 - z0) * (k + 0.5) / n
            self.box(x0, x1, y0, y1, z - t, z + t, m)

def catenary(a, b, sag, n=24, ground=None):
    """points from a to b hanging by 'sag' (m) at mid-span, clamped above the ground"""
    a, b = np.asarray(a, float), np.asarray(b, float); out = []
    for i in range(n + 1):
        t = i / n; p = a + (b - a) * t; p[2] -= sag * 4 * t * (1 - t)
        if ground is not None: p[2] = max(p[2], ground)
        out.append(p)
    return out

def spline(ctrl, n=10):
    """Catmull-Rom through control points"""
    C = [np.asarray(p, float) for p in ctrl]; C = [C[0]] + C + [C[-1]]; out = []
    for i in range(1, len(C) - 2):
        p0, p1, p2, p3 = C[i - 1], C[i], C[i + 1], C[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(C[-2]); return out
