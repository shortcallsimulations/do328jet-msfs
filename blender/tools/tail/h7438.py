# IMG_7438 (VH-PPJ RH side, G. Molineux 2007): plane homography (STA, WL) <-> image, fitted to the fin LE / rudder TE lines,
# the dorsal kink, the cone tip and the cone crown / keel silhouettes (all from tail_geom = FC p27-4 GA vector lines)
import numpy as np, json
from scipy.optimize import least_squares
TG={}; exec(open('/home/claude/do328/tail_geom.py').read(), TG)
LEp=np.array([(290,15),(306,35),(320,55),(335,75),(350,95),(365,115),(380,135),(395,155)],float)
TEp=np.array([(135,20),(141,40),(148,60),(153,80),(159,100),(165,120),(172,140),(178,160),(187,180),(193,200),(200,220),(206,240),(213,260),(219,280),(226,300)],float)
KINK=(493,232); TIP=(118,331)
CROWNp=np.array([(121.7,325),(171.7,322.5),(205,320),(226.7,317.5)],float)
KEELp=np.array([(121.7,335.8),(155,350),(188,360),(221.7,368.3),(238,373)],float)
def curve(f,y0,y1,n=200): ys=np.linspace(y0,y1,n); return np.array([(y,f(y)) for y in ys])
LE3=np.array([TG['FIN_KINK'],TG['FIN_LE_TOP']]); TE3=np.array([TG['RUD_TE0'],TG['RUD_TE1']])
CROWN3=np.vstack([curve(lambda y: TG['fc_crown'](y)-TG['_off'](y),21.0,22.249),curve(TG['fc_end_top'],22.249,TG['END_TIP'][0])])
KEEL3=np.vstack([curve(TG['fc_keel'],20.0,22.2559),curve(TG['fc_end_bot'],22.2559,TG['END_TIP'][0])[::-1]])
def Hm(p): return np.r_[p,1.0].reshape(3,3)
def proj(H,P):
    P=np.asarray(P,float); X=np.c_[P,np.ones(len(P))]@H.T; return X[:,:2]/X[:,2:3]
def inv(H,uv):
    uv=np.asarray(uv,float); X=np.c_[uv,np.ones(len(uv))]@np.linalg.inv(H).T; return X[:,:2]/X[:,2:3]
def pl(P,Q):
    # distance of each point P to polyline Q
    d=[]
    for p in P:
        a=Q[:-1]; b=Q[1:]; ab=b-a; t=np.clip(((p-a)*ab).sum(1)/np.maximum((ab*ab).sum(1),1e-12),0,1); c=a+ab*t[:,None]
        d.append(np.min(np.linalg.norm(c-p,axis=1)))
    return np.array(d)
def ext(L,lo=-0.6,hi=1.6):
    a,b=L; return np.array([a+(b-a)*t for t in np.linspace(lo,hi,300)])
def res(p):
    H=Hm(p)
    r=[pl(LEp,proj(H,ext(LE3))), pl(TEp,proj(H,ext(TE3))), (proj(H,[TG['FIN_KINK']])[0]-KINK)*0.7,
       (proj(H,[TG['END_TIP']])[0]-TIP), pl(CROWNp,proj(H,CROWN3)), pl(KEELp,proj(H,KEEL3))]
    return np.concatenate([np.atleast_1d(x) for x in r])
def dlt(src,dst):
    A=[]
    for (x,y),(u,v) in zip(src,dst):
        A.append([-x,-y,-1,0,0,0,u*x,u*y,u]); A.append([0,0,0,-x,-y,-1,v*x,v*y,v])
    _,_,Vt=np.linalg.svd(np.array(A)); H=Vt[-1].reshape(3,3); return H/H[2,2]
def solve():
    H0=dlt([TG['END_TIP'],TG['FIN_KINK'],(20.447,7.0),(22.42,7.0)],[TIP,KINK,(290,15),(135,20)])
    s=least_squares(res,H0.ravel()[:8],x_scale='jac',max_nfev=20000)
    return Hm(s.x), s
if __name__=="__main__":
    H,s=solve(); r=res(s.x)
    print("cost",round(s.cost,2),"rms px",round(float(np.sqrt(np.mean(r**2))),2)); print(np.round(r,1))
    np.save('/home/claude/do328/tools/tail/H7438.npy',H)
    for nm,uv in (("rudder bottom @TE",(228,311)),("rudder bottom fwd end",(320,312)),("antenna aft",(305,170)),("antenna fwd",(335,169)),
                  ("rudder top under HT",(200,20)),("tip",TIP)):
        print(nm, uv, np.round(inv(H,[uv])[0],3))
