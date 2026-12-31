import numpy as np, json, math, sys
from scipy.optimize import least_squares
sys.path.insert(0, '/tmp/claude-0/uhq'); from camA import P0, UP, NP, EX, rot
MP = {}; exec(open('/home/claude/do328/mainpanel_geom.py').read(), MP)
S = json.load(open('screens.json')); BZ = json.load(open('featA_bezc.json')); GP = json.load(open('gs_poly.json'))
WS = json.load(open('wsh.json')); CT = json.load(open('wcont.json'))
BW, BH = MP['BW'], MP['BH']; apw, aph, apy, apr = MP['DU_AP']; DP = MP['DU_PROUD']; K = MP['K']; GL = MP['GLARE']
W, H = 5820, 3825; pp = np.array([W/2, H/2])
USE_WS = '--ws' in sys.argv
def pt(u, v, d): return P0+u*EX+v*UP+d*NP
def proj(P, cam):
    P = np.atleast_2d(P); C = cam[:3]; R = rot(*cam[3:6]); f = cam[6]; k1 = cam[7]
    q = (P-C) @ R.T; x = q[:, 0]/q[:, 2]; y = q[:, 1]/q[:, 2]; s = 1+k1*(x*x+y*y)
    return np.stack([pp[0]+f*x*s, pp[1]+f*y*s], 1)
def dens(V, n=30):
    V = np.asarray(V); out = [V[0]]
    for a, b in zip(V[:-1], V[1:]):
        for t in np.linspace(0, 1, n+1)[1:]: out.append(a+(b-a)*t)
    return np.array(out)
loopL = np.array(WS['CKPT_Reveal_Windshield_L'][1]); loopR = np.array(WS['CKPT_Reveal_Windshield_R'][1])
wmod = {'Lout': dens(loopL[10:21]), 'Ltop': dens(loopL[20:31]), 'Rtop': dens(loopR[20:31]), 'Rout': dens(loopR[10:21])}
cl = np.array(CT['WL']); cr = np.array(CT['WR'])
wobs = {'Lout': cl[10:180], 'Ltop': cl[1060:1390], 'Rtop': cr[10:390], 'Rout': cr[1320:1530]}
names = ['MFD_L', 'EICAS', 'MFD_R', 'PFD_L', 'PFD_R']
def gpt(u, z, dy, dz):
    a = abs(u); lip = GL['lip_sta']+dy-max(0.0, a-GL['flat_u'])*math.tan(math.radians(GL['sweep_fwd']))
    return np.array([u, lip-GL['lean_k']*(z-(GL['zb_c']+dz)), z])
def gframe(u, z, dy, dz):
    e = 1e-4; p = gpt(u, z, dy, dz); Tu = gpt(u+e, z, dy, dz)-gpt(u-e, z, dy, dz); Tv = gpt(u, z+e, dy, dz)-gpt(u, z-e, dy, dz)
    Z = np.cross(Tv, Tu); Z /= np.linalg.norm(Z); X = -Tu/np.linalg.norm(Tu); Y = np.cross(Z, X); return p, X, Y, Z
FW = (1452-882)/1295.0*K; FH = 95/1295.0*K*1.035
def unpack(x):
    cam = x[:8]; uv = {'EICAS': (0.0, 0.0)}
    for i, n in enumerate(['MFD_L', 'MFD_R', 'PFD_L', 'PFD_R']): uv[n] = (x[8+2*i], x[9+2*i])
    return cam, uv, x[16], x[17], x[18]
def model(x):
    cam, uv, dy, dz, cu = unpack(x); M = {}
    for n in names:
        u, v = uv[n]; a, b = apw/2, aph/2
        M['ap_'+n] = {'tl': pt(u+a, v+apy+b, DP), 'tr': pt(u-a, v+apy+b, DP), 'bl': pt(u+a, v+apy-b, DP), 'br': pt(u-a, v+apy-b, DP)}
        a, b = BW/2, BH/2
        M['bz_'+n] = {'tl': pt(u+a, v+b, DP), 'tr': pt(u-a, v+b, DP), 'bl': pt(u+a, v-b, DP), 'br': pt(u-a, v-b, DP)}
    zc = GL['fgp_wl']+dz; c, X, Y, Z = gframe(0.0, zc, dy, dz); c = c+Z*0.006*K
    M['FGP'] = [c-X*FW/2+Y*FH/2, c+X*FW/2+Y*FH/2, c+X*FW/2-Y*FH/2, c-X*FW/2-Y*FH/2]
    for tag, sg in (('CHR_L', 1), ('CHR_R', -1)):
        c, X, Y, Z = gframe(sg*cu, zc-0.0075, dy, dz); c = c+Z*0.0046; h, ch = 0.0287, 0.011
        M[tag] = [c+X*a_+Y*b_ for a_, b_ in [(h-ch, h), (h, h-ch), (h, -h+ch), (h-ch, -h), (-h+ch, -h), (-h, -h+ch), (-h, h-ch), (-h+ch, h)]]
    return cam, M
