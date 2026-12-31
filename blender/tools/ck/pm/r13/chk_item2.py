import json, numpy as np, sys
exec(open('rtcheck.py').read()); exec(open('glasstop_res.py').read())
names = ['CKPT_WFWindshield_L', 'CKPT_WFWindshield_R', 'CKPT_WFWindshieldSeal_L', 'CKPT_WFWindshieldSeal_R', 'CKPT_CentrePost', 'CKPT_Liner', 'OH_Console', 'GLASS_Cockpit', 'CKPT_StbyCompass']
OV = json.load(open('item2_out.json'))
res = {}
for tag, over in (('before', None), ('after', OV)):
    T, O = tris(names, over)
    out = []
    for xs, v in list(R.items())[::2]+list(RR.items())[::2]:
        x = int(xs); yp = v[0]
        # restrict triangles to those near this column's ray fan (prefilter by projected x)
        o, d0 = CAM.ray(x, 300); o, d1 = CAM.ray(x, 900)
        nrm = np.cross(d0, d1); nrm /= np.linalg.norm(nrm)
        s = (T-o)@nrm; keep = (s.min(1) < 0.01) & (s.max(1) > -0.01)
        Tk, Ok = T[keep], O[keep]
        ys = None
        for y in range(150, 1000, 4):
            k, P = cast(Tk, Ok, x, y)
            if k is not None and names[k] == 'GLASS_Cockpit': ys = y; break
        out.append((x, yp, ys))
    res[tag] = out
    print(tag, ' '.join('%d:%+d' % (x, (ys-yp) if ys else 999) for x, yp, ys in out), flush=True)
json.dump(res, open('chk_item2.json', 'w'))
