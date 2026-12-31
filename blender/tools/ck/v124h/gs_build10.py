# v5 candidate: end pieces (loft + bead, both sides) with the first section snapped onto the trimmed CKPT_Glareshield's |BL| 0.47
# boundary (the exported post-v124 mesh), rail ends ray-cast to the A-post / sill bulb.
import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328/v124/gs2'); sys.path.insert(0, '/home/claude/do328/v124/gs1')
import design10 as D; from hit import HIT; from objs import Z, polys; from slice import slice_mesh
D.HIT = HIT
import os as _os
co = (np.load('/home/claude/do328/v124/gs2/gs_center_clamped_co.npy') if _os.environ.get('GS_RAW') is None else Z['CKPT_Glareshield__co'].astype(float)); PL, ML = polys('CKPT_Glareshield')   # v7: snap onto the CLAMPED centre boundary
def snap_section(b):
    segs = slice_mesh(co, PL, ML, b - 0.0002)
    out = []
    for s, z, m in D.section(b):
        q = np.array([s, z]); best = None
        for (a, c), mm in segs:
            A = a[1:]; B = c[1:]; AB = B - A; t = np.clip(np.dot(q - A, AB) / max(np.dot(AB, AB), 1e-12), 0, 1); p = A + t * AB; dd = np.linalg.norm(q - p)
            if best is None or dd < best[0]: best = (dd, p, mm)
        out.append((best[1][0], best[1][1], m, best[0], best[2]))
    return out
def build(lipend=None):
    if lipend: D.P['lipend'] = lipend
    S0 = snap_section(D.P['cut'])
    (sa, za), (sb, zb) = S0[0][:2], S0[2][:2]; sw = D.section(D.P['cut'])[1][0]
    S0[1] = (sw, za + (zb - za) * (sw - sa) / (sb - sa), S0[1][2], 0.0, 'interp')
    D.SNAP0 = S0
    objs = {}
    for side, nm in ((1, 'L'), (-1, 'R')):
        V = []; F = []; M = []
        lv, lf, ends = D.loft(side); bv, bf = D.bead(side); fv, ff = D.filler(side); kv, kf = D.backstop(side)
        for v, f in ((lv, lf), (bv, bf), (fv, ff), (kv, kf)):
            off = len(V); V += [list(map(float, p)) for p in v]
            for poly, m in f:
                poly = [int(i) + off for i in poly]
                if side < 0: poly = poly[::-1]
                F.append(poly); M.append(m)
        objs['CKPT_GSEnd3_' + nm] = dict(v=V, f=F, m=M)
    return objs, ends
if __name__ == '__main__':
    o, ends = build()
    print('snap', [(round(s, 4), round(z, 4), m, round(d * 1000, 1), mm) for s, z, m, d, mm in D.SNAP0])
    print('ends', [round(e, 4) for e in ends])
    for k, v in o.items(): print(k, len(v['v']), len(v['f']))
