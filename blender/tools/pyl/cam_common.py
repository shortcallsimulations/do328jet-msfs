import numpy as np, json, math, sys
from scipy.optimize import least_squares
exec(open('/home/claude/do328/wing_geom.py').read()); init_foil(open('/home/claude/do328/doa5.dat').read().split('\n'))
exec(open('/home/claude/do328/ctrl_geom.py').read())
def rotm(r):
    th=np.linalg.norm(r)
    if th<1e-12: return np.eye(3)
    k=r/th; K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+np.sin(th)*K+(1-np.cos(th))*K@K
def look(cam,tgt,up=(0,0,1)):
    f=np.array(tgt,float)-cam; f/=np.linalg.norm(f); r=np.cross(f,up); r/=np.linalg.norm(r); u=np.cross(r,f); return np.array([r,-u,f])
def projR(R,C,f,k1,PP,X):
    X=np.atleast_2d(X); Xc=(X-C)@R.T; x=Xc[:,0]/Xc[:,2]; y=Xc[:,1]/Xc[:,2]; d=1+k1*(x*x+y*y)
    return np.c_[PP[0]+f*x*d, PP[1]+f*y*d], Xc[:,2]
def pl_dist(P, Q):
    P=np.atleast_2d(P); out=[]
    for p in P:
        a=Q[:-1]; b=Q[1:]; ab=b-a; t=np.clip(((p-a)*ab).sum(1)/((ab*ab).sum(1)+1e-12),0,1); c=a+ab*t[:,None]
        out.append(np.min(np.linalg.norm(c-p,axis=1)))
    return np.array(out)
def ring(cx,y,cz,r,n=120):
    t=np.linspace(0,2*np.pi,n); return np.c_[cx+r*np.cos(t), np.full(n,y), cz+r*np.sin(t)]
def te_line(side=1, b0=5.0, b1=10.488, n=200):
    return np.array([(side*b, float(sec_pts(sec(b),[1.0],1)[0][0]), float(sec_pts(sec(b),[1.0],1)[1][0])) for b in np.linspace(b0,b1,n)])
