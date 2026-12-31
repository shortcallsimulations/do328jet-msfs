import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/ns'); from bump import *
F = json.load(open('/home/claude/do328/ns/bump_fit_cvx.json'))
Xn, Zn, A = apply(F['KY'], F['A'], s=F['s'], thb_deg=F['thb']); Xn, Zn = convexify(Xn, Zn)
R0 = np.hypot(X0, Z0-ZCr[:, None]); R1 = np.zeros_like(R0)
for i in range(len(Y)):
    th = np.arctan2(Xn[i], Zn[i]-ZCr[i]); r = np.hypot(Xn[i], Zn[i]-ZCr[i]); o = np.argsort(th)
    R1[i] = np.interp(TH, th[o], r[o])
R1[:, 0] = R0[:, 0]; R1[:, -1] = R0[:, -1]
Xs = R1*np.sin(TH)[None, :]; Zs = ZCr[:, None]+R1*np.cos(TH)[None, :]; Xs[:, 0] = 0; Xs[:, -1] = 0
d = (R1-R0)*1000; print('dr mm: max %.1f min %.1f' % (d.max(), d.min()))
# keep untouched rings bit-identical
same = np.abs(R1-R0).max(1) < 1e-6
Xs[same] = X0[same]; Zs[same] = Z0[same]
json.dump(dict(Y=Y.tolist(), TH=TH.tolist(), X=Xs.round(5).tolist(), Z=Zs.round(5).tolist(),
               note='nose-shoulder proposal NS1 (2026-10-17): v0.66 surface + cheek bump fitted to photo silhouettes p4/p2/p6/p1 (rms 1.9 cm), '
                    'convexified; A(STA) cm %s at %s, s %.2f, end %.1f deg; glazing / crown / max breadth / lower half unchanged'
                    % (np.round(np.array(F['A'])*100, 1).tolist(), F['KY'], F['s'], F['thb'])),
          open('/home/claude/do328/ns/nose_surface_ns1.json', 'w'), separators=(',', ':'))
json.dump(dict(Y=Y.tolist(), TH=TH.tolist(), ZC=ZCr.tolist(), R0=R0.round(6).tolist(), R1=R1.round(6).tolist()),
          open('/home/claude/do328/ns/_ns_field.json', 'w'), separators=(',', ':'))
print('rings changed', int((~same).sum()), 'of', len(Y))
