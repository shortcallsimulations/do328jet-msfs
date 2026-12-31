import numpy as np, json, math
from scipy.optimize import least_squares
src=open('/home/claude/do328/tools/wt/solve_wt.py').read().split("best=None")[0]
exec(src)
exec(open('/home/claude/do328/tools/wt/overlay.py').read())
side=-1
TE3=np.array([(side*b, float(sec_pts(sec(b),[1.0],1)[0][0]), float(sec_pts(sec(b),[1.0],1)[1][0])) for b in np.linspace(3.6,10.488,300)])
LE3=np.array([(side*b,)+le_point(sec(b)) for b in np.r_[np.linspace(4.1,9.2,120), np.linspace(9.2,10.47,120)]])
tipS=sec(10.488); TIP=np.array([side*10.488, 11.13, z_cam(tipS, 11.13)])
TE_P=np.array([(1213.6,35.7),(1196.7,80.7),(1175.7,171.4),(1129.3,321.4),(1090,442.9),(1057.9,514.3)])
LE_P=np.array([(1817.9,282.1),(1771.4,364.3),(1714.3,450),(1642.9,550),(1350,45),(1500,110),(1650,185),(1775,240)])
TIP_P=np.array([1250.0,25.0])
def projk(p,X):
    R=rotm(p[0:3])@R0; C=p[3:6]; f=p[6]; k1=p[7]
    Xc=(X-C)@R.T; x=Xc[:,0]/Xc[:,2]; y=Xc[:,1]/Xc[:,2]; d=1+k1*(x*x+y*y)
    return np.c_[PP[0]+f*x*d, PP[1]+f*y*d], Xc[:,2]
def pl_dist(P, Q):
    out=[]
    for p in P:
        a=Q[:-1]; b=Q[1:]; ab=b-a; t=np.clip(((p-a)*ab).sum(1)/((ab*ab).sum(1)+1e-12),0,1); c=a+ab*t[:,None]
        out.append(np.min(np.linalg.norm(c-p,axis=1)))
    return np.array(out)
def make_res(Wv):
    def res(p):
        q,_=projk(p,P3); r=[((q-P2)*Wv[:,None]).ravel()]
        qt,dt=projk(p,TE3); ql,dl=projk(p,LE3); qq,_=projk(p,TIP[None,:])
        r+= [pl_dist(TE_P,qt), pl_dist(LE_P,ql), 0.5*(qq[0]-TIP_P), [p[7]*20]]
        return np.concatenate(r)
    return res
def solve(Wv, p0=None):
    global R0
    cam=json.load(open('/home/claude/do328/tools/wt/cam_wt2.json')); R0=np.array(cam['R'])
    p0=np.r_[0,0,0,cam['C'],cam['f'],cam['k'][0]] if p0 is None else p0
    s=least_squares(make_res(Wv), p0, loss='soft_l1', f_scale=6); return s
def report(s, Wv):
    p=s.x; q,_=projk(p,P3); e=np.linalg.norm(q-P2,axis=1)
    qt,_=projk(p,TE3); ql,_=projk(p,LE3)
    print("cam",np.round(p[3:6],3),"f",round(p[6],1),"k1",round(p[7],4))
    print("  fus(no exh) rms",round(np.sqrt(np.mean(e[:-2]**2)),2),"exh",np.round(e[-2:],1),"TE",np.round(pl_dist(TE_P,qt),1),"LE",np.round(pl_dist(LE_P,ql),1))
    return p
