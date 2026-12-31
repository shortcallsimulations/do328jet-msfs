# Final v1.24 glareshield-end geometry (preview == deploy): loft (first section snapped onto the existing CKPT_Glareshield boundary at
# |BL| 0.47) + bead, both sides -> gsend3.json for the Blender build script.
import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328/v124/gs1')
from gsm import load, polys, mats
from slice import slice_mesh
import design4 as D
d = load('CKPT_Glareshield', 'eval'); co = d['co']; P = polys(d); ml = [mats('CKPT_Glareshield')[i] for i in d['mi']]
def snap_section(b):
    segs = slice_mesh(co, P, ml, b - 0.0001)
    out = []
    for s, z, m in D.section(b):
        q = np.array([s, z]); best = None
        for (a, c), mm in segs:
            A = a[1:]; B = c[1:]; AB = B - A; t = np.clip(np.dot(q - A, AB) / max(np.dot(AB, AB), 1e-12), 0, 1); p = A + t * AB; dd = np.linalg.norm(q - p)
            if best is None or dd < best[0]: best = (dd, p)
        out.append((best[1][0], best[1][1], m))
    return out
D.SNAP0 = snap_section(D.P['cut'])
def build():
    objs = {}
    for side, nm in ((1, 'L'), (-1, 'R')):
        V = []; F = []; M = []
        for fn in (D.loft, D.bead):
            v, f = fn(side); off = len(V); V += [list(map(float, p)) for p in v]
            for poly, m in f:
                poly = [int(i) + off for i in poly]
                if side < 0: poly = poly[::-1]
                F.append(poly); M.append(m)
        objs['CKPT_GSEnd3_' + nm] = dict(v=V, f=F, m=M)
    return objs
if __name__ == '__main__':
    o = build(); json.dump({'params': D.P, 'objects': o}, open('/home/claude/do328/v124/gs1/gsend3.json', 'w'))
    for k, v in o.items(): print(k, len(v['v']), 'verts', len(v['f']), 'faces', {m: v['m'].count(m) for m in set(v['m'])})
