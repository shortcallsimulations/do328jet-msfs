import json, pickle, numpy as np
from scipy.ndimage import gaussian_filter1d
D = pickle.load(open('dumpb.pkl', 'rb'))
exec(open('glasstop_res.py').read())
Z = np.load('item2_prof.npz'); ub, hpL, hm_rc, hA, cen, N = Z['ub'], Z['hp'], Z['hm_rc'], Z['hA'], Z['cen'], Z['N']
C = np.array([-0.0271762433, 4.30856011, 2.93684135])
UPc = np.array([0, 0.733, 0.680]); UPc /= np.linalg.norm(UPc)
def plane_pt(V):
    d = V-C; t = ((cen-C)@N)/(d@N); return C+d*t[:, None], t
# symmetric photo target: average LH and mirrored RH (u >= 0.16)
gpr = np.array([v[3] for v in RR.values()])*[-1, 1, 1]
Cm = C*[-1, 1, 1]
def plane_pt_cam(V, Cc):
    d = V-Cc; t = ((cen-Cc)@N)/(d@N); return Cc+d*t[:, None]
gprp = plane_pt_cam(gpr, Cm)            # RH targets seen by the RH (mirrored) camera, on the LH plane after mirroring
hpR = np.interp(ub, gprp[::-1, 0], gprp[::-1, 2], left=np.nan, right=np.nan)
hp = np.where(np.isfinite(hpR) & (ub >= 0.16), 0.5*(hpL+hpR), hpL)
# seal raise near the inboard corner: the photo shows glass above the model's seal line there
dS = np.clip(hp-hA+0.002, 0, 0.025); dS = np.where(ub > 0.25, 0, dS); dS = np.where((ub > 0.20) & (ub <= 0.25), dS*(0.25-ub)/0.05, dS)
dS = gaussian_filter1d(dS, 1.5)
hA0 = hA.copy(); hA = hA0+dS
ht = np.minimum(hp, hA-0.003)
hm = hm_rc.copy()
lift = np.maximum(0, ht-hm)
r = np.where(lift > 0, (hA-ht)/np.maximum(hA-hm, 1e-4), 1.0)
r = np.clip(r, 0.12, 1.0)
r = np.where(ub > 0.42, 1.0, r); r = np.where((ub > 0.37) & (ub <= 0.42), r+(1-r)*(ub-0.37)/0.05, r)
r = gaussian_filter1d(r, 1.5)
def smooth(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def disp_L(V):
    """displacement for LH-side vertices (BL >= 0) using the LH camera"""
    P, t = plane_pt(V); u = P[:, 0]; h = P[:, 2]
    hAu = np.interp(u, ub, hA); hmu = np.interp(u, ub, hm); ru = np.interp(u, ub, r)
    wu = smooth(u, 0.045, 0.085)*(u < 0.45)
    wt = smooth(t, 0.95, 1.0)*smooth(V[:, 2], 3.08, 3.12)*(1-smooth(V[:, 2], 3.30, 3.34))*(1-smooth(V[:, 1], 3.70, 3.78))*(u > 0.04)
    hh = np.maximum(h, hmu)
    reff = 1-wu*(1-ru)
    hn = hAu-(hAu-hh)*reff
    wb = smooth(h, hmu-0.010, hmu-0.002)                        # below the model silhouette: fade out (post / unrelated)
    dh = np.where(h <= hAu, (hn-hh)+(hh-h)*0, 0.0)*wt*wb; dh = np.maximum(dh, 0); zone = dh > 0
    return UPc[None, :]*(dh/UPc[2]/np.where(t > 0, t, 1))[:, None], dh, zone
def disp_seal(V):
    P, t = plane_pt(V); u = np.maximum(P[:, 0], 0.06); h = P[:, 2]
    h0 = np.interp(u, ub, hA0); ds = np.interp(u, ub, dS)
    wh = smooth(h, h0-0.02, h0-0.005)*(t > 0.97)*(V[:, 2] > 3.15)*(V[:, 0] > 0.02)
    dh = ds*wh
    return UPc[None, :]*(dh/UPc[2]/np.where(t > 0, t, 1))[:, None]
OUT = {}; stats = {}
for n in ('CKPT_WFWindshieldSeal_L', 'CKPT_WFWindshieldSeal_R'):
    V = np.array(D[n]['v']); dV = np.zeros_like(V); L = V[:, 0] >= 0; Rm = ~L
    if L.any(): dV[L] = disp_seal(V[L])
    if Rm.any():
        Cs = C.copy(); globals()['C'] = Cm; dV[Rm] = disp_seal(V[Rm]*[-1, 1, 1])*[-1, 1, 1]; globals()['C'] = Cs
    mv = np.linalg.norm(dV, axis=1) > 1e-6
    OUT[n] = {'idx': np.nonzero(mv)[0].tolist(), 'co': (V[mv]+dV[mv]).round(7).tolist()}
    stats[n] = (int(mv.sum()), round(float(np.linalg.norm(dV, axis=1).max()*1000), 1))
for n in ('CKPT_WFWindshield_L', 'CKPT_WFWindshield_R', 'CKPT_Liner', 'CKPT_CentrePost'):
    V = np.array(D[n]['v']); dV = np.zeros_like(V)
    L = V[:, 0] >= 0; Rm = ~L
    if L.any(): dV[L] = disp_L(V[L])[0]
    if Rm.any():
        Vm = V[Rm]*[-1, 1, 1]; Cs = C.copy()
        # mirrored camera for the RH side (symmetric result)
        globals()['C'] = Cm; d = disp_L(Vm)[0]; globals()['C'] = Cs
        dV[Rm] = d*[-1, 1, 1]
    # fold repair: halve the displacement of vertices of faces that flip, until none flip (max 12 rounds)
    Fs = D[n]['f']
    def flipped(dV):
        V1 = V+dV; bad = set()
        for f in Fs:
            if not (np.abs(dV[f]).sum() > 0): continue
            a0 = np.zeros(3); a1 = np.zeros(3)
            for kk in range(1, len(f)-1):
                a0 += np.cross(V[f[kk]]-V[f[0]], V[f[kk+1]]-V[f[0]]); a1 += np.cross(V1[f[kk]]-V1[f[0]], V1[f[kk+1]]-V1[f[0]])
            n0 = np.linalg.norm(a0); n1 = np.linalg.norm(a1)
            if n0 < 2e-7: continue
            if n1 < 1e-12 or a0@a1/(n0*n1) < 0.0: bad.update(f)
        return bad
    for it in range(40):
        bad = flipped(dV)
        if not bad: break
        bl = np.array(sorted(bad)); dV[bl] *= 0.5
    stats_fix = len(flipped(dV))
    mv = np.linalg.norm(dV, axis=1) > 1e-6
    OUT[n] = {'idx': np.nonzero(mv)[0].tolist(), 'co': (V[mv]+dV[mv]).round(7).tolist()}
    stats[n] = (int(mv.sum()), round(float(np.linalg.norm(dV, axis=1).max()*1000), 1), stats_fix)
print(stats)
json.dump(OUT, open('item2_out.json', 'w'))
np.savez('item2_field.npz', ub=ub, ht=ht, hm=hm, hA=hA, hA0=hA0, dS=dS, r=r, hp=hp)
for i in range(0, len(ub), 8): print('u %.3f hp %.4f ht %.4f hm %.4f hA0 %.4f dS %.4f r %.3f' % (ub[i], hp[i], ht[i], hm[i], hA0[i], dS[i], r[i]))
