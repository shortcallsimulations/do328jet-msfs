import numpy as np, json, os
exec(open('geo.py').read())
L0=np.load('sw_L0.npy'); N0=np.load('sw_N0.npy'); B0=np.load('sw_B0.npy'); T0=np.load('sw_T0.npy'); n=len(L0)
P=dict(B0OFF=-0.006, FB0=-16, FB1=4, FT0=112, FT1=136, DPOST=0.0445, OV=0.010, DSADD=0.004, R=0.008, FL=0.030, TUCK=0.012, DRAFT=0.004, DSMIN=0.040, DSMAX=0.060)
if os.path.exists('wf_sw_params.json'): P.update(json.load(open('wf_sw_params.json')))
# lining depth per loop point (b = 0.03 / 0.05 in front of the glass plane), nan-filled and smoothed
if not os.path.exists('sw_lind.npy'):
    dep=np.full(n,np.nan)
    for i in range(n):
        v=[]
        for bb in (0.03,0.05):
            o=L0[i]+B0[i]*bb+N0[i]*0.15; t,k=ray_mesh(T_LIN,o,-N0[i])
            if np.isfinite(t) and 0.0<0.15-t<0.08: v.append(0.15-t)
        if v: dep[i]=np.median(v)
    np.save('sw_lind.npy',dep)
dep=np.load('sw_lind.npy')
idx=np.arange(n); ok=np.isfinite(dep)
dep=np.interp(idx,idx[ok],dep[ok],period=n)
for _ in range(30): dep=(np.roll(dep,1)+dep+np.roll(dep,-1))/3
DS=np.clip(dep+P['DSADD'],P['DSMIN'],P['DSMAX'])
# loop range (wraps): I0 .. n-1, 0 .. I1
ids=list(range(n))+[0]
# forward-edge weight (post side): 1 on the straight forward edge, 0 elsewhere, smooth ramps through the two corners
def ramp(x,a,b): return np.clip((x-a)/(b-a),0,1)
ii=np.arange(n); u=np.where(ii<n//2,ii,ii-n)
WF=ramp(u,P['FB0'],P['FB1'])*(1-ramp(u,P['FT0'],P['FT1']))
DS=WF*P['DPOST']+(1-WF)*DS
FLv=(1-WF)*P['FL']
EDGE=np.load('sw_skinedge.npy'); SKQ=np.load('sw_skinq.npy')
for _ in range(10): EDGE=(np.roll(EDGE,1)+EDGE+np.roll(EDGE,-1))/3; SKQ=(np.roll(SKQ,1)+SKQ+np.roll(SKQ,-1))/3
def profile(ds, e, sq, fl):
    R=P['R']; d=P['DRAFT']; b0=e+P['B0OFF']
    pts=[(b0,0.0006)]               # starts on the skin's inner face, just past its edge
    top=(b0+d, ds-R)
    pts.append(top)
    for k in range(1,6):
        t=np.radians(180-90*k/5); pts.append((top[0]+R+R*np.cos(t), top[1]+R*np.sin(t)))
    pts.append((top[0]+R+fl+0.0005, ds+0.0005*(fl>0)))
    pts.append((top[0]+R+fl+0.008, ds-P['TUCK']))
    return pts
a_=unit(np.array([0.639,3.722,3.227])-np.array([0.834,3.479,2.847])); q_=nW
for _ in range(2):
    for i in range(n):
        if WF[i]<=0: continue
        e=EDGE[i]; sq=SKQ[i]; lip=profile(DS[i],e,sq,FLv[i])[6]
        X=L0[i]+B0[i]*lip[0]+N0[i]*lip[1]; qx=(X-np.array([0.834,3.479,2.847]))@q_
        DS[i]+=WF[i]*(P['DPOST']-qx)/max(0.5,N0[i]@q_)
rings=[]; seal=[]
for i in ids:
    e=EDGE[i]; sq=SKQ[i]
    rings.append([L0[i]+B0[i]*b+N0[i]*q for b,q in profile(DS[i],e,sq,FLv[i])])
    b0=e+P['B0OFF']; sp=[(b0-0.007,0.0008),(b0-0.005,0.0030),(b0-0.0025,0.0045),(b0+0.0005,0.0040)]
    seal.append([L0[i]+B0[i]*b+N0[i]*q for b,q in sp])
def grid(R):
    R=np.array(R); nr,np_=R.shape[:2]; F=[]
    for i in range(nr-1):
        for j in range(np_-1): F.append([i*np_+j,i*np_+j+1,(i+1)*np_+j+1,(i+1)*np_+j])
    return R.reshape(-1,3),F
V,F=grid(rings); SV,SF=grid(seal)
# orient: normal toward the cockpit = toward +N side of the reveal / flange; check with centre of window (inside) -> faces should face away from the glass
cen=L0.mean(0)
def orient(V,F,ref):
    out=[]
    for f in F:
        nn=np.cross(V[f[1]]-V[f[0]],V[f[3]]-V[f[0]]); c=V[f].mean(0)
        out.append(f if nn@ref(c)>=0 else f[::-1])
    return out
# reference direction: glass normal at nearest loop point (cockpit side) blended with inward-to-opening
def ref(c):
    k=int(np.argmin(((L0-c)**2).sum(1))); return N0[k]*0.6 - B0[k]*0.4
F=orient(V,F,ref); SF=orient(SV,SF,lambda c: N0[int(np.argmin(((L0-c)**2).sum(1)))])
json.dump({'SWFrame':{'v':V.round(6).tolist(),'f':F,'mat':'M_CkLiner'},'SWSeal':{'v':SV.round(6).tolist(),'f':SF,'mat':'M_SealRubber'}},open('wf_sw.json','w'))
print('surround rings',len(ids),'verts',len(V),'| DS range',DS[ids].min().round(3),DS[ids].max().round(3))
print('DS samples',[(i,round(float(DS[i]),3)) for i in ids[::40]])
