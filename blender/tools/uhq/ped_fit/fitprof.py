import json, math, numpy as np
from scipy.optimize import least_squares
J = json.load(open('/mnt/user-data/outputs/mp3/camB_half.json'))
R = np.array(J['R']); C = np.array(J['C']); f = J['f']; pp = J['pp']
def proj(P):
    d = R @ (np.array(P)-C); return np.array([pp[0]+f*d[0]/d[2], pp[1]+f*d[1]/d[2]])
HPX, HX0, YT = 2411.0, 868.0, 205.0
def make(p, Yq=925.0, Ya=1550.0):
    top_y, top_z, af, Rr, th0, aa = p
    A_F, TH0, A_A = math.radians(af), math.radians(th0), math.radians(aa)
    Sq = (Yq-YT)/HPX; Sa = (Ya-YT)/HPX
    TOP = np.array([top_y, top_z]); dF = np.array([math.cos(A_F), -math.sin(A_F)]); FE = TOP+Sq*dF
    QC = FE-Rr*np.array([math.sin(TH0), math.cos(TH0)]); TH1 = TH0+(Sa-Sq)/Rr
    AE = QC+Rr*np.array([math.sin(TH1), math.cos(TH1)]); dA = np.array([math.cos(A_A), -math.sin(A_A)])
    def prof(s):
        if s < Sq: return TOP+s*dF
        if s < Sa:
            th = TH0+(s-Sq)/Rr; return QC+Rr*np.array([math.sin(th), math.cos(th)])
        return AE+(s-Sa)*dA
    return prof, dict(FE=FE, QC=QC, AE=AE, TH1=math.degrees(TH1))
def P3(prof, x, y, d=0.0):
    yz = prof((y-YT)/HPX); return (( HX0-x)/HPX, yz[0], yz[1]+d)
# features: (handout x, handout y, photo u or None, photo v)
FEAT = [(868, 205, None, 862), (868, 258, None, 876), (868, 300, None, 901), (868, 490, None, 966), (868, 523, None, 977),
        (868, 690, None, 1045), (870, 815, None, 1090),
        (648, 1323, None, 1215), (648, 1380, None, 1248), (960, 1374, 1120, 1218), (958, 1497, 1122, 1317),
        (868, 1550, None, 1378), (868, 1790, None, 1522), (868, 1867, None, 1563), (725, 1940, 957, 1587), (790, 1940, 1007, 1587)]
def res(p):
    prof, _ = make(p); r = []
    for x, y, u, v in FEAT:
        q = proj(P3(prof, x, y)); r.append(q[1]-v)
        if u is not None: r.append((q[0]-u)*0.5)
    return np.array(r)
p0 = [3.190, 2.410, 45.0, 0.16, -34.0, 22.0]
for fix_top in (True, False):
    if fix_top:
        fn = lambda q: res([3.190, 2.410]+list(q)); sol = least_squares(fn, p0[2:], bounds=([20, 0.06, -80, -10], [70, 0.6, 30, 60]))
        p = [3.190, 2.410]+list(sol.x)
    else:
        sol = least_squares(res, p0, bounds=([3.15, 2.36, 20, 0.06, -80, -10], [3.25, 2.45, 70, 0.6, 30, 60])); p = list(sol.x)
    prof, info = make(p); r = res(p)
    print('fix_top' if fix_top else 'free', [round(v, 3) for v in p], 'rms %.1f' % np.sqrt((r**2).mean()))
    print('  ', {k: (np.round(v, 3).tolist() if hasattr(v, 'shape') else round(v, 1)) for k, v in info.items()}, 'end', np.round(prof((2085-YT)/HPX), 3))
    print('   resid', np.round(r, 1))
prof, info = make(p0); print('initial rms %.1f' % np.sqrt((res(p0)**2).mean()), np.round(res(p0), 1))
