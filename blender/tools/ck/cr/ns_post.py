# DO328JET NS4c corner refinement as an ANALYTIC post-displacement (2026-10-18): applied to the built fuselage shell (FUS_Fuselage /
# FUS_Barrel) after build_fusquad + golive instead of sampling it through FUS_Body's 81-node rings (that ring sampling turned the short
# land-edge taper into a 1.4 mm sawtooth = streaks in the highlights).  delta(y, th) = kk(y) drs(y, th) (W_c - W_b), W = smoothstep from the
# land edge kas(y) over tap(y) (W_b: 24 deg); moved radially about (0, y, ZC(y)), outer and inner shell alike.  Params in POSTFIELD json.
import bpy, json, math, numpy as np
PF = json.load(open(globals().get('POSTFIELD', r"C:\dev\do328jet\blender\tools\ck\cr\_ns4c_postfield.json")))
NAMES = list(globals().get('NAMES', ['FUS_Fuselage'])); DRY = globals().get('DRY', False); SIGN = float(globals().get('SIGN', 1.0))
Y = np.array(PF['Y']); TH = np.array(PF['TH']); ZC = np.array(PF['ZC']); KAS = np.array(PF['KAS']); DRS = np.array(PF['DRS'])
K, TAPER, TMIN, YC, SY, KLOC = PF['K'], PF['TAPER'], PF['TMIN'], PF['YC'], PF['SY'], PF['KLOC']
def delta(W):
    x = np.abs(W[:, 0]); y = W[:, 1]; z = W[:, 2]
    ok = (y > Y[0]) & (y < Y[-1])
    i = np.clip(np.searchsorted(Y, y)-1, 0, len(Y)-2); t = np.clip((y-Y[i])/(Y[i+1]-Y[i]), 0, 1)
    zc = ZC[i]*(1-t)+ZC[i+1]*t; th = np.arctan2(x, z-zc)
    j = np.clip(np.searchsorted(TH, th)-1, 0, len(TH)-2); u = np.clip((th-TH[j])/(TH[j+1]-TH[j]), 0, 1)
    drs = (DRS[i, j]*(1-u)+DRS[i, j+1]*u)*(1-t)+(DRS[i+1, j]*(1-u)+DRS[i+1, j+1]*u)*t
    kas = KAS[i]*(1-t)+KAS[i+1]*t
    g = np.exp(-((y-YC)/SY)**2); tap = np.radians(TAPER-(TAPER-TMIN)*g); kk = K*(1+(KLOC-1)*g)
    def ss(a): a = np.clip(a, 0, 1); return a*a*(3-2*a)
    d = kk*drs*(ss((th-kas)/tap)-ss((th-kas)/math.radians(TAPER)))
    d = np.where(ok, d, 0.0)*SIGN
    e = np.stack([np.sign(W[:, 0])*np.sin(th), np.zeros_like(th), np.cos(th)], 1)
    return d[:, None]*e, d
R = {'moved': {}, 'dry': DRY}
for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None: R['moved'][n] = 'missing'; continue
    me = o.data; co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); Wd = co @ M[:3, :3].T + M[:3, 3]
    Dv, d = delta(Wd)
    if not DRY:
        co2 = co + Dv @ np.linalg.inv(M[:3, :3]).T; me.vertices.foreach_set('co', co2.ravel()); me.update()
        o['ns4c_post'] = PF.get('note', '')[:120]
    R['moved'][n] = [int((np.abs(d) > 5e-5).sum()), round(float(np.abs(d).max())*1000, 1)]
result = R
