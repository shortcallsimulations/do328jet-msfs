# windshield surround (LH): inboard edge (centre post) + top edge + outboard edge (A-post side, flange handed over to the post face)
import numpy as np, json, os
exec(open('geo.py').read())
R5=json.load(open('_wf_s5.json')); T_LIN5,_=tris_of(R5['CKPT_Liner']); T_FUS5,_=tris_of(R5['FUS_Fuselage'])
L=np.load('ws_L.npy'); n=len(L)
P=dict(I0=1, I1=165, WSB=-0.017, RTOP=-0.036, R=0.008, FL=0.025, DADD=0.006, DPOST=0.0445, OB0=128, OB1=140)
if os.path.exists('wf_ws_params.json'): P.update(json.load(open('wf_ws_params.json')))
def rs(P_,step):
    seg=np.linalg.norm(np.diff(P_,axis=0),axis=1); cum=np.concatenate([[0],np.cumsum(seg)]); m=int(round(cum[-1]/step))
    s=np.linspace(0,cum[-1],m+1); return np.array([np.interp(s,cum,P_[:,k]) for k in range(3)]).T
Lp=rs(L[P['I0']:P['I1']+1],0.004)
for _ in range(3): Lp[1:-1]=Lp[1:-1]+0.5*((Lp[:-2]+Lp[2:])/2-Lp[1:-1])
m=len(Lp); T=np.gradient(Lp,axis=0); T=unit(T); N=np.tile(nW,(m,1)); B=unit(np.cross(T,N))
c=L.mean(0)
if ((Lp-c)*B).sum(1).mean()<0: B=-B
# liner depth beside the edge
dep=np.full(m,np.nan)
for i in range(m):
    v=[]
    for bb in (0.005,0.015):
        o=Lp[i]+B[i]*bb+nW*0.12; t,_=ray_mesh(T_LIN5,o,-nW)
        if np.isfinite(t) and 0.0<0.12-t<0.07: v.append(0.12-t)
    if v: dep[i]=np.median(v)
ii=np.arange(m); ok=np.isfinite(dep); dep=np.interp(ii,ii[ok],dep[ok])
for _ in range(25): dep[1:-1]=(dep[:-2]+dep[1:-1]+dep[2:])/3
D=np.clip(dep+P['DADD'],0.032,0.050)
# segment weights.  outboard edge (A-post side): below the top-outboard corner the post face takes over from the flange;
# near the corner the frame sits 3.5 mm behind the post face and its flange runs on under the post (hides the junction)
z=Lp[:,2]
ob=(Lp[:,0]>0.60)&(np.gradient(z)<0)
sdown=np.where(ob, np.clip(3.252-z,0,None), 0.0)
win=np.clip((0.075-Lp[:,0])/0.03,0,1)
for _ in range(6): win[1:-1]=(win[:-2]+win[1:-1]+win[2:])/3
cz=np.exp(-((Lp[:,0]-0.62)/0.06)**2)
Dtop=D*(1-cz)+0.0405*cz
D=np.where(ob, 0.0405+(P['DPOST']-0.0405)*np.clip((sdown-0.03)/0.03,0,1), Dtop)
FLc=np.array([ (Lp[i,0]+B[i,0]*(P['RTOP']+P['R']))/max(0.2,abs(B[i,0])) if B[i,0]<0 else P['FL'] for i in range(m)])
FL=(1-win)*P['FL']+win*np.clip(FLc+0.001,0.005,0.08)
FL=np.where(ob, P['FL']*np.clip(1-sdown/0.03,0,1), FL)
wob=ob.astype(float)
def profile(d,fl):
    R=P['R']; pts=[(P['WSB'],0.0005),(P['RTOP'],d-R)]
    for k in range(1,6):
        t=np.radians(180-90*k/5); pts.append((P['RTOP']+R+R*np.cos(t), d-R+R*np.sin(t)))
    pts.append((P['RTOP']+R+fl+0.0005, d+0.0005*(fl>0)))
    pts.append((P['RTOP']+R+fl+0.008, d-0.012))
    return pts
rings=[[Lp[i]+B[i]*b+N[i]*q for b,q in profile(D[i],FL[i])] for i in range(m)]
sp=[(P['WSB']-0.006,0.0006),(P['WSB']-0.004,0.0030),(P['WSB']-0.001,0.0042),(P['WSB']+0.0015,0.0030)]
seal=[[Lp[i]+B[i]*b+N[i]*q for b,q in sp] for i in range(m)]
def grid(Rr):
    Rr=np.array(Rr); nr,np_=Rr.shape[:2]; F=[]
    for i in range(nr-1):
        for j in range(np_-1): F.append([i*np_+j,i*np_+j+1,(i+1)*np_+j+1,(i+1)*np_+j])
    return Rr.reshape(-1,3),F
V,F=grid(rings); SV,SF=grid(seal)
def orient(V,F):
    out=[]
    for f in F:
        nn=np.cross(V[f[1]]-V[f[0]],V[f[3]]-V[f[0]]); out.append(f if nn@nW>=-1e-9 or False else f[::-1])
    return out
# reveal faces are ~perpendicular to the glass: orient those toward the opening (-B) instead
def orient2(V,F,npf):
    out=[]
    for k,f in enumerate(F):
        nn=unit(np.cross(V[f[1]]-V[f[0]],V[f[3]]-V[f[0]])); i=k//(npf-1); ref=unit(nW*0.6-B[min(i,m-1)]*0.4)
        out.append(f if nn@ref>=0 else f[::-1])
    return out
F=orient2(V,F,len(rings[0])); SF=orient2(SV,SF,4)
json.dump({'WSFrame2':{'v':V.round(6).tolist(),'f':F,'mat':'M_CkLiner'},'WSSeal2':{'v':SV.round(6).tolist(),'f':SF,'mat':'M_SealRubber'}},open('wf_ws.json','w'))
print('ws surround rings',m,'D range',D.min().round(3),D.max().round(3),'FL range',FL.min().round(3),FL.max().round(3))
for i in range(330,m,15): print(i,Lp[i].round(3),'D %.4f FL %.3f ob %d'%(D[i],FL[i],ob[i]))