def res(x, detail=False):
    cam, M = model(x); r = {}
    for n in names:
        r['ap_'+n] = [proj(M['ap_'+n][cn], cam)[0]-np.array(S[n][cn]) for cn in ('tl', 'tr', 'bl', 'br') if cn in S[n]]
        if n in BZ: r['bz_'+n] = [(proj(M['bz_'+n][cn], cam)[0]-np.array(BZ[n][cn]))*(0.4 if n == 'MFD_L' and cn in ('tl', 'bl') else 1.0) for cn in ('tl', 'tr', 'bl', 'br')]
    # FGP: image TL TR BR BL (photo order) = model [0..3]
    r['FGP'] = [proj(M['FGP'][i], cam)[0]-np.array(GP['FGP'][i]) for i in range(4)]
    for tag in ('CHR_L',):
        mp = proj(np.array(M[tag]), cam); ob = np.array(GP[tag])
        r[tag] = [ob[np.argmin(((ob-p)**2).sum(1))]-p for p in mp]
        r[tag] = [-e for e in r[tag]]
    if USE_WS:
        for k in wobs:
            mp = proj(wmod[k], cam); d = np.sqrt(((wobs[k][:, None, :]-mp[None, :, :])**2).sum(2)).min(1)
            r['ws_'+k] = [np.array([v, 0.0])/np.sqrt(len(d)/30.0) for v in d]
    if detail: return r
    return np.concatenate([np.concatenate(v) for v in r.values()])
best = None
for y0 in (3.9, 4.3, 4.8):
    for f0 in (1200, 1700, 2400):
        x0 = np.array([0.0, y0, 2.7, 0.0, -0.18, 0.0, f0, -0.03, 0.27, 0.0, -0.27, 0.0, 0.46, 0.0, -0.46, 0.0, 0.0, 0.0, 0.306])
        lb = [-0.5, 3.4, 2.2, -0.6, -0.9, -0.3, 600, -0.5]+[-1, -0.1]*4+[-0.2, -0.15, 0.2]; ub = [0.5, 7.0, 3.6, 0.6, 0.6, 0.3, 12000, 0.5]+[1, 0.2]*4+[0.2, 0.15, 0.45]
        r = least_squares(res, x0, bounds=(lb, ub), loss='soft_l1', f_scale=4.0)
        if best is None or r.cost < best.cost: best = r
x = best.x; cam, uv, dy, dz, cu = unpack(x)
print('WS' if USE_WS else 'noWS', 'C', np.round(cam[:3], 4), 'ang', np.round(np.degrees(cam[3:6]), 2), 'f', round(cam[6], 1), 'k1', round(cam[7], 4))
print('  glareshield shift dy %+.4f (STA)  dz %+.4f (WL)  chrono |BL| %.4f' % (dy, dz, cu))
for n in names: print('  ', n, np.round(uv[n], 4))
for k, v in res(x, True).items():
    e = np.array(v); print('   %-10s rms %.2f px max %.2f' % (k, np.sqrt((e**2).sum(1).mean()), np.sqrt((e**2).sum(1)).max()))
R = rot(*cam[3:6])
json.dump(dict(cam=cam.tolist(), x=x.tolist()), open('camA4%s.json' % ('_ws' if USE_WS else ''), 'w'))
json.dump(dict(R=R.tolist(), C=cam[:3].tolist(), f=float(cam[6]), pp=pp.tolist(), W=W, H=H, k1=float(cam[7])), open('camA4%s_pinhole.json' % ('_ws' if USE_WS else ''), 'w'))
