# generic fin-plane homography (STA, WL) <-> image from GA lines (tail_geom) + picks
import numpy as np
from scipy.optimize import least_squares
TG={}; exec(open('/home/claude/do328/tail_geom.py').read(), TG)
def curve(f,y0,y1,n=200): ys=np.linspace(y0,y1,n); return np.array([(y,f(y)) for y in ys])
LE3=np.array([TG['FIN_KINK'],TG['FIN_LE_TOP']]); TE3=np.array([TG['RUD_TE0'],TG['RUD_TE1']])
CROWN3=np.vstack([curve(lambda y: TG['fc_crown'](y)-TG['_off'](y),20.5,22.249),curve(TG['fc_end_top'],22.249,TG['END_TIP'][0])])
KEEL3=np.vstack([curve(lambda y: TG['fc_keel'](y)+TG['_off'](y),19.5,22.2559),curve(TG['fc_end_bot'],22.2559,TG['END_TIP'][0])[::-1]])
def Hm(p): return np.r_[p,1.0].reshape(3,3)
def proj(H,P):
    P=np.asarray(P,float); X=np.c_[P,np.ones(len(P))]@H.T; return X[:,:2]/X[:,2:3]
def inv(H,uv):
    uv=np.asarray(uv,float); X=np.c_[uv,np.ones(len(uv))]@np.linalg.inv(H).T; return X[:,:2]/X[:,2:3]
def pl(P,Q):
    d=[]
    for p in np.asarray(P,float):
        a=Q[:-1]; b=Q[1:]; ab=b-a; t=np.clip(((p-a)*ab).sum(1)/np.maximum((ab*ab).sum(1),1e-12),0,1); c=a+ab*t[:,None]
        d.append(np.min(np.linalg.norm(c-p,axis=1)))
    return np.array(d)
def ext(L,lo=-0.6,hi=1.6):
    a,b=L; return np.array([a+(b-a)*t for t in np.linspace(lo,hi,400)])
def dlt(src,dst):
    A=[]
    for (x,y),(u,v) in zip(src,dst):
        A.append([-x,-y,-1,0,0,0,u*x,u*y,u]); A.append([0,0,0,-x,-y,-1,v*x,v*y,v])
    _,_,Vt=np.linalg.svd(np.array(A)); H=Vt[-1].reshape(3,3); return H/H[2,2]
def fit(P, init, wk=0.7):
    """P: dict with LE, TE (point lists), KINK, TIP (points), CROWN, KEEL (point lists, optional)"""
    def res(p):
        H=Hm(p); r=[pl(P['LE'],proj(H,ext(LE3))), pl(P['TE'],proj(H,ext(TE3)))]
        if 'KINK' in P: r.append((proj(H,[TG['FIN_KINK']])[0]-P['KINK'])*wk)
        if 'TIP' in P: r.append(proj(H,[TG['END_TIP']])[0]-P['TIP'])
        if 'CROWN' in P: r.append(pl(P['CROWN'],proj(H,CROWN3)))
        if 'KEEL' in P: r.append(pl(P['KEEL'],proj(H,KEEL3)))
        for (X,uv,w) in P.get('PTS',[]): r.append((proj(H,[X])[0]-uv)*w)
        return np.concatenate([np.atleast_1d(x) for x in r])
    H0=dlt([a for a,b in init],[b for a,b in init])
    s=least_squares(res,H0.ravel()[:8],x_scale='jac',max_nfev=50000); return Hm(s.x), res(s.x)
def model_lines():
    """GA lines for overlays: name -> (STA, WL) polyline"""
    L={}
    z=np.linspace(3.3,7.9,200)
    L['fin LE']=np.array([(TG['fin_le'](zz),zz) for zz in np.linspace(TG['FIN_KINK'][1],TG['FIN_TOP'],200)])
    L['rudder TE']=np.array([TG['RUD_TE0'],TG['RUD_TE1']])
    L['hinge']=np.array([TG['HINGE0'],TG['HINGE1']])
    L['horn']=np.array([TG['HORN0'],TG['HORN1']])
    L['tab']=np.array([TG['TAB0'],TG['TAB1']]); L['tab top']=np.array(TG['TAB_TOP']); L['tab split']=np.array(TG['TAB_SPLIT'])
    L['slot']=np.array([(TG['hinge_x'](TG['RUD_LO_TOP']),TG['RUD_LO_TOP']),(TG['RUD_SLOT_X'],TG['RUD_LO_TOP']),(TG['RUD_SLOT_X'],TG['RUD_UP_BOT']),(TG['hinge_x'](TG['RUD_UP_BOT']),TG['RUD_UP_BOT'])])
    L['crown']=CROWN3; L['keel']=KEEL3
    L['ht fair']=np.array(TG['HT_FAIR_LO'])
    return L
