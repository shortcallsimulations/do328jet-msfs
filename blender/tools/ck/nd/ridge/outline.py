# Ridge check (2026-10-21): side-photo camera (ADAC "Side Spoilers.jpg", photo NOT in the repo) solved on glazing corners + door + nose tip with ns/geo.py; outline.py projects the nose surface upper outline
import sys, json, numpy as np
sys.path.insert(0,'/home/claude/do328/ns'); from geo import Cam
from scipy.interpolate import RegularGridInterpolator
def dense(path, ny=4, nk=4, ymax=2.85):
    d=json.load(open(path)); Y=np.array(d['Y']); TH=np.array(d['TH']); X=np.array(d['X']); Z=np.array(d['Z'])
    # refine by linear interpolation in (i,k)
    ii=np.linspace(0,len(Y)-1,(len(Y)-1)*ny+1); kk=np.linspace(0,len(TH)-1,(len(TH)-1)*nk+1)
    gi=np.arange(len(Y)); gk=np.arange(len(TH))
    fx=RegularGridInterpolator((gi,gk),X); fz=RegularGridInterpolator((gi,gk),Z); fy=np.interp(ii,gi,Y)
    I,K=np.meshgrid(ii,kk,indexing='ij'); q=np.stack([I.ravel(),K.ravel()],1)
    Xd=fx(q); Zd=fz(q); Yd=np.repeat(fy,len(kk))
    m=Yd<=ymax
    P=np.stack([Xd[m],Yd[m],Zd[m]],1); P=np.vstack([P, P*np.array([-1,1,1])])
    return P
def upper(cam, P, ucols):
    uv=cam.proj(P); out=[]
    for u in ucols:
        s=np.abs(uv[:,0]-u)<0.6
        if s.any(): k=np.argmin(uv[s,1]); out.append((u, uv[s][k][1], P[s][k]))
        else: out.append((u,np.nan,None))
    return out
