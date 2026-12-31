# item 3 (r13): move the forward edge of the side-window opening (seal + frame + A-post aft face) forward along the glass
import json, pickle, numpy as np
D = pickle.load(open('dumpb.pkl', 'rb')); J = json.load(open('_dump_r13.json'))
# side-window inner glass plane near the forward edge (LH)
g = J['GLASS_Cockpit']; pos = {i: k for k, i in enumerate(g['idx'])}; GV = np.array(g['v']); pts = []
for f in g['f']:
    if not all(i in pos for i in f): continue
    P = GV[[pos[i] for i in f]]
    for a in range(1, len(P)-1):
        tri = P[[0, a, a+1]]; n = np.cross(tri[1]-tri[0], tri[2]-tri[0]); nn = np.linalg.norm(n)
        if nn < 1e-12: continue
        n /= nn; c = tri.mean(0)
        if abs(n[0]) > 0.6 and 3.55 < c[1] < 3.95 and 2.9 < c[2] < 3.25 and c[0] > 0: pts.append(c)
pts = np.array(pts); cen = pts.mean(0); U_, S_, Vt = np.linalg.svd(pts-cen); N = Vt[2]
if N[0] > 0: N = -N                                           # toward the cabin (inboard = -BL for the LH side)
FW = np.cross(N, [0, 0, 1.0]); FW /= np.linalg.norm(FW)
if FW[1] > 0: FW = -FW                                        # forward = decreasing STA
print('side glass plane', cen.round(3), 'N', N.round(3), 'FW', FW.round(3))
# seal forward edge line E(WL)
S = np.array(D['CKPT_WFSideWinSeal_L']['v'])
wl = np.arange(2.86, 3.30, 0.01); E = []
for w in wl:
    m = np.abs(S[:, 2]-w) < 0.006
    if m.sum() < 3: E.append([np.nan]*3); continue
    Q = S[m]; E.append(Q[np.argmax(Q@FW)])
E = np.array(E); ok = np.isfinite(E[:, 0]); E = np.stack([np.interp(wl, wl[ok], E[ok, k]) for k in range(3)], 1)
# straight-line fit of the forward edge (BL, STA linear in WL) -> no bumps at the rounded corners
sel = (wl > 2.92) & (wl < 3.22)
E = np.stack([np.polyval(np.polyfit(wl[sel], E[sel, k], 1), wl) for k in range(2)]+[wl], 1)
def Dl(w):                                                    # forward shift (m) vs WL: smooth tanh profile fitted to the UHQ rows
    return 0.033*np.tanh(np.clip(3.195-w, 0, None)/0.12)
def smooth(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def disp_L(V):
    e = np.stack([np.interp(V[:, 2], wl, E[:, k]) for k in range(3)], 1)
    s = -((V-e)@FW)                                            # + = aft of the forward edge, - = toward the windshield
    w = smooth(s, -0.10, -0.02)*(1-smooth(s, 0.025, 0.12))
    inside = smooth((V-cen)@N, -0.06, -0.03)                     # fade out well outboard of the side glass
    m = smooth(V[:, 0], 0.45, 0.55)*(1-smooth(V[:, 2], 3.30, 3.34))*inside
    wz = smooth(V[:, 2], 2.74, 2.80)
    return FW[None, :]*(Dl(V[:, 2])*w*wz*m)[:, None]
OUT = {}; stats = {}
for base in ('CKPT_APost', 'CKPT_WFSideWinSeal', 'CKPT_WFSideWin', 'CKPT_WFAPost', 'CKPT_PostFootCap', 'CKPT_WinSill', 'CKPT_WinSillDeco', 'CKPT_Liner'):
    for sd in ('L', 'R'):
        n = base+'_'+sd if base != 'CKPT_Liner' else 'CKPT_Liner'
        if base == 'CKPT_Liner' and sd == 'R': continue
        V = np.array(D[n]['v'])
        if base == 'CKPT_Liner':
            dV = np.zeros_like(V); Lm = V[:, 0] > 0; Rm = V[:, 0] < 0
            dV[Lm] = disp_L(V[Lm]); dV[Rm] = disp_L(V[Rm]*[-1, 1, 1])*[-1, 1, 1]
        elif sd == 'L': dV = disp_L(V)
        else: dV = disp_L(V*[-1, 1, 1])*[-1, 1, 1]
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
        nbr = {}
        for f in Fs:
            for a_ in f:
                nbr.setdefault(a_, set()).update(f)
        for it in range(12):
            bad = flipped(dV)
            if not bad: break
            reg = set(bad)
            for _r in range(2):
                reg = reg.union(*[nbr.get(x, set()) for x in reg])
            reg = np.array(sorted(reg))
            for _k in range(6):
                dV[reg] = np.array([dV[sorted(nbr[x])].mean(0) for x in reg])
        mv = np.linalg.norm(dV, axis=1) > 1e-6
        OUT[n] = {'idx': np.nonzero(mv)[0].tolist(), 'co': (V[mv]+dV[mv]).round(7).tolist()}
        stats[n] = (int(mv.sum()), round(float(np.linalg.norm(dV, axis=1).max()*1000), 1))
print(stats)
json.dump(OUT, open('item3_out.json', 'w'))
for w in (2.9, 3.0, 3.05, 3.1, 3.15, 3.2, 3.25): print('WL %.2f shift %.1f mm' % (w, Dl(np.array([w]))[0]*1000))
