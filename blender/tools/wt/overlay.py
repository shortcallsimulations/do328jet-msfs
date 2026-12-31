import numpy as np, json, math, sys
from PIL import Image, ImageDraw
sys.path.insert(0,'/home/claude/do328')
exec(open('/home/claude/do328/wing_geom.py').read())
init_foil(open('/home/claude/do328/doa5.dat').read().split('\n'))
exec(open('/home/claude/do328/ctrl_geom.py').read())
def load_cam(fn):
    c=json.load(open(fn)); return np.array(c['R']),np.array(c['C']),c['f'],c['pp'],c.get('k',[0,0])
def project(cam, X):
    R,C,f,pp,k=cam; X=np.atleast_2d(np.asarray(X,float)); Xc=(X-C)@R.T
    x=Xc[:,0]/Xc[:,2]; y=Xc[:,1]/Xc[:,2]; r2=x*x+y*y; d=1+k[0]*r2+k[1]*r2*r2
    return np.c_[pp[0]+f*x*d, pp[1]+f*y*d], Xc[:,2]
def wing_lines(side=-1):
    L={}
    bs=np.r_[np.linspace(1.7,9.2,40), np.array([p[0] for p in TIP_LE])]
    le=[];te=[];
    for b in bs:
        S=sec(b); x,z=le_point(S); le.append((side*b,x,z))
    for b in np.linspace(1.7,10.488,60):
        S=sec(b); x,z=sec_pts(S,[1.0],1); te.append((side*b,float(x[0]),float(z[0])))
    L['LE']=le; L['TE']=te
    # lower surface at hinge line of aileron, aileron ends
    ah=[]; 
    for b in np.linspace(AIL_SPAN[0],AIL_SPAN[1],20):
        S=sec(b); ah.append((side*b,X_AIL,z_surf(S,X_AIL,-1)))
    L['AIL_HINGE']=ah
    for nm,b in (('AIL_IN',AIL_SPAN[0]),('AIL_OUT',AIL_SPAN[1])):
        S=sec(b); xs=np.linspace(X_AIL,S['te']-0.001,8); L[nm]=[(side*b,x,z_surf(S,x,-1)) for x in xs]
    # chord lines (lower) at some stations for reference
    for b in (9.2,9.6,10.0,10.3):
        S=sec(b); us=np.linspace(0.02,0.999,30); x,z=sec_pts(S,us,-1); L[f'C{b}']=list(zip([side*b]*30,x,z))
    return L
