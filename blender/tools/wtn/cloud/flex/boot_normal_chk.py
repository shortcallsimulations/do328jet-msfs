import json, sys, os, numpy as np
exec(open('boot_verify.py').read().split("R = {'verts'")[0])
NRM = np.vstack([acc(p['attributes']['NORMAL']) for ni in bn for p in g['meshes'][N[ni]['mesh']]['primitives']])
out = {}
for gi in range(1, 6):
    Q = lbs(mats({'wing_flex_l': 50, 'wing_flex_r': 50, 'boot_%d' % gi: 100})); D = Q - P
    dn = np.einsum('ij,ij->i', D, NRM); dt = np.linalg.norm(D - dn[:, None] * NRM, axis=1)
    for pc in sorted(set(lab[grp == gi])):
        m = lab == pc
        # local nose: per 5 cm span slab the 3 forward-most verts
        sp = 1 if pc.startswith('F') else 0; s = P[m, sp]; nz = []
        for c in np.arange(s.min(), s.max(), 0.05):
            sl = np.nonzero(m & (np.abs(P[:, sp] - c) < 0.025))[0]
            if len(sl) > 3: nz += list(sl[np.argsort(-P[sl, 2])[:3]])
        nz = np.array(nz)
        out[pc] = {'normal_max_mm': round(float(dn[m].max()) * 1000, 1), 'normal_p90_mm': round(float(np.percentile(dn[m], 90)) * 1000, 1),
                   'normal_min_mm': round(float(dn[m].min()) * 1000, 1), 'nose_normal_med_mm': round(float(np.median(dn[nz])) * 1000, 1) if len(nz) else None,
                   'tangential_max_mm': round(float(dt[m].max()) * 1000, 1)}
for k, v in out.items(): print(k, v)
