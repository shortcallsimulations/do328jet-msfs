import sys, json, math, numpy as np
sys.path.insert(0,'/home/claude/do328/ns'); from geo import Cam
def load_surf(path):
    d=json.load(open(path)); return np.array(d['Y']), np.array(d['TH']), np.array(d['X']), np.array(d['Z'])
def silhouette_uv(cam, path, side=1, ymax=2.9):
    Y,TH,X,Z=load_surf(path)
    P=np.stack([side*X, np.repeat(Y[:,None],X.shape[1],1), Z],-1)
    dy=np.gradient(P,axis=0); dk=np.gradient(P,axis=1); n=np.cross(dk,dy)
    c=P.copy(); c[...,0]=0; c[...,2]=P[...,2].mean(1,keepdims=True); s=np.sign((n*(P-c)).sum(-1,keepdims=True)); n=n*s
    n/=np.linalg.norm(n,axis=-1,keepdims=True)
    C=cam.p[:3]; F=None
    # orthographic-ish: use view direction from camera centre
    sgn=((P-C)*n).sum(-1)
    pts=[]
    for i in range(P.shape[0]):
        if Y[i]>ymax: continue
        for k in range(P.shape[1]-1):
            if sgn[i,k]*sgn[i,k+1]<0:
                t=sgn[i,k]/(sgn[i,k]-sgn[i,k+1]); pts.append(P[i,k]*(1-t)+P[i,k+1]*t)
    pts=np.array(pts); uv=cam.proj(pts); return uv, pts
