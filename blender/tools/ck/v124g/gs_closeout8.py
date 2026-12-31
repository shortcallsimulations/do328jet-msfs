# v8: the closeout's outboard top corner (at the post, |BL| ~0.75, WL up to 2.913) rose above the lowered v8 top / lip -> a light fleck above
# the lip end.  Verts with |BL| >= 0.70 above the v8 top (2 mm clearance) come down under it.
import json, numpy as np, design8 as D
def clamp_closeout(co, side=1, gap=0.002):
    co2 = co.copy(); moved = {}
    for i, (x, s, z) in enumerate(co):
        b = side * x
        if b < 0.70: continue
        bb = min(b, D.P['lipend']); sL, zL = D.lip(bb)
        if s < D.g(bb) - 0.012 or s > sL + 0.01: continue
        zt = D.ztop(bb, min(s, sL - D.P['rn'])) - gap
        if z > zt: co2[i, 2] = zt; moved[i] = z - zt
    return co2, moved
if __name__ == '__main__':
    C = dict(np.load('/mnt/user-data/uploads/do328jet/_stage/v124f7/cand_objs.npz'))
    co = C['CKPT_GSCloseout_L__co'].astype(float); co2, mv = clamp_closeout(co)
    print('moved', len(mv), 'max %.1f mm' % (1000 * max(mv.values())) if mv else '', sorted([(i, round(1000 * d, 1)) for i, d in mv.items()], key=lambda t: -t[1])[:10])
    np.save('closeout8_L_co.npy', co2)
