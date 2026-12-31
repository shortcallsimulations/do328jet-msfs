# camera solve for "wingtip light static wick.png" (RH side, under the right wing)
import numpy as np, json, sys
sys.path.insert(0,'/home/claude/do328')
from scipy.optimize import least_squares
exec(open('/home/claude/do328/cockpit_geom.py').read())
PP = (1719.0, 720.0)
def sw(y,z): return (-skin_x(y,z), y, z)
L = [  # (name, px, py, X, Y, Z, weight)
 ("w12861", 771.3, 876.7, -1.155, 12.861, 2.82, 1),
 ("w12040", 941.0, 872.0, -1.155, 12.040, 2.82, 1),
 ("w11218", 1102.3, 870.7, -1.155, 11.218, 2.82, 1),
 ("w10321", 1272.2, 868.3, -1.155, 10.321, 2.82, 1),
 ("hatchwin", 2129.5, 854.3, -1.152, 5.450, 2.82, 1),
 ("insp", 2242.5, 896.0, -1.205, 4.709, 2.508, 1),
 ("cwAT", 2271.5, 766.0, *sw(4.2844, 3.3033), 0.7),
 ("cwAB", 2285.0, 847.5, *sw(4.3600, 2.7768), 0.7),
 ("cwFT", 2335.0, 774.0, *sw(3.7791, 3.2687), 0.7),
 ("cwFB", 2387.5, 836.0, *sw(3.5277, 2.8745), 0.7),
 ("door_aft", 442.0, 956.0, -1.198, 14.425, 2.515, 0.7),
 ("door_fwd", 578.0, 956.0, -1.1997, 13.785, 2.515, 0.7),
 ("door_top", 510.0, 808.0, -0.957, 14.105, 3.225, 0.7),
 ("door_bot", 510.0, 1105.0, -0.982, 14.105, 1.81, 0.7),
 ("hatch_fwd", 2172.5, 865.0, -1.1695, 5.20, 2.765, 0.5),
 ("hatch_aft", 2082.5, 865.0, -1.17, 5.70, 2.765, 0.5),
 ("hatch_top", 2127.5, 790.0, -0.975, 5.45, 3.20, 0.5),
 ("hatch_bot", 2127.5, 940.0, -1.188, 5.45, 2.33, 0.5),
 ("mlg_hub", 1212.5, 1249.0, -1.89, 10.7295, 0.8505, 0.5),
 ("nlg_hub", 2377.5, 1157.5, -0.24, 3.2585, 0.788, 0.4),
 ("exh_top", 1320.0, 745.0, -3.556, 10.099, 3.184, 0.4),
 ("exh_bot", 1322.0, 880.0, -3.556, 10.099, 2.616, 0.4),
]
P3 = np.array([l[3:6] for l in L], float); P2 = np.array([l[1:3] for l in L], float); W = np.array([l[6] for l in L])
def rotm(r):
    th = np.linalg.norm(r)
    if th < 1e-12: return np.eye(3)
    k = r/th; K = np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])
    return np.eye(3)+np.sin(th)*K+(1-np.cos(th))*K@K
def look(cam, tgt, up=(0,0,1)):
    f = np.array(tgt,float)-cam; f/=np.linalg.norm(f); r = np.cross(f, up); r/=np.linalg.norm(r); u = np.cross(r, f)
    return np.array([r, -u, f])          # rows: camera x (right), y (down), z (forward)
def proj(p, X):
    R = rotm(p[0:3])@R0; C = p[3:6]; f = p[6]
    Xc = (X-C)@R.T
    return np.c_[PP[0]+f*Xc[:,0]/Xc[:,2], PP[1]+f*Xc[:,1]/Xc[:,2]], Xc[:,2]
def res(p): 
    q,_ = proj(p, P3); return ((q-P2)*W[:,None]).ravel()
best=None
for cam0 in [(-7,13,1.5),(-6,12,1.6),(-8,14,1.4),(-5,13,1.8),(-9,12,1.5)]:
    for tgt in [(-1,8,2.5),(-2,8,3),(0,7,2.5)]:
        R0 = look(np.array(cam0,float), tgt)
        for f0 in (1500,2200,3000):
            s = least_squares(res, np.r_[0,0,0,cam0,f0], loss='soft_l1', f_scale=5)
            if best is None or s.cost < best[0].cost: best=(s,R0)
s,R0 = best; p=s.x
q,dep = proj(p,P3); e = np.linalg.norm(q-P2,axis=1)
print("cam", np.round(p[3:6],3), "f", round(p[6],1), "rms", round(np.sqrt(np.mean(e**2)),2))
for l,ei,d in zip(L,e,dep): print(f"  {l[0]:10s} err {ei:6.1f}px  depth {d:5.2f}")
R = rotm(p[0:3])@R0
json.dump(dict(R=R.tolist(), C=p[3:6].tolist(), f=p[6], pp=PP), open('/home/claude/do328/tools/wt/cam_wt.json','w'))
