import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/ns'); import geo
P = json.load(open('p14/landmarks_px.json'))
BZ = {'PFD_L': (0.5507, 0.3773), 'MFD_L': (0.3592, 0.1858), 'EICAS': (0.0867, -0.0867), 'MFD_R': (-0.1858, -0.3592), 'PFD_R': (-0.3773, -0.5507)}
obs = {}
for n, (xa, xb) in BZ.items():
    obs[n+'_TL'] = (P[n]['TL'], 1.0, (xa, 3.153, 2.8166)); obs[n+'_TR'] = (P[n]['TR'], 1.0, (xb, 3.153, 2.8166))
    if 'BL' in P[n]:
        obs[n+'_BL'] = (P[n]['BL'], 0.7, (xa, 3.1432, 2.5839)); obs[n+'_BR'] = (P[n]['BR'], 0.7 if n != 'MFD_R' else 0.2, (xb, 3.1432, 2.5839))
F = P['FGP']
obs['FGP_TL'] = (F['TL'], 0.8, (0.1952, 3.3620, 2.9720)); obs['FGP_TR'] = (F['TR'], 0.8, (-0.1952, 3.3620, 2.9720))
obs['FGP_BL'] = (F['BL'], 0.8, (0.1952, 3.3733, 2.9053)); obs['FGP_BR'] = (F['BR'], 0.8, (-0.1952, 3.3733, 2.9053))
obs['CHR_L'] = (P['CHRONO_L']['C'], 0.6, (0.304, 3.3667, 2.9385)); obs['CHR_R'] = (P['CHRONO_R']['C'], 0.6, (-0.304, 3.3667, 2.9385))
W, H = 1500, 1019
x0 = [[0.0, d, 2.95, math.pi, math.radians(pt), 0.0, f, 0, 0] for d in (4.6, 5.0, 5.4) for pt in (-8, -2) for f in (1300, 1800)]
for k1 in (False, True):
    cam, e = geo.solve(obs, W, H, x0, use_k1=k1, pp_sigma=40.0, k1_sigma=0.1, verbose=True)
    json.dump(dict(p=cam.p.tolist(), W=W, H=H, rms=float(np.sqrt((e**2).sum(1).mean()))), open('p14/cam_p14%s.json' % ('_k1' if k1 else ''), 'w'))
