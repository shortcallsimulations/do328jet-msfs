import numpy as np, json, math, sys
from scipy.optimize import least_squares
sys.path.insert(0, '/tmp/claude-0/uhq'); from camA import P0, UP, NP, EX, rot
K = float(sys.argv[1]) if len(sys.argv) > 1 else 0.885
FB = json.load(open('featB_bez.json')); F2 = json.load(open('featB2.json'))
Wd, Hd = 4320, 3240; pp = np.array([Wd/2, Hd/2])
BW, BH, DP = 0.195*K, 0.195*K*1.322, 0.024
FW, FH = 0.4402*K, 0.0734*K*1.035
def proj(P, cam):
    P = np.atleast_2d(P); C = cam[:3]; R = rot(*cam[3:6]); f = cam[6]; k1 = cam[7]
    q = (P-C) @ R.T; x = q[:, 0]/q[:, 2]; y = q[:, 1]/q[:, 2]; s = 1+k1*(x*x+y*y)
    return np.stack([pp[0]+f*x*s, pp[1]+f*y*s], 1)
def pt(u, v, d=DP): return P0+u*EX+v*UP+d*NP
def face_frame(c, yaw, lean):
    # X = towards the F/O (-BL), Y = up the face, Z = out of the face (aft/up); yaw rotates about world Z, lean tilts top forward
    cy, sy = math.cos(yaw), math.sin(yaw); cl, sl = math.cos(lean), math.sin(lean)
    X = np.array([-cy, -sy, 0.0]); Z0 = np.array([-sy, cy, 0.0])           # yaw>0: face normal turns to -BL
    Y = np.array([0, 0, 1.0])*cl - Z0*sl                                   # top forward when lean>0
    Z = np.cross(X, Y)
    return np.asarray(c), X, Y, Z
def octa(h, c): return [(h-c, h), (-h+c, h), (-h, h-c), (-h, -h+c), (-h+c, -h), (h-c, -h), (h, -h+c), (h, h-c)]
OCT = octa(0.0287, 0.0110)
def unpack(x):
    cam = x[:8]; vE, sM, sP = x[8:11]; fy, fz, fl = x[11:14]; chL = x[14:19]; chR = x[19:24]; return cam, vE, sM, sP, (fy, fz, fl), chL, chR
def model_pts(x):
    cam, vE, sM, sP, (fy, fz, fl), chL, chR = unpack(x); out = {}
    for n, u in (('EICAS', 0.0), ('MFD_L', sM), ('MFD_R', -sM), ('PFD_L', sP), ('PFD_R', -sP)):
        out[n] = {'tl': pt(u+BW/2, vE+BH/2), 'tr': pt(u-BW/2, vE+BH/2), 'br': pt(u-BW/2, vE-BH/2), 'bl': pt(u+BW/2, vE-BH/2)}
    c, X, Y, Z = face_frame((0.0, fy, fz), 0.0, fl)
    out['FGP'] = [c+X*a+Y*b for a, b in ((-FW/2, FH/2), (FW/2, FH/2), (FW/2, -FH/2), (-FW/2, -FH/2))]   # image TL TR BR BL
    for nm, ch, sgn in (('CHR_L', chL, 1), ('CHR_R', chR, -1)):
        c, X, Y, Z = face_frame(ch[:3], sgn*ch[3], ch[4])
        # image order: start top-left chamfer going clockwise as seen in the photo (X points image-right)
        pts = [c+X*a+Y*b for a, b in [(-0.0287+0.011, 0.0287), (0.0287-0.011, 0.0287), (0.0287, 0.0287-0.011), (0.0287, -0.0287+0.011),
                                         (0.0287-0.011, -0.0287), (-0.0287+0.011, -0.0287), (-0.0287, -0.0287+0.011), (-0.0287, 0.0287-0.011)]]
        out[nm] = pts
    return cam, out
def res(x, detail=False):
    cam, M = model_pts(x); r = []; D = {}
    for n in ('EICAS', 'MFD_L', 'MFD_R'):
        for cn in ('tl', 'tr', 'br', 'bl'):
            e = proj(M[n][cn], cam)[0]-np.array(FB[n][cn]); r.append(e); D.setdefault(n, []).append(e)
    for n in ('PFD_L', 'PFD_R'):
        for cn in ('tl', 'tr'):
            if cn in FB[n]: e = proj(M[n][cn], cam)[0]-np.array(FB[n][cn]); r.append(e); D.setdefault(n, []).append(e)
    for i, cn in enumerate(F2['FGP']):
        if i == 2: continue
        e = proj(M['FGP'][i], cam)[0]-np.array(cn); r.append(e); D.setdefault('FGP', []).append(e)
    for n in ('CHR_L', 'CHR_R'):
        for i, cn in enumerate(F2[n]):
            e = proj(M[n][i], cam)[0]-np.array(cn); r.append(e*0.7); D.setdefault(n, []).append(e)
    r.append(np.array([(cam[6]-2976.0)/30.0]))       # EXIF focal prior +-1 %
    if detail: return D
    return np.concatenate(r)
best = None
for cy in (4.5, 4.7):
    for fy in (3.30, 3.42):
        x0 = np.array([0.0, cy, 2.67, 0.0, math.radians(-8), 0.0, 2976, 0.0, 0.016, 0.27, 0.46, fy, 2.80, math.radians(15),
                       0.31, fy, 2.82, math.radians(8), math.radians(15), -0.31, fy, 2.82, math.radians(8), math.radians(15)])
        r = least_squares(res, x0, loss='soft_l1', f_scale=3.0)
        if best is None or r.cost < best.cost: best = r
x = best.x; cam, vE, sM, sP, (fy, fz, fl), chL, chR = unpack(x)
D = res(x, True)
print('K', K, 'cam C', np.round(cam[:3], 4), 'ang', np.round(np.degrees(cam[3:6]), 2), 'f', round(cam[6], 1), 'k1', round(cam[7], 4))
print('DU v %.4f  MFD +-%.4f  PFD +-%.4f' % (vE, sM, sP))
print('FGP centre STA %.4f WL %.4f lean %.1f deg' % (fy, fz, math.degrees(fl)))
for n, ch in (('CHR_L', chL), ('CHR_R', chR)): print(n, 'BL %.4f STA %.4f WL %.4f yaw %.1f lean %.1f' % (ch[0], ch[1], ch[2], math.degrees(ch[3]), math.degrees(ch[4])))
for n, e in D.items(): e = np.array(e); print('  %-6s rms %.2f px  max %.2f' % (n, np.sqrt((e**2).sum(1).mean()), np.sqrt((e**2).sum(1)).max()))
bez_front_sta = (P0+vE*UP+DP*NP)[1]
print('EICAS bezel front STA %.4f WL %.4f -> FGP face is %.3f m aft of it' % (bez_front_sta, (P0+vE*UP+DP*NP)[2], fy-bez_front_sta))
json.dump(dict(K=K, x=x.tolist()), open('/tmp/claude-0/uhq/solveB_%.3f.json' % K, 'w'))
