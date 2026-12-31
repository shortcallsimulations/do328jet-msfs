import bpy, sys, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1:][0]
D = bpy.data
with D.libraries.load(r"D:\do328_work\v153\v153_f2.blend") as (src, dst):
    dst.meshes = [m for m in src.meshes if m.startswith('CKPT_GSEnd5_Face_L')]
R = {}
o = D.objects['CKPT_GSEnd5_Face_L']; M = o.matrix_world
old = [m for m in dst.meshes if m is not None and m != o.data and not m.name.endswith('_v153')]
R['old_meshes'] = [m.name for m in dst.meshes if m]
me0 = old[0]
Wn = [M @ v.co for v in o.data.vertices]; Tn = BVHTree.FromPolygons(Wn, [list(p.vertices) for p in o.data.polygons])
far = []
for v in me0.vertices:
    w = M @ v.co; loc, n, i, d = Tn.find_nearest(w, 0.01)
    if loc is None or d > 0.0005: far.append((round(w.x, 4), round(w.y, 4), round(w.z, 4), None if d is None else round(d * 1000, 2)))
A = np.array([[f[0], f[1], f[2]] for f in far]) if far else np.zeros((0, 3))
R['n_old'] = len(me0.vertices); R['n_far'] = len(far)
if len(A):
    R['far_x'] = [round(float(A[:, 0].min()), 4), round(float(A[:, 0].max()), 4)]; R['far_y'] = [round(float(A[:, 1].min()), 4), round(float(A[:, 1].max()), 4)]; R['far_z'] = [round(float(A[:, 2].min()), 4), round(float(A[:, 2].max()), 4)]
    h, e = np.histogram(A[:, 0], bins=10); R['far_x_hist'] = [(round(float(e[i]), 4), int(h[i])) for i in range(10)]
    R['samples'] = far[::max(1, len(far) // 25)]
json.dump(R, open(OUT, 'w'), indent=1); print('GSCHK', R.get('n_far'))
